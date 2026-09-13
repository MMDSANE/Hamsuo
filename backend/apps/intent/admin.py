from django.contrib import admin

from .models import DriverIntent, LockedDestination


@admin.register(DriverIntent)
class DriverIntentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "driver",
        "status",
        "locked_at",
        "created_at",
        "updated_at",
    )

    list_display_links = (
        "id",
        "driver",
    )

    list_filter = (
        "status",
        "locked_at",
        "created_at",
    )

    search_fields = (
        "id",
        "driver__phone_number",
        "driver__first_name",
        "driver__last_name",
    )

    autocomplete_fields = (
        "driver",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "Intent",
            {
                "fields": (
                    "id",
                    "driver",
                    "status",
                )
            },
        ),
        (
            "Route",
            {
                "fields": (
                    "origin_point",
                    "destination_point",
                )
            },
        ),
        (
            "Lock",
            {
                "fields": (
                    "locked_at",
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


@admin.register(LockedDestination)
class LockedDestinationAdmin(admin.ModelAdmin):
    list_display = (
        "driver_intent",
        "driver",
        "locked_at",
    )

    list_filter = (
        "locked_at",
    )

    search_fields = (
        "driver_intent__id",
        "driver_intent__driver__phone_number",
        "driver_intent__driver__first_name",
        "driver_intent__driver__last_name",
    )

    autocomplete_fields = (
        "driver_intent",
    )

    readonly_fields = (
        "locked_at",
    )

    fieldsets = (
        (
            "Locked Destination",
            {
                "fields": (
                    "driver_intent",
                    "locked_point",
                    "locked_at",
                )
            },
        ),
    )

    ordering = (
        "-locked_at",
    )

    @admin.display(description="Driver")
    def driver(self, obj):
        return obj.driver_intent.driver
