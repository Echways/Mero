import csv
from datetime import timedelta
from io import StringIO
from unittest.mock import patch

import pytest
from django.contrib.auth.models import Permission
from django.core import mail
from django.urls import reverse
from django.utils import timezone

from main.models import Event, EventRegistration, NewUser

pytestmark = pytest.mark.django_db


@pytest.fixture
def event():
    now = timezone.now()
    return Event.objects.create(title="Фестиваль", starts_at=now, ends_at=now + timedelta(hours=2))


@pytest.fixture
def user():
    return NewUser.objects.create_user(username="visitor", email="me@example.org")


@pytest.fixture
def data(event):
    return dict(
        first_name="Иван", last_name="Петров", email="me@example.org", event=event.pk, ticket_type=1
    )


@pytest.mark.parametrize(
    "name", ["passwordchange", "profileview", "profileevents", "profileeventvideos"]
)
def test_login_redirect(client, name):
    url = reverse(name)
    assert client.get(url).url == f"/account/login/?next={url}"


def test_registration(client, event, data):
    assert "Сейчас идёт" in client.get(event.get_absolute_url()).text
    url = reverse("event_registration")
    assert client.get(url, {"event": event.pk}).context["form"]["event"].value() == event.pk
    assert "Билет отправлен" in client.post(url, data, follow=True).text
    assert mail.outbox[0].to == [data["email"]]
    assert event.title in mail.outbox[0].body
    assert EventRegistration.objects.get().user is None


@pytest.mark.parametrize("result", [OSError("smtp"), 0])
def test_mail_failure(client, data, result):
    with patch("main.views.send_ticket_email", side_effect=[result]):
        response = client.post(reverse("event_registration"), data, follow=True)
    assert "письмо не отправлено" in response.text
    assert EventRegistration.objects.count() == 1


def test_closed(client, event, data):
    event.ends_at = event.starts_at
    event.save()
    url = reverse("event_registration")
    assert event.title not in client.get(url).text
    assert "завершилось" in client.get(event.get_absolute_url()).text
    assert client.post(url, data).context["form"].has_error("event")
    assert not EventRegistration.objects.exists()


def test_personal_events(client, user, event, data):
    url = reverse("event_registration")
    client.post(url, data)
    client.force_login(user)
    assert event.title not in client.get(reverse("profileevents")).text
    client.post(url, data)
    assert event.title in client.get(reverse("profileevents")).text
    client.force_login(NewUser.objects.create_user(username="other"))
    assert event.title not in client.get(reverse("profileevents")).text


def test_profile(client, user):
    client.force_login(user)
    response = client.post(
        reverse("profileview"),
        {"email": user.email, "first_name": "Анна", "is_staff": "1"},
        follow=True,
    )
    user.refresh_from_db()
    assert user.first_name == "Анна" and not user.is_staff
    assert "Профиль сохранён" in response.text


def test_export(client, user, event, data):
    data.pop("event")
    event.registrations.create(**{**data, "first_name": "  =1+1"})
    url = reverse("event_registrations_export", args=[event.pk])
    assert client.get(url).status_code == 302
    user.is_staff = True
    user.save()
    client.force_login(user)
    assert client.get(url).status_code == 403
    user.user_permissions.add(Permission.objects.get(codename="view_eventregistration"))
    response = client.get(url)
    assert "no-store" in response["Cache-Control"]
    assert "attachment" in response["Content-Disposition"]
    header, row = csv.reader(StringIO(response.content.decode()))
    assert header[0] == "Имя" and row[:2] == ["'  =1+1", "Петров"]
    user.is_staff = False
    user.save()
    assert client.get(url).status_code == 403


