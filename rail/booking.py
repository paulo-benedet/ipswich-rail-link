from django.db import transaction
from django.db.models import F
from django.utils import timezone

from .models import Booking, Departure


class BookingUnavailable(Exception):
    pass


def reserve_seat(departure):
    changed = Departure.objects.filter(
        pk=departure.pk,
        leaves_at__gt=timezone.now(),
        seats_booked__lt=F("capacity"),
    ).update(seats_booked=F("seats_booked") + 1)

    if not changed:
        raise BookingUnavailable("That train is full or has already departed.")


@transaction.atomic
def create_booking(account, departure_id, passenger, reference):
    # Serialise duplicates for the same departure on MySQL.
    departure = Departure.objects.select_for_update().get(pk=departure_id)
    previous = Booking.objects.filter(account=account, reference=reference, departure=departure).first()

    if previous:
        return previous

    reserve_seat(departure)

    return Booking.objects.create(
        account=account, departure=departure, passenger=passenger,
        fare=departure.fare, reference=reference,
    )


@transaction.atomic
def change_booking(account, reference, new_departure_id=None):
    booking = Booking.objects.select_for_update().get(account=account, reference=reference)
    ids = [booking.departure_id]

    if new_departure_id is not None:
        ids.append(new_departure_id)

    # Lock both trains in the same order for transfers in either direction.
    departures = Departure.objects.select_for_update().filter(pk__in=ids).order_by("pk")
    locked_departures = {departure.pk: departure for departure in departures}
    old = locked_departures[booking.departure_id]

    if booking.cancelled_at or old.leaves_at <= timezone.now():
        raise BookingUnavailable("Only upcoming active bookings can be changed.")

    if new_departure_id is None:
        booking.cancelled_at = timezone.now()
        booking.save(update_fields=["cancelled_at"])
    else:
        new = locked_departures.get(new_departure_id)
        if not new or new.pk == old.pk or (new.origin_id, new.destination_id) != (old.origin_id, old.destination_id):
            raise BookingUnavailable("Choose another departure on the same route.")
        reserve_seat(new)
        booking.departure = new
        booking.fare = new.fare
        booking.save(update_fields=["departure", "fare"])

    Departure.objects.filter(pk=old.pk).update(seats_booked=F("seats_booked") - 1)
