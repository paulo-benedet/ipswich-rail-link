from datetime import timedelta

from django import forms
from django.db.models import F
from django.utils import timezone

from .models import Departure, Station


class SearchForm(forms.Form):
    origin = forms.ModelChoiceField(Station.objects.all(), empty_label="Choose a station")
    destination = forms.ModelChoiceField(Station.objects.all(), empty_label="Choose a station")
    date = forms.DateField(input_formats=["%Y-%m-%d"], widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}))

    def clean_date(self):
        date = self.cleaned_data["date"]
        today = timezone.localdate()
        if date < today:
            raise forms.ValidationError("Choose today or a future date.")
        if date > today + timedelta(days=365):
            raise forms.ValidationError("Choose a date within the next year.")
        return date

    def clean(self):
        data = super().clean()
        if data.get("origin") and data["origin"] == data.get("destination"):
            self.add_error("destination", "Choose a different destination.")
        return data


class PassengerForm(forms.Form):
    passenger = forms.CharField(max_length=100, label="Passenger name")


class DepartureChoice(forms.ModelChoiceField):
    def label_from_instance(self, departure):
        time = timezone.localtime(departure.leaves_at).strftime("%a %d %b at %H:%M")
        return f"{time} · £{departure.fare:.2f} · {departure.seats_left} available"


class AmendForm(forms.Form):
    departure = DepartureChoice(Departure.objects.none(), label="New departure")

    def __init__(self, *args, booking, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["departure"].queryset = Departure.objects.filter(
            origin_id=booking.departure.origin_id,
            destination_id=booking.departure.destination_id,
            leaves_at__gt=timezone.now(),
            seats_booked__lt=F("capacity"),
        ).exclude(pk=booking.departure_id)