def test_account_cycle(client):
    password = "rAin-water!23689"
    account = dict(
        username="reader", email="read@example.org", password1=password, password2=password
    )
    assert client.post(reverse("signup"), account).url == reverse("login")
    assert client.post(reverse("signup"), account).context["form"].errors
    assert (
        client.post(
            reverse("login"),
            {"username": "reader", "password": password, "next": "/account/profile/events/"},
        ).url
        == "/account/profile/events/"
    )
    new = "WInter?87!spring"
    assert (
        client.post(
            reverse("passwordchange"),
            {"old_password": password, "new_password1": new, "new_password2": new},
            follow=True,
        ).status_code
        == 200
    )
    assert client.get(reverse("profileview")).status_code == 200
    assert client.get(reverse("logout")).status_code == 405
    client.post(reverse("logout"))
    assert client.get(reverse("profileview")).status_code == 302
    assert client.login(username="reader", password=new)


def test_reset_password(client, user):
    user.set_password("Before-Reset!012")
    user.save()
    response = client.post(reverse("password_reset"), {"email": user.email}, follow=True)
    assert "Проверьте почту" in response.text
    link = next(line for line in mail.outbox[0].body.splitlines() if "/reset/" in line)
    confirm = client.get(link.strip(), follow=True)
    assert confirm.context["validlink"]
    password = "After-Reset!984"
    response = client.post(
        confirm.request["PATH_INFO"],
        {"new_password1": password, "new_password2": password},
        follow=True,
    )
    assert "Новый пароль сохранён" in response.text
    assert client.login(username=user.username, password=password)


def test_missing_ticket(client, event, data):
    event.ticket_image = "events/tickets/missing.jpg"
    event.save()
    assert (
        "письмо не отправлено" in client.post(reverse("event_registration"), data, follow=True).text
    )
    assert not mail.outbox


def test_catalogue(client, event):
    Event.objects.bulk_create(
        [Event(title=str(i), starts_at=event.starts_at, ends_at=event.ends_at) for i in range(12)]
    )
    assert len(client.get("/").context["events"]) == 12
    assert len(client.get("/?page=2").context["events"]) == 1
    assert client.get("/?page=3").status_code == 404


def test_calendar_boundary(client, event):
    now = timezone.localtime().replace(hour=23, minute=50)
    event.starts_at = now + timedelta(minutes=15)
    event.ends_at = now + timedelta(hours=2)
    event.save()
    with patch("main.views.timezone.now", return_value=now):
        assert "Через 1 день" in client.get(event.get_absolute_url()).text


def test_video_list(client, user, event):
    client.force_login(user)
    url = reverse("profileeventvideos")
    assert "Видео пока нет" in client.get(url).text
    event.videos.create(video="events/videos/one.mp4")
    assert "one.mp4" not in client.get(url).text
    for _ in range(2):
        event.registrations.create(user=user, first_name="A", last_name="B", email=user.email)
    assert client.get(url).text.count("one.mp4") == 1


def test_duplicate_email(client, user):
    profile = NewUser.objects.create_user(username="second", email="other@example.org")
    client.force_login(profile)
    response = client.post(reverse("profileview"), {"email": user.email})
    assert response.context["form"].has_error("email")
    profile.refresh_from_db()
    assert profile.email == "other@example.org"


def test_protected_files(client, settings, tmp_path, user, event):
    settings.MEDIA_ROOT = tmp_path
    video = event.videos.create(video="events/videos/hello world.mp4")
    file = tmp_path / video.video.name
    file.parent.mkdir(parents=True)
    file.write_bytes(b"sample")
    url = video.video.url
    assert client.get(url).status_code == 302
    client.force_login(user)
    assert client.get(url).status_code == 404
    event.registrations.create(user=user, first_name="A", last_name="B", email=user.email)
    assert b"".join(client.get(url).streaming_content) == b"sample"
    settings.USE_ACCEL_REDIRECT = True
    assert client.get(url)["X-Accel-Redirect"] == "/_protected/events/videos/hello%20world.mp4"
    event.ticket_image = "events/tickets/photo.jpg"
    event.save()
    assert client.get(event.ticket_image.url).status_code == 404
    admin = NewUser.objects.create_superuser(
        username="admin", email="staff@example.org", password=None
    )
    client.force_login(admin)
    assert client.get(url).status_code == 200
    assert client.get(event.ticket_image.url).status_code == 200
