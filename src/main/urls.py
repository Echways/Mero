from django.contrib.auth.views import PasswordChangeView
from django.urls import include, path, reverse_lazy

from .views import (
    EventDetailView,
    EventRegistrationCreateView,
    MainView,
    ProfileEventsView,
    ProfileEventVideosView,
    ProfileView,
    UserRegView,
    export_event_registrations_csv,
    healthcheck,
    private_media,
)

urlpatterns = [
    path("media/<path:path>", private_media, name="private_media"),
    path("", MainView.as_view(), name="main"),
    path("account/profile/", ProfileView.as_view(), name="profileview"),
    path("account/signup/", UserRegView.as_view(), name="signup"),
    path("account/", include("django.contrib.auth.urls")),
    path("events/<int:pk>/", EventDetailView.as_view(), name="event_detail"),
    path("events/register/", EventRegistrationCreateView.as_view(), name="event_registration"),
    path(
        "events/<int:pk>/registrations/export/",
        export_event_registrations_csv,
        name="event_registrations_export",
    ),
    path("health/", healthcheck, name="healthcheck"),
    path(
        "account/passwordchange/",
        PasswordChangeView.as_view(
            template_name="change_password.html", success_url=reverse_lazy("password_change_done")
        ),
        name="passwordchange",
    ),
    path("account/profile/events/", ProfileEventsView.as_view(), name="profileevents"),
    path(
        "account/profile/events/videos/",
        ProfileEventVideosView.as_view(),
        name="profileeventvideos",
    ),
]
