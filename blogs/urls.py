from django.urls import path

from . import views

app_name = "blogs"

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("posts/new/", views.new_post, name="new_post"),
    path("posts/<int:pk>/", views.detail, name="detail"),
    path("posts/<int:pk>/edit/", views.edit_post, name="edit_post"),
    path("posts/<int:pk>/delete/", views.delete_post, name="delete_post"),
    # Account applications: visitors apply, superusers approve or decline.
    path("accounts/apply/", views.apply_account, name="apply"),
    path("accounts/apply/sent/", views.application_sent, name="application_sent"),
    path("accounts/applications/", views.applications, name="applications"),
    path(
        "accounts/applications/<int:pk>/decide/",
        views.decide_application,
        name="decide_application",
    ),
    path(
        "accounts/applications/<int:pk>/delete/",
        views.delete_application,
        name="delete_application",
    ),
    # User management: superusers browse accounts, posts and delete people.
    path("accounts/users/", views.manage_users, name="manage_users"),
    path("accounts/users/<int:pk>/posts/", views.user_posts, name="user_posts"),
    path("accounts/users/<int:pk>/delete/", views.delete_user, name="delete_user"),
]
