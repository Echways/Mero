from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone

from .models import Event, EventRegistration, NewUser


class ProfileForm(forms.ModelForm):
    email = forms.EmailField(label="Электронная почта")

    class Meta:
        model = NewUser
        fields = ("first_name", "last_name", "middle_name", "email", "mobile_phone")


class SignUpForm(UserCreationForm):
    email = forms.EmailField(label="Электронная почта")

    class Meta(UserCreationForm.Meta):
        model = NewUser
        fields = ("username", *ProfileForm.Meta.fields)


class EventRegistrationForm(forms.ModelForm):
    class Meta:
        model = EventRegistration
        fields = ("first_name", "last_name", "email", "event", "ticket_type")
        labels = {"event": "Событие", "ticket_type": "Тип билета"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["event"].queryset = Event.objects.filter(ends_at__gt=timezone.now())

    def clean_event(self):
        event = self.cleaned_data["event"]
        if event.ends_at <= timezone.now():
            raise forms.ValidationError("Регистрация завершена.")
        return event
