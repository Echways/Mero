import logging
from urllib.parse import quote

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpResponse, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.generic import CreateView, DetailView, ListView, UpdateView
from django.views.static import serve

from .forms import EventRegistrationForm, ProfileForm, SignUpForm
from .models import Event, EventVideo
from .services.exports import build_event_registrations_csv_response
from .services.notifications import send_ticket_email
from .utils import pluralize_days

logger = logging.getLogger(__name__)


class MainView(ListView):
    model = Event
    template_name = "index.html"
    context_object_name = "events"
    paginate_by = 12

    def get_queryset(self):
        return Event.objects.filter(ends_at__gt=timezone.now())


class ProfileView(LoginRequiredMixin, UpdateView):
    form_class = ProfileForm
    template_name = "profileview.html"
    success_url = reverse_lazy("profileview")

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        self.object = form.save(commit=False)
        self.object.save(update_fields=form.Meta.fields)
        response = HttpResponseRedirect(self.get_success_url())
        messages.success(self.request, "Профиль сохранён.")
        return response


class ProfileEventsView(LoginRequiredMixin, MainView):
    template_name = "person_event.html"

    def get_queryset(self):
        return Event.objects.filter(registrations__user=self.request.user).distinct()


class ProfileEventVideosView(LoginRequiredMixin, ListView):
    template_name = "person_event_videos.html"
    context_object_name = "videos"
    paginate_by = 12

    def get_queryset(self):
        return member_videos(self.request.user).select_related("event")


class UserRegView(CreateView):
    form_class = SignUpForm
    template_name = "registration/registration.html"
    success_url = reverse_lazy("login")


class EventDetailView(DetailView):
    model = Event
    template_name = "event_detail.html"
    context_object_name = "event"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        event = self.object
        now = timezone.now()
        days = (timezone.localdate(event.starts_at) - timezone.localdate(now)).days
        if event.ends_at <= now:
            status = "Событие завершилось"
        elif event.starts_at <= now:
            status = "Сейчас идёт"
        elif days == 0:
            status = "Сегодня"
        else:
            status = f"Через {pluralize_days(days)}"
        context.update(status=status, can_register=event.ends_at > now)
        return context


class EventRegistrationCreateView(CreateView):
    form_class = EventRegistrationForm
    template_name = "reg_event.html"
    success_url = reverse_lazy("event_registration")

    def get_initial(self):
        initial = super().get_initial()
        event_id = self.request.GET.get("event", "")
        if event_id.isdecimal() and len(event_id) <= 18:
            initial["event"] = int(event_id)
        user = self.request.user
        if user.is_authenticated:
            initial.update(first_name=user.first_name, last_name=user.last_name, email=user.email)
        return initial

    def form_valid(self, form):
        if self.request.user.is_authenticated:
            form.instance.user = self.request.user
        response = super().form_valid(form)
        try:
            sent = send_ticket_email(self.object)
        except (OSError, ValueError) as exc:
            logger.warning(
                "Ticket notification failed for registration %s (%s)",
                self.object.pk,
                type(exc).__name__,
            )
            sent = False
        if sent:
            messages.success(self.request, "Регистрация сохранена. Билет отправлен на почту.")
        else:
            messages.warning(
                self.request,
                "Регистрация сохранена, но письмо не отправлено. Свяжитесь с организатором.",
            )
        return response


@never_cache
@login_required
@permission_required("main.view_eventregistration", raise_exception=True)
def export_event_registrations_csv(request, pk: int):
    if not request.user.is_staff:
        raise PermissionDenied
    event = get_object_or_404(Event, pk=pk)
    return build_event_registrations_csv_response(event, event.registrations.iterator())


def healthcheck(request):
    return JsonResponse({"status": "ok"})


def member_videos(user):
    return EventVideo.objects.filter(event__registrations__user=user).distinct()


@never_cache
@login_required
def private_media(request, path):
    if path.startswith("events/videos/"):
        videos = (
            EventVideo.objects.all()
            if request.user.is_staff and request.user.has_perm("main.view_eventvideo")
            else member_videos(request.user)
        )
        if not videos.filter(video=path).exists():
            raise Http404
    elif path.startswith("events/tickets/"):
        if not (
            request.user.is_staff
            and request.user.has_perm("main.view_event")
            and Event.objects.filter(ticket_image=path).exists()
        ):
            raise Http404
    else:
        raise Http404
    if settings.USE_ACCEL_REDIRECT:
        response = HttpResponse(content_type="")
        response["X-Accel-Redirect"] = "/_protected/" + quote(path)
        return response
    return serve(request, path, document_root=settings.MEDIA_ROOT)
