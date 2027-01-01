from django.conf import settings
from django.contrib import admin
from django.urls import URLPattern, URLResolver, include, path, re_path
from django.views.static import serve

urlpatterns: list[URLPattern | URLResolver] = [
    path("admin/", admin.site.urls),
]
if settings.DEBUG:
    urlpatterns.append(
        re_path(
            r"^media/(?P<path>events/(?:promos|hosts)/[^/]+)$",
            serve,
            {"document_root": settings.MEDIA_ROOT},
        )
    )
urlpatterns.append(path("", include("main.urls")))
