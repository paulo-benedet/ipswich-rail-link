from datetime import datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Booking, Departure, Station


class RailLinkTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        user_model = get_user_model()
        cls.passenger = user_model.objects.create_user("passenger", password="TestPass!482")
        cls.other = user_model.objects.create_user("other", password="TestPass!394")
        cls.staff = user_model.objects.create_superuser("staff", "staff@example.com", "StaffPass!385")
        cls.ipswich = Station.objects.create(name="Ipswich", code="IPS")
        cls.london = Station.objects.create(name="London Liverpool Street", code="LST")
        cls.norwich = Station.objects.create(name="Norwich", code="NRW")
        cls.day = timezone.localdate() + timedelta(days=1)
        cls.first = cls.make_train(8)
        cls.second = cls.make_train(12)
        cls.other_route = cls.make_train(14, cls.norwich)

    @classmethod
    def make_train(cls, hour, destination=None):
        leaves = timezone.make_aware(datetime.combine(cls.day, time(hour)))
        return Departure.objects.create(
            origin=cls.ipswich, destination=destination or cls.london,
            leaves_at=leaves, arrives_at=leaves + timedelta(hours=1),
            capacity=1, fare=Decimal("22.40"),
        )

    def search(self):
        return self.client.get(reverse("home"), {
            "origin": self.ipswich.pk, "destination": self.london.pk, "date": self.day.isoformat(),
        })

    def submit_booking(self, departure, name="Sam Example"):
        page = self.client.get(reverse("book", args=[departure.pk]))
        return self.client.post(reverse("book", args=[departure.pk]), {
            "passenger": name, "token": page.context["token"],
        })

    def test_registration_login_and_logout(self):
        response = self.client.post(reverse("register"), {
            "username": "new-passenger", "password1": "St0ne-Waves-276!", "password2": "St0ne-Waves-276!",
        })
        self.assertRedirects(response, reverse("bookings"))
        self.assertRedirects(self.client.post(reverse("logout")), reverse("home"))
        response = self.client.post(reverse("login"), {"username": "new-passenger", "password": "St0ne-Waves-276!"})
        self.assertRedirects(response, reverse("bookings"))
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)

    def test_register_preserves_safe_booking_redirect(self):
        next_page = reverse("book", args=[self.first.pk])
        response = self.client.post(reverse("register"), {
            "username": "new-rider", "password1": "St0ne-Waves-276!", "password2": "St0ne-Waves-276!",
            "next": next_page,
        })
        self.assertRedirects(response, next_page)

    def test_search_displays_schedules_and_capacity(self):
        response = self.search()
        self.assertContains(response, "Seats available: 1", count=2)
        self.assertContains(response, "08:00")
        self.assertNotContains(response, "14:00")

    def test_invalid_search_is_explained(self):
        response = self.client.get(reverse("home"), {
            "origin": self.ipswich.pk, "destination": self.ipswich.pk, "date": "2001-01-01",
        })
        self.assertContains(response, "Choose a different destination.")
        self.assertContains(response, "Choose today or a future date.")

    def test_guest_must_log_in_to_book(self):
        path = reverse("book", args=[self.first.pk])
        self.assertRedirects(self.client.get(path), reverse("login") + "?next=" + path)

    def test_booking_is_idempotent_and_references_are_searchable(self):
        self.client.force_login(self.passenger)
        path = reverse("book", args=[self.first.pk])
        token = self.client.get(path).context["token"]
        data = {"passenger": "Sam Example", "token": token}
        first = self.client.post(path, data)
        repeat = self.client.post(path, data)
        booking = Booking.objects.get(account=self.passenger)
        self.assertEqual(first.url, repeat.url)
        self.first.refresh_from_db()
        self.assertEqual(self.first.seats_booked, 1)
        self.assertContains(self.client.get(reverse("bookings"), {"q": str(booking.reference)}), "Sam Example")
        self.assertNotContains(self.client.get(reverse("bookings"), {"q": "Absent"}), "Sam Example")

    def test_full_train_cannot_be_booked(self):
        self.client.force_login(self.passenger)
        self.assertEqual(self.submit_booking(self.first).status_code, 302)
        self.assertContains(self.search(), "Sold out")
        self.client.force_login(self.other)
        self.assertContains(self.submit_booking(self.first), "That train is full")
        self.assertEqual(Booking.objects.count(), 1)

    def test_amend_transfers_seat_and_cancel_releases_it(self):
        self.client.force_login(self.passenger)
        self.submit_booking(self.first)
        booking = Booking.objects.get()
        amend_url = reverse("amend", args=[booking.reference])
        cancel_url = reverse("cancel", args=[booking.reference])
        self.assertEqual(self.client.post(amend_url, {"departure": self.second.pk}).status_code, 302)
        booking.refresh_from_db()
        self.first.refresh_from_db()
        self.second.refresh_from_db()
        self.assertEqual((booking.departure_id, self.first.seats_booked, self.second.seats_booked), (self.second.pk, 0, 1))
        self.assertEqual(self.client.get(cancel_url).status_code, 405)
        self.assertEqual(self.client.post(cancel_url).status_code, 302)
        self.client.post(cancel_url)
        booking.refresh_from_db()
        self.second.refresh_from_db()
        self.assertIsNotNone(booking.cancelled_at)
        self.assertEqual(self.second.seats_booked, 0)

    def test_cross_route_amendment_is_rejected(self):
        self.client.force_login(self.passenger)
        self.submit_booking(self.first)
        booking = Booking.objects.get()
        response = self.client.post(reverse("amend", args=[booking.reference]), {
            "departure": self.other_route.pk,
        })
        self.assertContains(response, "Select a valid choice")
        booking.refresh_from_db()
        self.assertEqual(booking.departure_id, self.first.pk)

    def test_another_account_cannot_view_or_cancel_a_booking(self):
        self.client.force_login(self.passenger)
        self.submit_booking(self.first)
        booking = Booking.objects.get()
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("detail", args=[booking.reference])).status_code, 404)
        self.assertEqual(self.client.post(reverse("cancel", args=[booking.reference])).status_code, 404)

    def test_cancel_requires_csrf_token(self):
        self.client.force_login(self.passenger)
        self.submit_booking(self.first)
        booking = Booking.objects.get()
        browser = Client(enforce_csrf_checks=True)
        browser.force_login(self.passenger)
        self.assertEqual(browser.post(reverse("cancel", args=[booking.reference])).status_code, 403)

    def test_admin_access_and_booking_controls(self):
        self.client.force_login(self.passenger)
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 302)
        self.submit_booking(self.first)
        booking = Booking.objects.get()
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(reverse("admin:rail_booking_changelist")), str(booking.reference))
        self.assertEqual(self.client.post(reverse("admin:rail_booking_change", args=[booking.pk])).status_code, 403)

        create_service = reverse("admin:rail_departure_add")
        self.assertContains(self.client.get(create_service), "Capacity")
        added = self.client.post(create_service, {
            "origin": self.ipswich.pk, "destination": self.london.pk,
            "leaves_at_0": self.day.isoformat(), "leaves_at_1": "15:30:00",
            "arrives_at_0": self.day.isoformat(), "arrives_at_1": "16:30:00",
            "fare": "24.40", "capacity": "3",
        })
        self.assertEqual(added.status_code, 302, added.context and added.context.get("errors"))
        self.assertContains(self.search(), "15:30")

        edit_service = reverse("admin:rail_departure_change", args=[self.first.pk])
        revised = self.client.post(edit_service, {"capacity": "2", "fare": "25.00"})
        self.assertEqual(revised.status_code, 302)
        self.first.refresh_from_db()
        booking.refresh_from_db()
        self.assertEqual((self.first.capacity, self.first.seats_booked), (2, 1))
        self.assertEqual(booking.fare, Decimal("22.40"))

    def test_seed_is_repeatable(self):
        call_command("seed_demo", verbosity=0)
        count = Departure.objects.count()
        call_command("seed_demo", verbosity=0)
        self.assertEqual(Departure.objects.count(), count)
        self.assertGreater(count, 300)
