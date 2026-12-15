from datetime import datetime, time, timedelta
from uuid import UUID, uuid4

from django.contrib import messages
from django.contrib.auth import login, logout as end_session
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.core import signing
from django.db import OperationalError
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .booking import BookingUnavailable, change_booking, create_booking
from .forms import AmendForm, PassengerForm, SearchForm
from .models import Booking, Departure, Station


def home(request):
    today = timezone.localdate()
    tomorrow = today + timedelta(days=1)
    stations = {station.code: station.pk for station in Station.objects.all()}
    initial = {"origin": stations.get("IPS"), "destination": stations.get("LST"), "date": tomorrow}
    form = SearchForm(request.GET or None, initial=initial)
    form.fields["date"].widget.attrs.update({
        "min": today.isoformat(),
        "max": (today + timedelta(days=365)).isoformat(),
    })
    results = None

    if form.is_valid():
        origin = form.cleaned_data["origin"]
        destination = form.cleaned_data["destination"]
        day = form.cleaned_data["date"]
        start = timezone.make_aware(datetime.combine(day, time.min))
        end = start + timedelta(days=1)
        results = list(Departure.objects.filter(
            origin=origin, destination=destination,
            leaves_at__gte=start, leaves_at__lt=end, leaves_at__gt=timezone.now(),
        ).select_related("origin", "destination"))

    return render(request, "rail/home.html", {"form": form, "results": results})


def register(request):
    next_page = request.POST.get("next") or request.GET.get("next", "")
    if not url_has_allowed_host_and_scheme(next_page, {request.get_host()}, request.is_secure()):
        next_page = ""

    form = UserCreationForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        login(request, form.save())
        return redirect(next_page or reverse("bookings"))

    return render(request, "rail/account.html", {
        "form": form, "title": "Create an account", "next": next_page,
    })


@require_POST
def logout(request):
    end_session(request)
    return redirect("home")


@login_required
def book(request, pk):
    departure = get_object_or_404(Departure.objects.select_related("origin", "destination"), pk=pk)
    form = PassengerForm(request.POST if request.method == "POST" else None)
    token = signing.dumps([request.user.pk, pk, str(uuid4())], salt="rail-booking")

    if form.is_valid():
        try:
            account_id, departure_id, reference = signing.loads(
                request.POST.get("token", ""), salt="rail-booking", max_age=3600,
            )
            if (account_id, departure_id) != (request.user.pk, pk):
                raise signing.BadSignature
            booking = create_booking(request.user, pk, form.cleaned_data["passenger"], UUID(reference))
        except (signing.BadSignature, ValueError):
            form.add_error(None, "The booking form expired. Please submit the new form below.")
        except BookingUnavailable as error:
            form.add_error(None, str(error))
        except OperationalError:
            form.add_error(None, "The database is busy or unavailable. Please try again.")
        else:
            return redirect("detail", reference=booking.reference)

    return render(request, "rail/book.html", {"departure": departure, "form": form, "token": token})


@login_required
def bookings(request):
    query = request.GET.get("q", "").strip()[:100]
    reservations = Booking.objects.filter(account=request.user).select_related(
        "departure__origin", "departure__destination",
    )

    if query:
        matches = Q(passenger__icontains=query)
        try:
            matches |= Q(reference=UUID(query))
        except ValueError:
            pass
        reservations = reservations.filter(matches)

    return render(request, "rail/bookings.html", {"reservations": reservations, "query": query})


def owned_booking(request, reference):
    bookings = Booking.objects.select_related("departure__origin", "departure__destination")
    return get_object_or_404(bookings, account=request.user, reference=reference)


@login_required
def detail(request, reference):
    booking = owned_booking(request, reference)
    can_change = not booking.cancelled_at and booking.departure.leaves_at > timezone.now()
    return render(request, "rail/detail.html", {"booking": booking, "can_change": can_change})


@login_required
def amend(request, reference):
    booking = owned_booking(request, reference)
    if booking.cancelled_at or booking.departure.leaves_at <= timezone.now():
        messages.error(request, "Only upcoming active bookings can be changed.")
        return redirect("detail", reference=reference)

    form = AmendForm(request.POST if request.method == "POST" else None, booking=booking)
    if form.is_valid():
        try:
            change_booking(request.user, reference, form.cleaned_data["departure"].pk)
        except BookingUnavailable as error:
            form.add_error(None, str(error))
        except OperationalError:
            form.add_error(None, "The database is busy or unavailable. Please try again.")
        else:
            messages.success(request, "Your booking has been amended.")
            return redirect("detail", reference=reference)

    return render(request, "rail/amend.html", {"booking": booking, "form": form})


@login_required
@require_POST
def cancel(request, reference):
    owned_booking(request, reference)

    try:
        change_booking(request.user, reference)
    except BookingUnavailable as error:
        messages.error(request, str(error))
    except OperationalError:
        messages.error(request, "The database is busy or unavailable. Please try again.")
    else:
        messages.success(request, "Your booking has been cancelled and the seat released.")

    return redirect("detail", reference=reference)
