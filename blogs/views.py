from functools import wraps

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import make_password
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import ApplicationForm, PostForm
from .models import AccountApplication, BlogPost

User = get_user_model()


def can_edit_post(user, post):
    """Editing belongs to the author only."""
    return user.is_authenticated and user == post.owner


def can_delete_post(user, post):
    """Authors can delete their own posts; superusers can delete any post."""
    return user.is_authenticated and (user == post.owner or user.is_superuser)


def superuser_required(view):
    """Allow only superusers; guests are sent to login, others get a 403."""

    @login_required
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_superuser:
            raise PermissionDenied("Only a superuser can review account applications.")
        return view(request, *args, **kwargs)

    return wrapper


def home(request):
    """Public homepage: introduce Tim and list every post, newest first."""
    posts = BlogPost.objects.select_related("owner").order_by("-date_added", "-pk")
    return render(request, "blogs/home.html", {"posts": posts})


def about(request):
    """Public about page: who writes here and how the blog works."""
    return render(request, "blogs/about.html")


def detail(request, pk):
    """Public article page: show the full text of one post."""
    post = get_object_or_404(BlogPost.objects.select_related("owner"), pk=pk)
    return render(request, "blogs/detail.html", {"post": post})


@login_required
def new_post(request):
    """Create one post (with an optional cover image) owned by the signed-in user."""
    if request.method == "POST":
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.owner = request.user
            post.save()
            messages.success(request, "Your post is now published.")
            return redirect("blogs:detail", pk=post.pk)
    else:
        form = PostForm()
    return render(request, "blogs/new_post.html", {"form": form})


@login_required
def edit_post(request, pk):
    """Update an existing post: only its author may do this."""
    post = get_object_or_404(BlogPost, pk=pk)

    # Check the signed-in user against the post owner before touching the form.
    if not can_edit_post(request.user, post):
        raise PermissionDenied("Only the author can edit this post.")

    old_image = post.image.name if post.image else ""
    if request.method == "POST":
        form = PostForm(request.POST, request.FILES, instance=post)
        if form.is_valid():
            saved = form.save()
            new_image = saved.image.name if saved.image else ""
            if old_image and old_image != new_image:
                # The image was replaced or cleared; drop the old file.
                saved.image.storage.delete(old_image)
            messages.success(request, "Your changes have been saved.")
            return redirect("blogs:detail", pk=post.pk)
    else:
        form = PostForm(instance=post)
    return render(
        request,
        "blogs/edit_post.html",
        {"form": form, "post": post},
    )


@login_required
def delete_post(request, pk):
    """Delete a post after confirmation: its author, or a superuser, may do this."""
    post = get_object_or_404(BlogPost, pk=pk)

    if not can_delete_post(request.user, post):
        raise PermissionDenied(
            "Only the author or a superuser can delete this post."
        )

    if request.method == "POST":
        title = post.title
        if post.image:
            post.image.delete(save=False)
        post.delete()
        messages.success(request, f"\u201c{title}\u201d has been deleted.")
        return redirect("blogs:home")
    return render(
        request,
        "blogs/delete_post.html",
        {"post": post, "is_owner": post.owner == request.user},
    )


# --------------------------------------------------------------------------
# Account applications
# --------------------------------------------------------------------------


def apply_account(request):
    """Public form: a visitor asks for an account; a superuser decides later."""
    if request.user.is_authenticated:
        messages.info(request, "You already have an account and are signed in.")
        return redirect("blogs:home")

    if request.method == "POST":
        form = ApplicationForm(request.POST)
        if form.is_valid():
            application = AccountApplication.objects.create(
                username=form.cleaned_data["username"],
                email=form.cleaned_data["email"],
                message=form.cleaned_data["message"],
                password_hash=make_password(form.cleaned_data["password1"]),
            )
            # One-shot flag so the confirmation page survives a refresh
            # without re-submitting the form.
            request.session["application_sent"] = application.pk
            return redirect("blogs:application_sent")
    else:
        form = ApplicationForm()
    return render(request, "blogs/apply.html", {"form": form})


def application_sent(request):
    """Confirmation shown right after a visitor sends an application."""
    pk = request.session.pop("application_sent", None)
    application = (
        AccountApplication.objects.filter(pk=pk).first() if pk is not None else None
    )
    if application is None:
        return redirect("blogs:apply")
    return render(request, "blogs/apply_done.html", {"application": application})


