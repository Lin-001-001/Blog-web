from django.contrib import admin

from .models import AccountApplication, BlogPost


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "date_added")
    list_filter = ("owner", "date_added")
    search_fields = ("title", "text")
    date_hierarchy = "date_added"
    ordering = ("-date_added", "-pk")


@admin.register(AccountApplication)
class AccountApplicationAdmin(admin.ModelAdmin):
    """Read-only admin view of applications; approvals live on /accounts/applications/."""

    list_display = ("username", "email", "status", "created_at", "decided_at", "decided_by")
    list_filter = ("status", "created_at")
    search_fields = ("username", "email", "message")
    readonly_fields = ("username", "email", "message", "status", "created_at", "decided_at", "decided_by")
