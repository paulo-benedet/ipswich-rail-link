from django.contrib import admin
from django.db import transaction

from .models import Booking, Departure, Station

admin.site.site_header = "Ipswich RailLink administration"


@admin.register(Station)
class StationAdmin(admin.ModelAdmin):
    list_display = ("code", "name")
    search_fields = ("code", "name")


@admin.register(Departure)
class DepartureAdmin(admin.ModelAdmin):
    list_display = ("origin", "destination", "leaves_at", "arrives_at", "fare", "capacity", "seats_left")
    list_filter = ("origin", "destination", "leaves_at")
    list_select_related = ("origin", "destination")
    readonly_fields = ("seats_booked",)

    @transaction.atomic
    def changeform_view(self, request, object_id=None, form_url="", extra_context=None):
        return super().changeform_view(request, object_id, form_url, extra_context)

    def get_object(self, request, object_id, from_field=None):
        departure = super().get_object(request, object_id, from_field)
        if departure and request.method == "POST":
            return Departure.objects.select_for_update().filter(pk=departure.pk).first()
        return departure

    def get_readonly_fields(self, request, obj=None):
        if obj and obj.booking_set.exists():
            return (*self.readonly_fields, "origin", "destination", "leaves_at", "arrives_at")
        return self.readonly_fields


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("reference", "passenger", "departure", "fare", "created_at", "cancelled_at")
    list_select_related = ("departure__origin", "departure__destination")
    search_fields = ("=reference", "passenger", "account__username")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
