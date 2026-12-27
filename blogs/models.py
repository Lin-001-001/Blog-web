from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import models
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone
from django.utils.text import Truncator


class BlogPost(models.Model):
    """One article published on Tim's blog."""

    title = models.CharField(max_length=160)
    text = models.TextField()
    image = models.ImageField(upload_to="posts/%Y/%m/", blank=True, null=True)
    date_added = models.DateTimeField(auto_now_add=True)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="blog_posts",
    )

    class Meta:
        ordering = ["-date_added", "-pk"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("blogs:detail", kwargs={"pk": self.pk})

    # ------------------------------------------------------------------
    # Presentation helpers
    #
    # The form asks for a title, text and an optional cover image, so the
    # card's tag and default cover are inferred from what the post is
    # about. Keyword rules keep the database schema minimal while letting
    # real posts show a matching cover; an uploaded image always wins.
    # ------------------------------------------------------------------

    TAG_RULES = (
        (
            "Project 02 · Matplotlib",
            ("iris", "classifier", "matplotlib", "petal", "decision boundar"),
        ),
        (
            "Project 01 · NumPy",
            ("numpy", "encoder", "openclip", "patch", "token", "vit-b"),
        ),
        ("Web notes", ("django", "request", "template", "http")),
    )
    DEFAULT_TAG = "Notebook"

    COVERS = {
        "Project 02 · Matplotlib": (
            "blogs/img/cover-iris.png",
            "Scatter plot of 150 iris flowers with the predicted regions of a logistic regression classifier.",
        ),
        "Project 01 · NumPy": (
            "blogs/img/cover-encoder.svg",
            "Illustration: one image split into 49 patches and turned into a 512-number output token.",
        ),
        "Web notes": (
            "blogs/img/cover-notebook.svg",
            "Illustration of an open notebook with a sprig of leaves.",
        ),
        "Notebook": (
            "blogs/img/cover-notebook.svg",
            "Illustration of an open notebook with a sprig of leaves.",
        ),
    }

    @property
    def tag(self):
        haystack = f"{self.title}\n{self.text}".lower()
        for label, keywords in self.TAG_RULES:
            if any(keyword in haystack for keyword in keywords):
                return label
        return self.DEFAULT_TAG

    @property
    def cover(self):
        """Static path of the default cover (used when no image is uploaded)."""
        return self.COVERS[self.tag][0]

    @property
    def cover_alt(self):
        return self.COVERS[self.tag][1]

    @property
    def cover_url(self):
        """Uploaded image if there is one, otherwise the matching default cover."""
        if self.image:
            return self.image.url
        return static(self.cover)

    @property
    def cover_alt_text(self):
        if self.image:
            return f"Cover image for {self.title}"
        return self.cover_alt

    @property
    def excerpt(self):
        """First paragraph of the post, trimmed for the homepage card."""
        paragraphs = [p.strip() for p in self.text.split("\n\n") if p.strip()]
        first = paragraphs[0] if paragraphs else self.text
        return Truncator(first).words(22, truncate="\u2026")


class AccountApplication(models.Model):
    """A visitor's request for an account, approved or declined by a superuser."""

    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    STATUS_CHOICES = (
        (PENDING, "Pending"),
        (APPROVED, "Approved"),
        (REJECTED, "Declined"),
    )

    username = models.CharField(max_length=150)
    email = models.EmailField(blank=True)
    message = models.TextField(blank=True)
    # The password is hashed when the application is filed, so no plaintext
    # password is ever stored; approving copies this hash onto the new user.
    password_hash = models.CharField(max_length=128)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    decided_at = models.DateTimeField(null=True, blank=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="reviewed_applications",
    )

    class Meta:
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        return f"{self.username} ({self.get_status_display().lower()})"

    @property
    def is_pending(self):
        return self.status == self.PENDING

    def approve(self, reviewer):
        """Create the account with the applicant's chosen password and close the request."""
        if self.status != self.PENDING:
            raise ValueError("This application has already been reviewed.")
        User = get_user_model()
        if User.objects.filter(username__iexact=self.username).exists():
            raise ValueError(
                f"The username \u201c{self.username}\u201d is already taken, so it cannot be approved."
            )
        user = User(username=self.username, email=self.email)
        user.password = self.password_hash
        user.save()
        self.status = self.APPROVED
        self.decided_at = timezone.now()
        self.decided_by = reviewer
        self.save(update_fields=["status", "decided_at", "decided_by"])
        return user

    def reject(self, reviewer):
        """Decline the request without creating any account."""
        if self.status != self.PENDING:
            raise ValueError("This application has already been reviewed.")
        self.status = self.REJECTED
        self.decided_at = timezone.now()
        self.decided_by = reviewer
        self.save(update_fields=["status", "decided_at", "decided_by"])
