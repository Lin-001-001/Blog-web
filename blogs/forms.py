from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.core.exceptions import ValidationError

from .models import AccountApplication, BlogPost

User = get_user_model()

MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB


class CoverImageInput(forms.ClearableFileInput):
    """Clearable file input rendered with the blog's own markup and classes."""

    template_name = "blogs/widgets/clearable_file_input.html"


class PostForm(forms.ModelForm):
    """The fields an author may change: title, text and an optional image.

    The owner and the post ID are supplied by the view, never by the form.
    """

    image = forms.ImageField(
        required=False,
        label="Cover image (optional)",
        help_text=(
            "Optional. A JPG, PNG or WebP file up to 5 MB. When you add one it replaces "
            "the default illustration on the homepage card and at the top of the article."
        ),
        widget=CoverImageInput(attrs={"accept": "image/*"}),
    )

    class Meta:
        model = BlogPost
        fields = ["title", "text", "image"]
        labels = {
            "title": "Title",
            "text": "Article",
        }
        widgets = {
            "title": forms.TextInput(
                attrs={
                    "placeholder": "Give your post a clear headline",
                    "autocomplete": "off",
                }
            ),
            "text": forms.Textarea(
                attrs={
                    "rows": 12,
                    "placeholder": "Write your article here...",
                }
            ),
        }

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if not title:
            raise forms.ValidationError("This field is required.")
        return title

    def clean_image(self):
        image = self.cleaned_data.get("image")
        # False means "clear the current image" and must stay False so the
        # model field clears it; only real uploads are size-checked.
        if image and getattr(image, "size", 0) > MAX_IMAGE_BYTES:
            raise forms.ValidationError(
                "That image is larger than 5 MB. Please choose a smaller file."
            )
        return image


class ApplicationForm(forms.Form):
    """A visitor's request for an account; reviewed later by a superuser."""

    username = forms.CharField(
        max_length=150,
        label="Username",
        widget=forms.TextInput(
            attrs={"autocomplete": "username", "placeholder": "Pick a username"}
        ),
        help_text="Letters, digits and @/./+/-/_ only.",
    )
    email = forms.EmailField(
        required=False,
        label="Email (optional)",
        widget=forms.EmailInput(
            attrs={"autocomplete": "email", "placeholder": "you@example.com"}
        ),
        help_text="Only used so Tim can reach you about the account.",
    )
    password1 = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
        help_text="At least 8 characters, not entirely numeric, not too common.",
    )
    password2 = forms.CharField(
        label="Confirm password",
        widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
    )
    message = forms.CharField(
        required=False,
        label="Note for Tim (optional)",
        widget=forms.Textarea(
            attrs={
                "rows": 3,
                "class": "field-short",
                "placeholder": "Who are you, and what would you like to write about?",
            }
        ),
    )

    def clean_username(self):
        username = self.cleaned_data["username"].strip()
        if not username:
            raise forms.ValidationError("This field is required.")
        UnicodeUsernameValidator()(username)
        if User.objects.filter(username__iexact=username).exists():
            raise forms.ValidationError(
                "That username already has an account \u2014 try signing in instead."
            )
        if AccountApplication.objects.filter(
            username__iexact=username, status=AccountApplication.PENDING
        ).exists():
            raise forms.ValidationError(
                "An application for that username is already waiting for review."
            )
        return username

    def clean(self):
        cleaned = super().clean()
        password1 = cleaned.get("password1")
        password2 = cleaned.get("password2")
        if password1 and password2:
            if password1 != password2:
                self.add_error("password2", "The two passwords do not match.")
            else:
                try:
                    validate_password(
                        password1, user=User(username=cleaned.get("username") or "")
                    )
                except ValidationError as error:
                    self.add_error("password1", error)
        return cleaned
