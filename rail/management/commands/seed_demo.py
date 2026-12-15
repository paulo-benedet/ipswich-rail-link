from datetime import datetime, time, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from rail.models import Departure, Station


class Command(BaseCommand):
    help = "Add example services for the next 30 days, keeping existing services and bookings."

    @transaction.atomic
    def handle(self, *args, **options):
        names = {"IPS": "Ipswich", "COL": "Colchester", "NRW": "Norwich", "LST": "London Liverpool Street"}
        stations = {
            code: Station.objects.get_or_create(code=code, defaults={"name": name})[0]
            for code, name in names.items()
        }
        routes = [
            ("IPS", "COL", (8, 12, 17), 24, "8.50"),
            ("COL", "IPS", (9, 16), 24, "8.50"),
            ("IPS", "NRW", (9, 13, 18), 41, "14.50"),
            ("NRW", "IPS", (9, 16), 41, "14.50"),
            ("IPS", "LST", (8, 12, 17), 71, "22.40"),
            ("LST", "IPS", (9, 17), 71, "22.40"),
        ]

        for offset in range(31):
            day = timezone.localdate() + timedelta(days=offset)

            for origin, destination, hours, minutes, fare in routes:
                for hour in hours:
                    start = timezone.make_aware(datetime.combine(day, time(hour, 15)))
                    Departure.objects.get_or_create(
                        origin=stations[origin], destination=stations[destination], leaves_at=start,
                        defaults={
                            "arrives_at": start + timedelta(minutes=minutes),
                            "fare": Decimal(fare), "capacity": 12,
                        },
                    )

        self.stdout.write(self.style.SUCCESS("Sample routes are ready. Start with tomorrow’s Ipswich to London search."))
