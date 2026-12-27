from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", include("blogs.urls")),
]

if settings.DEBUG:
    # Serve uploaded cover images during development (collectstatic / a web
    # server handles MEDIA_ROOT in production).
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
