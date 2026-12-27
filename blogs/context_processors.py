from .models import AccountApplication


def review_badge(request):
    """Show superusers how many account applications are waiting, in the header."""
    user = getattr(request, "user", None)
    if user is not None and user.is_authenticated and user.is_superuser:
        pending = AccountApplication.objects.filter(
            status=AccountApplication.PENDING
        ).count()
        return {"pending_applications": pending}
    return {}
