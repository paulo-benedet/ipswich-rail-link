from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q


class Station(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=3, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Departure(models.Model):
    origin = models.ForeignKey(Station, on_delete=models.PROTECT, related_name="departures")
    destination = models.ForeignKey(Station, on_delete=models.PROTECT, related_name="arrivals")
    leaves_at = models.DateTimeField()
    arrives_at = models.DateTimeField()
    fare = models.DecimalField(max_digits=6, decimal_places=2)
    capacity = models.PositiveIntegerField()
    seats_booked = models.PositiveIntegerField(default=0, editable=False)

    class Meta:
        ordering = ["leaves_at"]
        constraints = [
            models.UniqueConstraint(fields=["origin", "destination", "leaves_at"], name="unique_departure"),
            models.CheckConstraint(check=~Q(origin=F("destination")), name="different_stations"),
            models.CheckConstraint(check=Q(arrives_at__gt=F("leaves_at")), name="arrival_after_departure"),
            models.CheckConstraint(check=Q(capacity__gte=1, seats_booked__lte=F("capacity")), name="valid_seat_count"),
            models.CheckConstraint(check=Q(fare__gte=0), name="nonnegative_fare"),
        ]

    def clean(self):
        errors = {}
        if self.origin_id and self.origin_id == self.destination_id:
            errors["destination"] = "Choose a different destination."
        if self.leaves_at and self.arrives_at and self.arrives_at <= self.leaves_at:
            errors["arrives_at"] = "Arrival must be after departure."
        if self.capacity is not None and self.capacity < max(1, self.seats_booked):
            errors["capacity"] = "Capacity must be positive and cover the seats already booked."
        if self.fare is not None and self.fare < 0:
            errors["fare"] = "Fare must be zero or greater."
        if errors:
            raise ValidationError(errors)

    @property
    def seats_left(self):
        return self.capacity - self.seats_booked

    def __str__(self):
        return f"{self.origin} to {self.destination}"


class Booking(models.Model):
    reference = models.UUIDField(default=uuid4, unique=True, editable=False)
    account = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    departure = models.ForeignKey(Departure, on_delete=models.PROTECT)
    passenger = models.CharField(max_length=100)
    fare = models.DecimalField(max_digits=6, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return str(self.reference)
