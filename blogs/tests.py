import shutil
import tempfile
from io import BytesIO

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from .models import AccountApplication, BlogPost

User = get_user_model()


def image_upload(name="cover.png", color=(90, 140, 100), size=(120, 80)):
    """A tiny real PNG so ImageField validation (Pillow) accepts it."""
    buffer = BytesIO()
    Image.new("RGB", size, color).save(buffer, format="PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


class BlogPostModelTests(TestCase):
    def setUp(self):
        self.tim = User.objects.create_user(username="tim", password="pw-tim-12345")

    def test_str_is_the_title(self):
        post = BlogPost.objects.create(title="Hello", text="Body", owner=self.tim)
        self.assertEqual(str(post), "Hello")

    def test_newest_post_comes_first(self):
        first = BlogPost.objects.create(title="Older", text="a", owner=self.tim)
        second = BlogPost.objects.create(title="Newer", text="b", owner=self.tim)
        posts = list(BlogPost.objects.all())
        self.assertEqual(posts[0], second)
        self.assertEqual(posts[1], first)

    def test_owner_deletion_removes_posts(self):
        BlogPost.objects.create(title="Mine", text="Body", owner=self.tim)
        self.tim.delete()
        self.assertEqual(BlogPost.objects.count(), 0)


class PublicPagesTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tim = User.objects.create_user(username="tim", password="pw-tim-12345")
        cls.kai = User.objects.create_user(username="kai", password="pw-kai-12345")
        cls.first = BlogPost.objects.create(
            title="Why I started this blog", text="First body text.", owner=cls.tim
        )
        cls.second = BlogPost.objects.create(
            title="A Django request", text="Second body text.", owner=cls.tim
        )

    def test_homepage_is_public_and_introduces_tim(self):
        response = self.client.get(reverse("blogs:home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Tim")
        self.assertContains(response, "Hi, I&rsquo;m Tim.")
        self.assertContains(response, "learning Python")
        self.assertContains(response, "sharing my projects here")

    def test_about_page_is_public(self):
        response = self.client.get(reverse("blogs:about"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "School of Artificial Intelligence")
        self.assertContains(response, "Django")

    def test_card_tag_and_cover_follow_the_post_topic(self):
        iris_post = BlogPost.objects.create(
            title="Iris boundaries", text="A logistic classifier on petal data.", owner=self.tim
        )
        encoder_post = BlogPost.objects.create(
            title="Patches and tokens", text="An OpenCLIP encoder rebuilt with numpy.", owner=self.tim
        )
        note_post = BlogPost.objects.create(
            title="A quiet week", text="Nothing in particular happened.", owner=self.tim
        )
        self.assertEqual(iris_post.tag, "Project 02 · Matplotlib")
        self.assertEqual(iris_post.cover, "blogs/img/cover-iris.png")
        self.assertEqual(encoder_post.tag, "Project 01 · NumPy")
        self.assertEqual(encoder_post.cover, "blogs/img/cover-encoder.svg")
        self.assertEqual(note_post.tag, "Notebook")
        self.assertEqual(note_post.cover, "blogs/img/cover-notebook.svg")
        self.assertIn("A logistic classifier", iris_post.excerpt)

    def test_homepage_lists_all_posts_with_titles_and_dates(self):
        response = self.client.get(reverse("blogs:home"))
        self.assertContains(response, self.first.title)
        self.assertContains(response, self.second.title)
        self.assertContains(response, self.first.get_absolute_url())
        self.assertContains(response, self.second.get_absolute_url())
        # Newest first
        self.assertLess(
            response.content.decode().index(self.second.title),
            response.content.decode().index(self.first.title),
        )

    def test_detail_is_public_and_shows_full_text(self):
        response = self.client.get(self.first.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.first.title)
        self.assertContains(response, self.first.text)

    def test_missing_post_returns_404(self):
        response = self.client.get(reverse("blogs:detail", kwargs={"pk": 99999}))
        self.assertEqual(response.status_code, 404)


class AccessRuleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tim = User.objects.create_user(username="tim", password="pw-tim-12345")
        cls.kai = User.objects.create_user(username="kai", password="pw-kai-12345")
        cls.post = BlogPost.objects.create(
            title="Why I started this blog", text="Original body.", owner=cls.tim
        )

    # ---------- Guest ----------

    def test_guest_is_redirected_to_login_when_adding(self):
        response = self.client.get(reverse("blogs:new_post"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])

    def test_guest_cannot_add_a_post(self):
        response = self.client.post(
            reverse("blogs:new_post"), {"title": "Sneaky", "text": "Should not exist."}
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(BlogPost.objects.count(), 1)

    def test_guest_is_redirected_to_login_when_editing(self):
        url = reverse("blogs:edit_post", kwargs={"pk": self.post.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])

    def test_guest_cannot_edit_a_post(self):
        url = reverse("blogs:edit_post", kwargs={"pk": self.post.pk})
        response = self.client.post(url, {"title": "Hacked", "text": "Hacked body."})
        self.assertEqual(response.status_code, 302)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, "Why I started this blog")

    # ---------- Signed-in owner ----------

    def test_owner_can_add_a_post_and_owner_is_signed_in_user(self):
        self.client.force_login(self.tim)
        response = self.client.post(
            reverse("blogs:new_post"),
            {"title": "A brand new post", "text": "Fresh text for the blog."},
        )
        new_post = BlogPost.objects.get(title="A brand new post")
        self.assertRedirects(response, new_post.get_absolute_url())
        self.assertEqual(new_post.owner, self.tim)
        self.assertEqual(BlogPost.objects.count(), 2)
        self.assertIsNotNone(new_post.date_added)

    def test_new_post_form_rejects_empty_fields(self):
        self.client.force_login(self.tim)
        response = self.client.post(reverse("blogs:new_post"), {"title": "", "text": ""})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(BlogPost.objects.count(), 1)
        self.assertContains(response, "This field is required")

    def test_owner_edit_form_is_filled_with_existing_values(self):
        self.client.force_login(self.tim)
        url = reverse("blogs:edit_post", kwargs={"pk": self.post.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.post.title)
        self.assertContains(response, self.post.text)

    def test_owner_edit_updates_the_same_post(self):
        self.client.force_login(self.tim)
        url = reverse("blogs:edit_post", kwargs={"pk": self.post.pk})
        response = self.client.post(
            url,
            {"title": "Why I started this blog (revised)", "text": "Updated body text."},
        )
        self.assertRedirects(response, self.post.get_absolute_url())
        self.assertEqual(BlogPost.objects.count(), 1)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, "Why I started this blog (revised)")
        self.assertEqual(self.post.text, "Updated body text.")
        self.assertEqual(self.post.owner, self.tim)
        self.assertEqual(self.post.pk, BlogPost.objects.get().pk)

        detail = self.client.get(self.post.get_absolute_url())
        self.assertContains(detail, "Why I started this blog (revised)")

    def test_owner_edit_with_empty_title_keeps_old_title(self):
        self.client.force_login(self.tim)
        url = reverse("blogs:edit_post", kwargs={"pk": self.post.pk})
        response = self.client.post(url, {"title": "", "text": "Updated body."})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "This field is required")
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, "Why I started this blog")
        self.assertEqual(self.post.text, "Original body.")

    def test_owner_cannot_edit_a_missing_post(self):
        self.client.force_login(self.tim)
        response = self.client.get(reverse("blogs:edit_post", kwargs={"pk": 99999}))
        self.assertEqual(response.status_code, 404)

    # ---------- Delete ----------

    def test_guest_is_redirected_to_login_when_deleting(self):
        url = reverse("blogs:delete_post", kwargs={"pk": self.post.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])

    def test_guest_cannot_delete_a_post(self):
        url = reverse("blogs:delete_post", kwargs={"pk": self.post.pk})
        response = self.client.post(url)
        self.assertEqual(response.status_code, 302)
        self.assertTrue(BlogPost.objects.filter(pk=self.post.pk).exists())

    def test_owner_sees_delete_confirmation_with_post_title(self):
        self.client.force_login(self.tim)
        url = reverse("blogs:delete_post", kwargs={"pk": self.post.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Delete this post?")
        self.assertContains(response, self.post.title)
        self.assertTrue(BlogPost.objects.filter(pk=self.post.pk).exists())

    def test_owner_can_delete_and_returns_to_homepage(self):
        self.client.force_login(self.tim)
        url = reverse("blogs:delete_post", kwargs={"pk": self.post.pk})
        response = self.client.post(url, follow=True)
        self.assertRedirects(response, reverse("blogs:home"))
        self.assertFalse(BlogPost.objects.filter(pk=self.post.pk).exists())
        self.assertContains(response, "has been deleted")
        self.assertEqual(BlogPost.objects.count(), 0)

    def test_owner_cannot_delete_a_missing_post(self):
        self.client.force_login(self.tim)
        response = self.client.get(reverse("blogs:delete_post", kwargs={"pk": 99999}))
        self.assertEqual(response.status_code, 404)

    # ---------- Prominent owner actions ----------

    def test_owner_sees_edit_and_delete_on_homepage_and_article(self):
        self.client.force_login(self.tim)
        edit_url = reverse("blogs:edit_post", kwargs={"pk": self.post.pk})
        delete_url = reverse("blogs:delete_post", kwargs={"pk": self.post.pk})
        for name in ("blogs:home", "blogs:detail"):
            kwargs = {"pk": self.post.pk} if name == "blogs:detail" else {}
            response = self.client.get(reverse(name, kwargs=kwargs))
            self.assertContains(response, edit_url)
            self.assertContains(response, delete_url)
            self.assertContains(response, "New post")

    def test_guest_does_not_see_owner_actions(self):
        edit_url = reverse("blogs:edit_post", kwargs={"pk": self.post.pk})
        delete_url = reverse("blogs:delete_post", kwargs={"pk": self.post.pk})
        response = self.client.get(reverse("blogs:home"))
        self.assertNotContains(response, edit_url)
        self.assertNotContains(response, delete_url)
        self.assertContains(response, "Write a post")

    # ---------- Signed-in non-owner ----------

    def test_other_user_does_not_see_owner_actions_on_tims_post(self):
        self.client.force_login(self.kai)
        edit_url = reverse("blogs:edit_post", kwargs={"pk": self.post.pk})
        delete_url = reverse("blogs:delete_post", kwargs={"pk": self.post.pk})
        response = self.client.get(reverse("blogs:home"))
        self.assertNotContains(response, edit_url)
        self.assertNotContains(response, delete_url)

    def test_other_user_sees_403_on_delete_confirmation(self):
        self.client.force_login(self.kai)
        url = reverse("blogs:delete_post", kwargs={"pk": self.post.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)

    def test_other_user_cannot_delete_a_post(self):
        self.client.force_login(self.kai)
        url = reverse("blogs:delete_post", kwargs={"pk": self.post.pk})
        response = self.client.post(url)
        self.assertEqual(response.status_code, 403)
        self.assertTrue(BlogPost.objects.filter(pk=self.post.pk).exists())
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, "Why I started this blog")

    def test_other_user_sees_403_on_edit_form(self):
        self.client.force_login(self.kai)
        url = reverse("blogs:edit_post", kwargs={"pk": self.post.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)

    def test_other_user_cannot_submit_an_edit(self):
        self.client.force_login(self.kai)
        url = reverse("blogs:edit_post", kwargs={"pk": self.post.pk})
        response = self.client.post(
            url, {"title": "Kai was here", "text": "This must not be saved."}
        )
        self.assertEqual(response.status_code, 403)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, "Why I started this blog")
        self.assertEqual(self.post.text, "Original body.")

    def test_other_user_can_still_read_and_write_their_own_post(self):
        self.client.force_login(self.kai)
        detail = self.client.get(self.post.get_absolute_url())
        self.assertEqual(detail.status_code, 200)

        response = self.client.post(
            reverse("blogs:new_post"), {"title": "Kai writes", "text": "Kai's own words."}
        )
        kai_post = BlogPost.objects.get(title="Kai writes")
        self.assertRedirects(response, kai_post.get_absolute_url())
        self.assertEqual(kai_post.owner, self.kai)


class AuthFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tim = User.objects.create_user(username="tim", password="pw-tim-12345")

    def test_login_page_loads(self):
        response = self.client.get(reverse("login"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sign in")

    def test_login_then_logout(self):
        response = self.client.post(
            reverse("login"),
            {"username": "tim", "password": "pw-tim-12345"},
            follow=True,
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Signed in as")

        response = self.client.post(reverse("logout"), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Signed in as")


# ==========================================================================
# Functional extensions: cover image uploads, account applications, superuser
# ==========================================================================


class ImageUploadTests(TestCase):
    """New/edit forms accept one optional image; cards and articles fall back cleanly."""

    @classmethod
    def setUpTestData(cls):
        cls.tim = User.objects.create_user(username="tim", password="pw-tim-12345")

    def setUp(self):
        self.media_root = tempfile.mkdtemp(prefix="tim-blog-media-")
        self.override = override_settings(MEDIA_ROOT=self.media_root)
        self.override.enable()
        self.addCleanup(self.override.disable)
        self.addCleanup(shutil.rmtree, self.media_root, True)
        self.client.force_login(self.tim)

    def test_new_post_without_image_uses_the_default_cover(self):
        response = self.client.post(
            reverse("blogs:new_post"),
            {"title": "A quiet week", "text": "Nothing special happened."},
        )
        post = BlogPost.objects.get(title="A quiet week")
        self.assertRedirects(response, post.get_absolute_url())
        self.assertFalse(post.image)
        self.assertTrue(post.cover_url.endswith("/static/blogs/img/cover-notebook.svg"))
        article = self.client.get(post.get_absolute_url())
        self.assertContains(article, post.cover_url)
        self.assertNotContains(article, "article-cover-upload")

    def test_new_post_can_upload_an_image_shown_on_card_and_article(self):
        response = self.client.post(
            reverse("blogs:new_post"),
            {
                "title": "With a photo",
                "text": "A post that carries its own cover image.",
                "image": image_upload(),
            },
        )
        post = BlogPost.objects.get(title="With a photo")
        self.assertRedirects(response, post.get_absolute_url())
        self.assertTrue(post.image.name.startswith("posts/"))
        self.assertEqual(post.cover_url, post.image.url)

        article = self.client.get(post.get_absolute_url())
        self.assertContains(article, post.image.url)
        self.assertContains(article, "article-cover-upload")

        home = self.client.get(reverse("blogs:home"))
        self.assertContains(home, post.image.url)

    def test_edit_without_a_new_file_keeps_the_existing_image(self):
        post = BlogPost.objects.create(
            title="Photo post", text="Body.", owner=self.tim, image=image_upload()
        )
        old_name = post.image.name
        response = self.client.post(
            reverse("blogs:edit_post", kwargs={"pk": post.pk}),
            {"title": "Photo post (revised)", "text": "New body."},
        )
        self.assertRedirects(response, post.get_absolute_url())
        post.refresh_from_db()
        self.assertEqual(post.title, "Photo post (revised)")
        self.assertEqual(post.image.name, old_name)

    def test_edit_with_a_new_file_replaces_and_deletes_the_old_one(self):
        post = BlogPost.objects.create(
            title="Photo post", text="Body.", owner=self.tim, image=image_upload()
        )
        old_name = post.image.name
        old_storage = post.image.storage
        response = self.client.post(
            reverse("blogs:edit_post", kwargs={"pk": post.pk}),
            {
                "title": "Photo post",
                "text": "Body with a new cover.",
                "image": image_upload(name="second.png", color=(180, 90, 60)),
            },
        )
        self.assertRedirects(response, post.get_absolute_url())
        post.refresh_from_db()
        self.assertNotEqual(post.image.name, old_name)
        self.assertTrue(post.image.name.endswith(".png"))
        self.assertFalse(old_storage.exists(old_name))

    def test_edit_can_clear_the_image_and_return_to_the_default_cover(self):
        post = BlogPost.objects.create(
            title="Photo post", text="Body.", owner=self.tim, image=image_upload()
        )
        old_name = post.image.name
        old_storage = post.image.storage
        response = self.client.post(
            reverse("blogs:edit_post", kwargs={"pk": post.pk}),
            {"title": "Photo post", "text": "Body.", "image-clear": "on"},
        )
        self.assertRedirects(response, post.get_absolute_url())
        post.refresh_from_db()
        self.assertFalse(post.image)
        self.assertFalse(old_storage.exists(old_name))
        self.assertTrue(post.cover_url.endswith("/static/blogs/img/cover-notebook.svg"))
        article = self.client.get(post.get_absolute_url())
        self.assertNotContains(article, "article-cover-upload")

    def test_non_image_upload_is_rejected(self):
        response = self.client.post(
            reverse("blogs:new_post"),
            {
                "title": "Not an image",
                "text": "Body.",
                "image": SimpleUploadedFile(
                    "notes.txt", b"just plain text", content_type="text/plain"
                ),
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(BlogPost.objects.filter(title="Not an image").exists())
        self.assertContains(response, "Upload a valid image")

    def test_deleting_a_post_removes_its_image_file(self):
        post = BlogPost.objects.create(
            title="Photo post", text="Body.", owner=self.tim, image=image_upload()
        )
        name = post.image.name
        storage = post.image.storage
        response = self.client.post(
            reverse("blogs:delete_post", kwargs={"pk": post.pk})
        )
        self.assertRedirects(response, reverse("blogs:home"))
        self.assertFalse(storage.exists(name))


class AccountApplicationTests(TestCase):
    """Visitors apply; only a superuser can see and decide the requests."""

    PASSWORD = "orchid-71-cloud"

    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_superuser(
            username="tim", email="tim@example.com", password="pw-tim-12345"
        )
        cls.kai = User.objects.create_user(username="kai", password="pw-kai-12345")

    def apply(self, username="mira", password1=PASSWORD, password2=None, follow=False, **extra):
        data = {
            "username": username,
            "email": "mira@example.com",
            "password1": password1,
            "password2": password2 if password2 is not None else password1,
            "message": "I would like to write about Python.",
        }
        data.update(extra)
        return self.client.post(reverse("blogs:apply"), data, follow=follow)

    def make_pending(self, username="mira"):
        return AccountApplication.objects.create(
            username=username,
            email="mira@example.com",
            message="Please let me in.",
            password_hash=make_password(self.PASSWORD),
        )

    # ---------- Applying ----------

    def test_apply_page_is_public_and_linked_from_login(self):
        response = self.client.get(reverse("blogs:apply"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Apply for an account")
        login_page = self.client.get(reverse("login"))
        self.assertContains(login_page, reverse("blogs:apply"))

    def test_guest_application_is_stored_as_pending_and_creates_no_user(self):
        response = self.apply()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], reverse("blogs:application_sent"))
        application = AccountApplication.objects.get(username="mira")
        self.assertEqual(application.status, AccountApplication.PENDING)
        self.assertEqual(application.email, "mira@example.com")
        self.assertNotEqual(application.password_hash, self.PASSWORD)
        self.assertTrue(application.password_hash.startswith("pbkdf2_"))
        self.assertFalse(User.objects.filter(username="mira").exists())

        confirmation = self.client.get(reverse("blogs:application_sent"))
        self.assertEqual(confirmation.status_code, 200)
        self.assertContains(confirmation, "waiting for review")
        # the one-shot flag is consumed, so a refresh goes back to the form
        again = self.client.get(reverse("blogs:application_sent"))
        self.assertRedirects(again, reverse("blogs:apply"))

    def test_confirmation_page_is_shown_once_after_applying(self):
        response = self.apply(follow=True)
        self.assertContains(response, "waiting for review")
        self.assertContains(response, "mira")
        self.assertContains(response, "Pending review")

    def test_apply_rejects_username_that_already_has_an_account(self):
        response = self.apply(username="kai")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "already has an account")
        self.assertEqual(AccountApplication.objects.count(), 0)

    def test_apply_rejects_second_pending_application_for_same_username(self):
        self.make_pending("mira")
        response = self.apply(username="mira")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "already waiting for review")
        self.assertEqual(AccountApplication.objects.filter(username="mira").count(), 1)

    def test_apply_rejects_mismatched_passwords(self):
        response = self.apply(password2="different-91-apple")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "two passwords do not match")
        self.assertEqual(AccountApplication.objects.count(), 0)

    def test_apply_rejects_weak_password(self):
        response = self.apply(password1="12345678")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(AccountApplication.objects.count(), 0)
        self.assertTrue(response.context["form"].errors.get("password1"))

    def test_signed_in_user_is_sent_home_from_apply(self):
        self.client.force_login(self.kai)
        response = self.client.get(reverse("blogs:apply"))
        self.assertRedirects(response, reverse("blogs:home"))

    # ---------- Reviewing ----------

    def test_guest_cannot_open_applications(self):
        response = self.client.get(reverse("blogs:applications"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])

    def test_regular_user_gets_403_on_review_page_and_decision(self):
        application = self.make_pending()
        self.client.force_login(self.kai)

        page = self.client.get(reverse("blogs:applications"))
        self.assertEqual(page.status_code, 403)

        decide_url = reverse("blogs:decide_application", kwargs={"pk": application.pk})
        response = self.client.post(decide_url, {"action": "approve"})
        self.assertEqual(response.status_code, 403)
        application.refresh_from_db()
        self.assertEqual(application.status, AccountApplication.PENDING)
        self.assertFalse(User.objects.filter(username="mira").exists())

    def test_superuser_sees_badge_count_and_pending_request_details(self):
        self.make_pending()
        self.client.force_login(self.owner)

        home = self.client.get(reverse("blogs:home"))
        self.assertContains(home, reverse("blogs:applications"))
        self.assertContains(home, 'class="nav-badge" title="1 pending account application">1</span>', html=False)

        review = self.client.get(reverse("blogs:applications"))
        self.assertEqual(review.status_code, 200)
        self.assertContains(review, "mira")
        self.assertContains(review, "mira@example.com")
        self.assertContains(review, "Please let me in.")
        self.assertContains(review, "Approve &amp; create account")
        self.assertContains(review, "Decline")

    def test_superuser_badge_is_absent_when_nothing_is_pending(self):
        self.client.force_login(self.owner)
        home = self.client.get(reverse("blogs:home"))
        self.assertContains(home, reverse("blogs:applications"))
        self.assertNotContains(home, "nav-badge")

    def test_superuser_approval_creates_an_account_that_can_sign_in(self):
        self.client.post(reverse("blogs:apply"), {
            "username": "mira",
            "email": "mira@example.com",
            "password1": self.PASSWORD,
            "password2": self.PASSWORD,
            "message": "Let me write here.",
        })
        application = AccountApplication.objects.get(username="mira")

        self.client.force_login(self.owner)
        decide_url = reverse("blogs:decide_application", kwargs={"pk": application.pk})
        response = self.client.post(decide_url, {"action": "approve"}, follow=True)
        self.assertRedirects(response, reverse("blogs:applications"))
        self.assertContains(response, "approved")

        application.refresh_from_db()
        self.assertEqual(application.status, AccountApplication.APPROVED)
        self.assertEqual(application.decided_by, self.owner)
        self.assertIsNotNone(application.decided_at)

        mira = User.objects.get(username="mira")
        self.assertEqual(mira.email, "mira@example.com")
        self.assertFalse(mira.is_staff)
        self.assertFalse(mira.is_superuser)

        self.client.logout()
        login = self.client.post(
            reverse("login"),
            {"username": "mira", "password": self.PASSWORD},
            follow=True,
        )
        self.assertContains(login, "Signed in as")
        self.assertContains(login, "mira")

    def test_application_cannot_be_reviewed_twice(self):
        application = self.make_pending()
        self.client.force_login(self.owner)
        url = reverse("blogs:decide_application", kwargs={"pk": application.pk})

        self.client.post(url, {"action": "approve"})
        response = self.client.post(url, {"action": "reject"}, follow=True)
        self.assertContains(response, "already been reviewed")
        application.refresh_from_db()
        self.assertEqual(application.status, AccountApplication.APPROVED)
        self.assertEqual(User.objects.filter(username="mira").count(), 1)

    def test_superuser_can_decline_an_application(self):
        application = self.make_pending()
        self.client.force_login(self.owner)
        url = reverse("blogs:decide_application", kwargs={"pk": application.pk})
        response = self.client.post(url, {"action": "reject"}, follow=True)
        self.assertRedirects(response, reverse("blogs:applications"))
        self.assertContains(response, "declined")
        application.refresh_from_db()
        self.assertEqual(application.status, AccountApplication.REJECTED)
        self.assertEqual(application.decided_by, self.owner)
        self.assertFalse(User.objects.filter(username="mira").exists())

    def test_approval_fails_cleanly_if_the_username_was_taken_meanwhile(self):
        application = AccountApplication.objects.create(
            username="kai",
            password_hash=make_password(self.PASSWORD),
        )
        self.client.force_login(self.owner)
        url = reverse("blogs:decide_application", kwargs={"pk": application.pk})
        response = self.client.post(url, {"action": "approve"}, follow=True)
        self.assertContains(response, "already taken")
        application.refresh_from_db()
        self.assertEqual(application.status, AccountApplication.PENDING)
        self.assertEqual(User.objects.filter(username="kai").count(), 1)

    def test_unknown_decision_is_rejected(self):
        application = self.make_pending()
        self.client.force_login(self.owner)
        url = reverse("blogs:decide_application", kwargs={"pk": application.pk})
        response = self.client.post(url, {"action": "delete-everything"}, follow=True)
        self.assertContains(response, "not recognised")
        application.refresh_from_db()
        self.assertEqual(application.status, AccountApplication.PENDING)

    def test_decide_url_rejects_get_requests(self):
        application = self.make_pending()
        self.client.force_login(self.owner)
        url = reverse("blogs:decide_application", kwargs={"pk": application.pk})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 405)
        application.refresh_from_db()
        self.assertEqual(application.status, AccountApplication.PENDING)


class SuperuserPostTests(TestCase):
    """A superuser can delete any author's post but can only edit their own."""

    @classmethod
    def setUpTestData(cls):
        cls.tim = User.objects.create_superuser(
            username="tim", email="tim@example.com", password="pw-tim-12345"
        )
        cls.kai = User.objects.create_user(username="kai", password="pw-kai-12345")
        cls.mira = User.objects.create_user(username="mira", password="pw-lll-55190")
        cls.post = BlogPost.objects.create(
            title="Kai's first post", text="Written by Kai.", owner=cls.kai
        )

    def test_superuser_sees_delete_but_not_edit_on_someone_elses_post(self):
        self.client.force_login(self.tim)
        edit_url = reverse("blogs:edit_post", kwargs={"pk": self.post.pk})
        delete_url = reverse("blogs:delete_post", kwargs={"pk": self.post.pk})

        home = self.client.get(reverse("blogs:home"))
        self.assertNotContains(home, edit_url)
        self.assertContains(home, delete_url)

        article = self.client.get(self.post.get_absolute_url())
        self.assertNotContains(article, edit_url)
        self.assertContains(article, delete_url)
        self.assertContains(article, "Superuser mode")
        self.assertContains(article, "only the author can edit it")

    def test_superuser_cannot_edit_someone_elses_post(self):
        self.client.force_login(self.tim)
        url = reverse("blogs:edit_post", kwargs={"pk": self.post.pk})
        page = self.client.get(url)
        self.assertEqual(page.status_code, 403)

        response = self.client.post(
            url,
            {"title": "Kai's post, tidied by Tim", "text": "Edited by the site owner."},
        )
        self.assertEqual(response.status_code, 403)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, "Kai's first post")
        self.assertEqual(self.post.text, "Written by Kai.")
        self.assertEqual(self.post.owner, self.kai)
        self.assertEqual(BlogPost.objects.count(), 1)

    def test_superuser_can_delete_someone_elses_post(self):
        self.client.force_login(self.tim)
        url = reverse("blogs:delete_post", kwargs={"pk": self.post.pk})
        page = self.client.get(url)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "acting as a superuser")
        self.assertContains(page, "Kai&#x27;s first post")

        response = self.client.post(url, follow=True)
        self.assertRedirects(response, reverse("blogs:home"))
        self.assertFalse(BlogPost.objects.filter(pk=self.post.pk).exists())
        self.assertContains(response, "has been deleted")

    def test_superuser_can_still_edit_their_own_post(self):
        self.client.force_login(self.tim)
        own = BlogPost.objects.create(
            title="Tim's own post", text="Original.", owner=self.tim
        )
        url = reverse("blogs:edit_post", kwargs={"pk": own.pk})
        page = self.client.get(url)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Edit your post")
        response = self.client.post(
            url, {"title": "Tim's own post", "text": "Revised by Tim."}
        )
        self.assertRedirects(response, own.get_absolute_url())
        own.refresh_from_db()
        self.assertEqual(own.text, "Revised by Tim.")
        self.assertEqual(own.owner, self.tim)

    def test_owner_still_sees_the_plain_author_view(self):
        self.client.force_login(self.kai)
        page = self.client.get(
            reverse("blogs:edit_post", kwargs={"pk": self.post.pk})
        )
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Edit your post")
        self.assertNotContains(page, "Superuser mode")

    def test_other_regular_user_is_still_refused(self):
        self.client.force_login(self.mira)
        edit_url = reverse("blogs:edit_post", kwargs={"pk": self.post.pk})
        delete_url = reverse("blogs:delete_post", kwargs={"pk": self.post.pk})
        self.assertEqual(self.client.get(edit_url).status_code, 403)
        self.assertEqual(
            self.client.post(edit_url, {"title": "x", "text": "y"}).status_code, 403
        )
        self.assertEqual(self.client.get(delete_url).status_code, 403)
        self.assertEqual(self.client.post(delete_url).status_code, 403)
        self.post.refresh_from_db()
        self.assertEqual(self.post.title, "Kai's first post")
        self.assertEqual(self.post.owner, self.kai)


class DeleteApplicationRecordTests(TestCase):
    """Superusers can delete review records without touching real accounts."""

    PASSWORD = "orchid-71-cloud"

    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_superuser(
            username="tim", email="tim@example.com", password="pw-tim-12345"
        )
        cls.kai = User.objects.create_user(username="kai", password="pw-kai-12345")

    def make_application(self, username="mira", status=AccountApplication.PENDING):
        application = AccountApplication.objects.create(
            username=username,
            email=f"{username}@example.com",
            message="Please let me in.",
            password_hash=make_password(self.PASSWORD),
        )
        if status == AccountApplication.APPROVED:
            application.approve(self.owner)
        elif status == AccountApplication.REJECTED:
            application.reject(self.owner)
        return application

    def reviewed_url(self, application):
        return reverse("blogs:delete_application", kwargs={"pk": application.pk})

    def test_guest_is_redirected_to_login(self):
        application = self.make_application()
        response = self.client.get(self.reviewed_url(application))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("login"), response["Location"])
        self.client.post(self.reviewed_url(application))
        self.assertTrue(AccountApplication.objects.filter(pk=application.pk).exists())

    def test_regular_user_gets_403_on_delete(self):
        application = self.make_application()
        self.client.force_login(self.kai)
        self.assertEqual(self.client.get(self.reviewed_url(application)).status_code, 403)
        self.assertEqual(self.client.post(self.reviewed_url(application)).status_code, 403)
        self.assertTrue(AccountApplication.objects.filter(pk=application.pk).exists())

    def test_review_page_shows_delete_for_pending_and_reviewed_records(self):
        pending = self.make_application("mira")
        decided = self.make_application("jimmy", AccountApplication.APPROVED)
        self.client.force_login(self.owner)
        page = self.client.get(reverse("blogs:applications"))
        self.assertContains(page, "Delete record")
        self.assertContains(page, self.reviewed_url(pending))
        self.assertContains(page, self.reviewed_url(decided))
        self.assertContains(page, 'class="reviewed-delete"')

    def test_get_confirms_without_deleting_the_record(self):
        application = self.make_application()
        self.client.force_login(self.owner)
        page = self.client.get(self.reviewed_url(application))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Delete this record?")
        self.assertContains(page, "mira")
        self.assertTrue(AccountApplication.objects.filter(pk=application.pk).exists())

    def test_post_deletes_a_decided_record(self):
        application = self.make_application("jimmy", AccountApplication.REJECTED)
        self.client.force_login(self.owner)
        response = self.client.post(self.reviewed_url(application), follow=True)
        self.assertRedirects(response, reverse("blogs:applications"))
        self.assertContains(response, "Application record for")
        self.assertContains(response, "was deleted")
        self.assertFalse(AccountApplication.objects.filter(pk=application.pk).exists())

    def test_deleting_a_pending_record_leaves_no_account(self):
        application = self.make_application()
        self.client.force_login(self.owner)
        response = self.client.post(self.reviewed_url(application))
        self.assertRedirects(response, reverse("blogs:applications"))
        self.assertFalse(AccountApplication.objects.filter(pk=application.pk).exists())
        self.assertFalse(User.objects.filter(username="mira").exists())

    def test_deleting_an_approved_record_keeps_the_account(self):
        application = self.make_application("jimmy", AccountApplication.APPROVED)
        self.client.force_login(self.owner)
        confirm = self.client.get(self.reviewed_url(application))
        self.assertContains(confirm, "account")
        self.assertContains(confirm, "stay untouched")

        response = self.client.post(self.reviewed_url(application))
        self.assertRedirects(response, reverse("blogs:applications"))
        self.assertFalse(AccountApplication.objects.filter(pk=application.pk).exists())
        self.assertTrue(User.objects.filter(username="jimmy").exists())

    def test_missing_record_returns_404(self):
        self.client.force_login(self.owner)
        response = self.client.get(
            reverse("blogs:delete_application", kwargs={"pk": 99999})
        )
        self.assertEqual(response.status_code, 404)


class UserManagementTests(TestCase):
    """Superusers list accounts, browse each person's posts and delete users."""

    @classmethod
    def setUpTestData(cls):
        cls.tim = User.objects.create_superuser(
            username="tim", email="tim@example.com", password="pw-tim-12345"
        )
        cls.kai = User.objects.create_user(
            username="kai", email="kai@example.com", password="pw-kai-12345"
        )
        cls.mira = User.objects.create_user(username="mira", password="pw-lll-55190")
        cls.kai_post = BlogPost.objects.create(
            title="Kai's first post", text="Written by Kai.", owner=cls.kai
        )
        cls.kai_second = BlogPost.objects.create(
            title="Kai's second post", text="Also written by Kai.", owner=cls.kai
        )
        cls.mira_post = BlogPost.objects.create(
            title="Mira's note", text="Written by Mira.", owner=cls.mira
        )

    # ---------- Access ----------

    def access_urls(self):
        return (
            reverse("blogs:manage_users"),
            reverse("blogs:user_posts", kwargs={"pk": self.kai.pk}),
            reverse("blogs:delete_user", kwargs={"pk": self.kai.pk}),
        )

    def test_guest_is_redirected_to_login_for_every_user_page(self):
        for url in self.access_urls():
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse("login"), response["Location"])
        response = self.client.post(
            reverse("blogs:delete_user", kwargs={"pk": self.kai.pk})
        )
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(pk=self.kai.pk).exists())

    def test_regular_user_gets_403_for_every_user_page(self):
        self.client.force_login(self.kai)
        for url in self.access_urls():
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)
        response = self.client.post(
            reverse("blogs:delete_user", kwargs={"pk": self.mira.pk})
        )
        self.assertEqual(response.status_code, 403)
        self.assertTrue(User.objects.filter(pk=self.mira.pk).exists())
        self.assertTrue(BlogPost.objects.filter(pk=self.mira_post.pk).exists())

    def test_users_nav_link_is_only_shown_to_superusers(self):
        users_url = reverse("blogs:manage_users")
        self.client.force_login(self.tim)
        admin_home = self.client.get(reverse("blogs:home"))
        self.assertContains(admin_home, users_url)
        self.assertContains(admin_home, "Users")

        self.client.force_login(self.kai)
        member_home = self.client.get(reverse("blogs:home"))
        self.assertNotContains(member_home, users_url)

        self.client.logout()
        guest_home = self.client.get(reverse("blogs:home"))
        self.assertNotContains(guest_home, users_url)

    # ---------- People directory ----------

    def test_manage_users_lists_every_account_with_roles_and_counts(self):
        self.client.force_login(self.tim)
        page = self.client.get(reverse("blogs:manage_users"))
        self.assertEqual(page.status_code, 200)
        for name in ("tim", "kai", "mira"):
            self.assertContains(page, name)
        self.assertContains(page, "tim@example.com")
        self.assertContains(page, "kai@example.com")
        self.assertContains(page, "Superuser")
        self.assertContains(page, "Member")
        # tim: 0 posts, kai: 2 posts, mira: 1 post
        self.assertContains(page, "0 posts")
        self.assertContains(page, "2 posts")
        self.assertContains(page, "1 post")
        self.assertContains(page, reverse("blogs:user_posts", kwargs={"pk": self.kai.pk}))
        self.assertContains(page, reverse("blogs:delete_user", kwargs={"pk": self.kai.pk}))
        # The signed-in superuser cannot delete their own account
        self.assertNotContains(
            page, reverse("blogs:delete_user", kwargs={"pk": self.tim.pk})
        )
        self.assertContains(page, "Current account")

    def test_manage_users_search_filters_by_username_or_email(self):
        self.client.force_login(self.tim)
        page = self.client.get(reverse("blogs:manage_users"), {"q": "kai"})
        self.assertContains(page, reverse("blogs:user_posts", kwargs={"pk": self.kai.pk}))
        self.assertNotContains(page, reverse("blogs:user_posts", kwargs={"pk": self.mira.pk}))

        by_email = self.client.get(reverse("blogs:manage_users"), {"q": "tim@example"})
        self.assertContains(by_email, reverse("blogs:user_posts", kwargs={"pk": self.tim.pk}))
        self.assertNotContains(
            by_email, reverse("blogs:user_posts", kwargs={"pk": self.kai.pk})
        )

    def test_manage_users_search_with_no_match_shows_empty_state(self):
        self.client.force_login(self.tim)
        page = self.client.get(reverse("blogs:manage_users"), {"q": "nobody"})
        self.assertContains(page, "No users match")
        self.assertContains(page, "Show everyone")

    # ---------- Viewing one person's posts ----------

    def test_user_posts_page_lists_only_that_persons_posts(self):
        self.client.force_login(self.tim)
        page = self.client.get(reverse("blogs:user_posts", kwargs={"pk": self.kai.pk}))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Posts by kai")
        self.assertContains(page, "Kai&#x27;s first post")
        self.assertContains(page, "Kai&#x27;s second post")
        self.assertNotContains(page, "Mira&#x27;s note")
        # A superuser browsing someone else's posts can Delete but not Edit.
        self.assertNotContains(
            page, reverse("blogs:edit_post", kwargs={"pk": self.kai_post.pk})
        )
        self.assertContains(
            page, reverse("blogs:delete_post", kwargs={"pk": self.kai_post.pk})
        )
        self.assertContains(page, reverse("blogs:detail", kwargs={"pk": self.kai_post.pk}))

    def test_user_posts_page_shows_edit_for_the_superusers_own_posts(self):
        own = BlogPost.objects.create(
            title="Tim's own note", text="Written by Tim.", owner=self.tim
        )
        self.client.force_login(self.tim)
        page = self.client.get(reverse("blogs:user_posts", kwargs={"pk": self.tim.pk}))
        self.assertContains(page, reverse("blogs:edit_post", kwargs={"pk": own.pk}))
        self.assertContains(page, reverse("blogs:delete_post", kwargs={"pk": own.pk}))

    def test_user_posts_page_shows_an_empty_state(self):
        quiet = User.objects.create_user(username="quiet", password="pw-abc-12345")
        self.client.force_login(self.tim)
        page = self.client.get(reverse("blogs:user_posts", kwargs={"pk": quiet.pk}))
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Posts by quiet")
        self.assertContains(page, "No posts yet")
        self.assertContains(page, "0 posts")

    def test_user_posts_page_returns_404_for_a_missing_user(self):
        self.client.force_login(self.tim)
        response = self.client.get(
            reverse("blogs:user_posts", kwargs={"pk": 99999})
        )
        self.assertEqual(response.status_code, 404)

    # ---------- Deleting users ----------

    def test_delete_confirmation_lists_the_account_and_its_posts(self):
        self.client.force_login(self.tim)
        url = reverse("blogs:delete_user", kwargs={"pk": self.kai.pk})
        page = self.client.get(url)
        self.assertEqual(page.status_code, 200)
        self.assertContains(page, "Delete this account?")
        self.assertContains(page, "kai")
        self.assertContains(page, "Kai&#x27;s first post")
        self.assertContains(page, "Kai&#x27;s second post")
        self.assertContains(page, "2 posts")
        self.assertContains(page, "Keep the account")
        self.assertTrue(User.objects.filter(pk=self.kai.pk).exists())

    def test_post_deletes_user_posts_and_redirects_to_users(self):
        self.client.force_login(self.tim)
        url = reverse("blogs:delete_user", kwargs={"pk": self.kai.pk})
        response = self.client.post(url, follow=True)
        self.assertRedirects(response, reverse("blogs:manage_users"))
        self.assertContains(response, "User")
        self.assertContains(response, "was deleted")
        self.assertContains(response, "along with 2 posts")
        self.assertFalse(User.objects.filter(pk=self.kai.pk).exists())
        self.assertFalse(BlogPost.objects.filter(pk=self.kai_post.pk).exists())
        self.assertFalse(BlogPost.objects.filter(pk=self.kai_second.pk).exists())
        self.assertTrue(User.objects.filter(pk=self.mira.pk).exists())
        self.assertTrue(BlogPost.objects.filter(pk=self.mira_post.pk).exists())

    def test_deleting_a_user_removes_uploaded_images(self):
        media_root = tempfile.mkdtemp(prefix="tim-blog-users-")
        self.addCleanup(shutil.rmtree, media_root, True)
        with override_settings(MEDIA_ROOT=media_root):
            author = User.objects.create_user(username="poppy", password="pw-poppy-9876")
            post = BlogPost.objects.create(
                title="Poppy's photo post",
                text="Body.",
                owner=author,
                image=image_upload(),
            )
            name = post.image.name
            storage = post.image.storage
            self.assertTrue(storage.exists(name))

            self.client.force_login(self.tim)
            response = self.client.post(
                reverse("blogs:delete_user", kwargs={"pk": author.pk})
            )
            self.assertRedirects(response, reverse("blogs:manage_users"))
            self.assertFalse(User.objects.filter(pk=author.pk).exists())
            self.assertFalse(BlogPost.objects.filter(pk=post.pk).exists())
            self.assertFalse(storage.exists(name))

    def test_superuser_cannot_delete_their_own_account(self):
        self.client.force_login(self.tim)
        url = reverse("blogs:delete_user", kwargs={"pk": self.tim.pk})
        get_response = self.client.get(url)
        self.assertRedirects(get_response, reverse("blogs:manage_users"))
        post_response = self.client.post(url, follow=True)
        self.assertRedirects(post_response, reverse("blogs:manage_users"))
        self.assertContains(post_response, "cannot delete your own account")
        self.assertTrue(User.objects.filter(pk=self.tim.pk).exists())

    def test_deleting_a_user_without_posts_still_works(self):
        quiet = User.objects.create_user(username="quiet", password="pw-abc-12345")
        self.client.force_login(self.tim)
        response = self.client.post(
            reverse("blogs:delete_user", kwargs={"pk": quiet.pk}), follow=True
        )
        self.assertRedirects(response, reverse("blogs:manage_users"))
        self.assertContains(response, "was deleted")
        self.assertFalse(User.objects.filter(pk=quiet.pk).exists())

    def test_delete_missing_user_returns_404(self):
        self.client.force_login(self.tim)
        response = self.client.get(reverse("blogs:delete_user", kwargs={"pk": 99999}))
        self.assertEqual(response.status_code, 404)

    def test_deleting_a_user_keeps_review_records_and_clears_reviewer(self):
        application = AccountApplication.objects.create(
            username="jimmy",
            password_hash=make_password("orchid-71-cloud"),
        )
        jane = User.objects.create_superuser(
            username="jane", email="jane@example.com", password="pw-jane-27283"
        )
        application.reject(jane)
        self.client.force_login(self.tim)
        self.client.post(reverse("blogs:delete_user", kwargs={"pk": jane.pk}))
        application.refresh_from_db()
        self.assertEqual(application.username, "jimmy")
        self.assertIsNone(application.decided_by)
