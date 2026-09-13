from django.contrib import admin

from .models import Trip, TripPassenger


class TripPassengerInline(admin.TabularInline):
    model = TripPassenger
    extra = 0

    fields = (
        "passenger",
        "auction_offer",
        "pickup_point",
        "dropoff_point",
        "status",
        "created_at",
    )

    readonly_fields = (
        "created_at",
    )

    autocomplete_fields = (
        "passenger",
        "auction_offer",
    )


@admin.register(Trip)
class TripAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "driver",
        "auction",
        "status",
        "started_at",
        "ended_at",
        "created_at",
    )

    list_display_links = (
        "id",
        "driver",
    )

    list_filter = (
        "status",
        "started_at",
        "ended_at",
        "created_at",
    )

    search_fields = (
        "id",
        "driver__phone_number",
        "driver__first_name",
        "driver__last_name",
        "auction__id",
    )

    autocomplete_fields = (
        "auction",
        "driver",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "Trip",
            {
                "fields": (
                    "id",
                    "driver",
                    "auction",
                    "status",
                )
            },
        ),
        (
            "Route",
            {
                "fields": (
                    "route_polyline",
                )
            },
        ),
        (
            "Lifecycle",
            {
                "fields": (
                    "started_at",
                    "ended_at",
                )
            },
        ),
        (
            "System",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                )
            },
        ),
    )

    inlines = (
        TripPassengerInline,
    )

    ordering = (
        "-created_at",
    )


@admin.register(TripPassenger)
class TripPassengerAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "trip",
        "passenger",
        "auction_offer",
        "status",
        "created_at",
    )

    list_display_links = (
        "id",
        "passenger",
    )

    list_filter = (
        "status",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "id",
        "trip__id",
        "trip__driver__phone_number",
        "passenger__phone_number",
        "passenger__first_name",
        "passenger__last_name",
    )

    autocomplete_fields = (
        "trip",
        "passenger",
        "auction_offer",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "Passenger Assignment",
            {
                "fields": (
                    "id",
                    "trip",
                    "passenger",
                    "auction_offer",
                    "status",
                )
            },
        ),
        (
            "Route",
            {
                "fields": (
                    "pickup_point",
                    "dropoff_point",
                )
            },
        ),
        (
            "System",
            {
                "fields": (
                    "created_at",
                    "updated_at",
                )
            },
        ),
    )

    ordering = (
        "-created_at",
    )
