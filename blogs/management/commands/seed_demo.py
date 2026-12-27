"""Populate the demo blog with the two accounts and two posts used in the report.

Usage:
    python manage.py seed_demo

What it does:
1. Creates the superuser / author ``tim`` and the second account ``kai``.
2. Signs in to the Django admin site as ``tim`` and adds two BlogPosts through
   the real admin add form (so the records are created the same way a human
   would add them at /admin/). Both posts come from Tim's own course projects:
   Project 01 (NumPy image encoder) and Project 02 (Matplotlib iris charts).
3. Backdates the two posts so the newest-first ordering is visible.

Running it again is safe: existing users and posts are left untouched.
"""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.test import Client
from django.urls import reverse
from django.utils import timezone

from blogs.models import BlogPost

User = get_user_model()

TIM_PASSWORD = "tim-blog-2026"
KAI_PASSWORD = "kai-blog-2026"

POSTS = [
    {
        "title": "One image, 49 patches, 512 numbers",
        "text": (
            "For my first project I rebuilt the image tower of OpenCLIP ViT-B/32 using only "
            "NumPy. No PyTorch, no GPU and no OpenCLIP package — just arrays, a few supplied "
            "helper functions and 152 learned visual tensors saved in a single .npz file.\n\n"
            "The pipeline starts with a 224\u00d7224 image and a patch size of 32, so the "
            "picture is cut into a 7\u00d77 grid of 49 patches. Each 32\u00d732\u00d73 patch is "
            "flattened to 3,072 numbers, projected to width 768 and given a learned position. "
            "A CLS token is prepended, which makes 50 tokens ready for twelve transformer "
            "blocks.\n\n"
            "Each block is ordinary linear algebra with strict bookkeeping: LayerNorm, twelve "
            "attention heads of width 64, scores scaled by the square root of the head width, "
            "softmax coefficients, weighted values, a merged head projection, then a "
            "3,072-wide MLP with exact erf GELU — plus two residual additions. The supplied "
            "weights store linear layers as [out, in], so every matrix multiply has to respect "
            "that layout.\n\n"
            "At the end I keep only the CLS row, apply a final Norm, project 768 to 512 and "
            "rescale the vector to unit length. All ten test images match the independent "
            "reference within atol 2e-5. Every output token has norm 1.000, and the first one "
            "begins -0.0352, -0.0174, 0.0091, 0.0101, 0.0299 ...\n\n"
            "The lesson was less about attention than about debugging: when two arrays "
            "disagree, print every intermediate shape and find the first stage that drifts. "
            "For me that was a head reshape that mixed batches with heads. After that fix, the "
            "whole forward pass fell into place.\n\n"
            "Next term this encoder becomes the image tower of the full multimodal model. For "
            "now I like that 49 patches and enough NumPy can turn a photograph into 512 "
            "numbers that actually mean something."
        ),
        "days_ago": 8,
    },
    {
        "title": "Why my iris chart needed three panels",
        "text": (
            "My second project looked almost too simple: show what two classifiers predict on "
            "the iris dataset. I kept two features — petal length and petal width, both in "
            "centimetres — and split the 150 flowers into 105 for training and 45 for "
            "validation, keeping the three species balanced in each half.\n\n"
            "The first chart was a map. Logistic regression paints three straight, infinite "
            "borders and scores 41 of 45 validation flowers (0.911). A random forest with 100 "
            "trees instead builds staircases that wrap around individual training flowers; it "
            "scores 43 of 45 (0.956). Placed side by side, the two pictures explain the gap "
            "better than a single accuracy number: setosa is easy for both, while versicolor "
            "and virginica overlap around petal width 1.5 to 1.8 cm.\n\n"
            "Winning labels are only half the story, so each classifier also got three "
            "probability panels, one per species, sharing a fixed 0 to 1 colour scale. The "
            "logistic panels show a clean gradient; the forest panels are almost hard-edged, "
            "because its votes jump from 0 to 1 across a single tree's threshold. That is a "
            "real property of the model, not a plotting bug.\n\n"
            "For the 3D task I dropped setosa and fitted a binary logistic model on all 100 "
            "remaining flowers using sepal width, petal length and petal width. The plane "
            "where P(virginica) = 0.5 slices diagonally between the two clouds, with a few "
            "versicolor points on the virginica side — the same overlap as the 2D chart, now "
            "in three dimensions.\n\n"
            "My extension replayed the saved training run: 301 epochs of weights and biases "
            "from learning_states.npz, rendered as an animation. The boundary starts almost "
            "flat, swings toward versicolor in the early epochs, then settles; training "
            "accuracy ends at 0.971 and validation at 0.911. Seeing the line move made me "
            "understand the difference between fitting and generalising.\n\n"
            "So one chart became three panels, one boundary, and one replay. Next time a "
            "result looks obvious, that is probably the moment to draw it a second way."
        ),
        "days_ago": 3,
    },
]


class Command(BaseCommand):
    help = "Create the demo accounts (tim, kai) and two posts added through the admin site."

    def handle(self, *args, **options):
        tim, created = User.objects.get_or_create(
            username="tim",
            defaults={"email": "tim@example.com"},
        )
        if created:
            tim.is_staff = True
            tim.is_superuser = True
            tim.set_password(TIM_PASSWORD)
            tim.save()
            self.stdout.write(self.style.SUCCESS("Created superuser 'tim'."))
        else:
            self.stdout.write("User 'tim' already exists - left unchanged.")

        kai, created = User.objects.get_or_create(
            username="kai",
            defaults={"email": "kai@example.com"},
        )
        if created:
            kai.set_password(KAI_PASSWORD)
            kai.save()
            self.stdout.write(self.style.SUCCESS("Created second account 'kai'."))
        else:
            self.stdout.write("User 'kai' already exists - left unchanged.")

        if BlogPost.objects.exists():
            self.stdout.write("Posts already exist - nothing to add.")
            return

        # Add the two posts through the real admin add form, signed in as tim.
        client = Client()
        if not client.login(username="tim", password=TIM_PASSWORD):
            self.stderr.write(self.style.ERROR("Could not sign in as 'tim'."))
            return

        add_url = reverse("admin:blogs_blogpost_add")
        for entry in POSTS:
            response = client.post(
                add_url,
                {"title": entry["title"], "text": entry["text"], "owner": tim.pk},
            )
            if response.status_code != 302:
                self.stderr.write(
                    self.style.ERROR(
                        f"Admin form rejected '{entry['title']}' (status {response.status_code})."
                    )
                )
                continue
            post = BlogPost.objects.filter(title=entry["title"], owner=tim).order_by("-pk").first()
            BlogPost.objects.filter(pk=post.pk).update(
                date_added=timezone.now() - timedelta(days=entry["days_ago"])
            )
            self.stdout.write(
                self.style.SUCCESS(f"Added post #{post.pk} '{post.title}' via /admin/.")
            )

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS("Demo data is ready."))
        self.stdout.write(f"  Author account : tim / {TIM_PASSWORD}  (superuser)")
        self.stdout.write(f"  Other account  : kai / {KAI_PASSWORD}")
        self.stdout.write(f"  Posts in blog  : {BlogPost.objects.count()}")