@superuser_required
def applications(request):
    """Superuser inbox: pending requests on top, recent decisions below."""
    all_applications = AccountApplication.objects.select_related("decided_by")
    pending = all_applications.filter(status=AccountApplication.PENDING).order_by(
        "created_at", "pk"
    )
    reviewed = all_applications.exclude(status=AccountApplication.PENDING).order_by(
        "-decided_at", "-pk"
    )[:10]
    return render(
        request,
        "blogs/applications.html",
        {"pending": pending, "reviewed": reviewed},
    )


@superuser_required
@require_POST
def decide_application(request, pk):
    """Approve (create the account) or decline one pending application."""
    application = get_object_or_404(AccountApplication, pk=pk)
    action = request.POST.get("action")

    if not application.is_pending:
        messages.info(
            request,
            f"The application from \u201c{application.username}\u201d has already been reviewed.",
        )
        return redirect("blogs:applications")

    try:
        if action == "approve":
            application.approve(request.user)
            messages.success(
                request,
                f"Account \u201c{application.username}\u201d approved \u2014 they can sign in now.",
            )
        elif action == "reject":
            application.reject(request.user)
            messages.success(
                request,
                f"Application from \u201c{application.username}\u201d declined.",
            )
        else:
            messages.error(request, "That decision was not recognised.")
    except ValueError as error:
        messages.error(request, str(error))

    return redirect("blogs:applications")


@superuser_required
def delete_application(request, pk):
    """Remove an application record; GET confirms, POST deletes.

    This only tidies the review history. An account that an approved
    application created is a separate row in the users table and stays.
    """
    application = get_object_or_404(AccountApplication, pk=pk)
    if request.method == "POST":
        username = application.username
        application.delete()
        messages.success(
            request, f"Application record for \u201c{username}\u201d was deleted."
        )
        return redirect("blogs:applications")
    return render(
        request, "blogs/delete_application.html", {"application": application}
    )


# --------------------------------------------------------------------------
# User management (superusers only)
# --------------------------------------------------------------------------


@superuser_required
def manage_users(request):
    """People directory: every account, its post count and management links."""
    query = (request.GET.get("q") or "").strip()
    users = User.objects.annotate(post_count=Count("blog_posts")).order_by(
        "-is_superuser", "username"
    )
    if query:
        users = users.filter(
            Q(username__icontains=query) | Q(email__icontains=query)
        )
    users = list(users)

    every_user = User.objects.all()
    return render(
        request,
        "blogs/manage_users.html",
        {
            "users": users,
            "query": query,
            "total_users": every_user.count(),
            "total_superusers": every_user.filter(is_superuser=True).count(),
            "total_posts": BlogPost.objects.count(),
        },
    )


@superuser_required
def user_posts(request, pk):
    """Browse one person's posts with read, edit and delete shortcuts."""
    owner = get_object_or_404(User, pk=pk)
    posts = list(
        owner.blog_posts.select_related("owner").order_by("-date_added", "-pk")
    )
    return render(
        request,
        "blogs/user_posts.html",
        {"owner": owner, "posts": posts, "post_count": len(posts)},
    )


@superuser_required
def delete_user(request, pk):
    """Delete another account and the posts (with images) it owns.

    A superuser can never delete the account they are signed in with, so
    the site cannot lock itself out. GET shows what will go; POST removes it.
    """
    target = get_object_or_404(User, pk=pk)

    if target == request.user:
        messages.error(
            request, "You cannot delete your own account while signed in with it."
        )
        return redirect("blogs:manage_users")

    posts = list(target.blog_posts.all())
    if request.method == "POST":
        username = target.get_username()
        for post in posts:
            if post.image:
                post.image.delete(save=False)
        target.delete()
        if posts:
            detail = (
                f" along with {len(posts)} post{'s' if len(posts) != 1 else ''}"
                " and any uploaded images"
            )
        else:
            detail = ""
        messages.success(request, f"User \u201c{username}\u201d was deleted{detail}.")
        return redirect("blogs:manage_users")

    return render(
        request,
        "blogs/delete_user.html",
        {"target": target, "posts": posts},
    )
