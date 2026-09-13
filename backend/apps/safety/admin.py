from django.contrib import admin

from .models import LiveTrackingSession, SafetyAlert, SOSEvent


@admin.register(LiveTrackingSession)
class LiveTrackingSessionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "trip",
        "last_ping_at",
        "is_active",
        "created_at",
        "updated_at",
    )

    list_display_links = (
        "id",
        "trip",
    )

    list_filter = (
        "is_active",
        "last_ping_at",
        "created_at",
    )

    search_fields = (
        "id",
        "trip__id",
        "trip__driver__phone_number",
        "trip__driver__first_name",
        "trip__driver__last_name",
    )

    autocomplete_fields = (
        "trip",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "Tracking Session",
            {
                "fields": (
                    "id",
                    "trip",
                    "is_active",
                )
            },
        ),
        (
            "Location",
            {
                "fields": (
                    "last_location",
                    "last_ping_at",
                    "deviation_flags",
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


@admin.register(SafetyAlert)
class SafetyAlertAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "trip",
        "alert_type",
        "severity",
        "is_resolved",
        "resolved_at",
        "created_at",
    )

    list_display_links = (
        "id",
        "trip",
    )

    list_filter = (
        "alert_type",
        "severity",
        "is_resolved",
        "created_at",
    )

    search_fields = (
        "id",
        "trip__id",
        "trip__driver__phone_number",
        "trip__driver__first_name",
        "trip__driver__last_name",
        "description",
    )

    autocomplete_fields = (
        "trip",
        "live_tracking_session",
    )

    readonly_fields = (
        "id",
        "created_at",
    )

    fieldsets = (
        (
            "Alert",
            {
                "fields": (
                    "id",
                    "trip",
                    "live_tracking_session",
                    "alert_type",
                    "severity",
                )
            },
        ),
        (
            "Details",
            {
                "fields": (
                    "location",
                    "description",
                    "is_resolved",
                    "resolved_at",
                )
            },
        ),
        (
            "System",
            {
                "fields": (
                    "created_at",
                )
            },
        ),
    )

    ordering = (
        "-created_at",
    )


@admin.register(SOSEvent)
class SOSEventAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "trip",
        "triggered_by_user",
        "triggered_by_role",
        "status",
        "resolved_at",
        "created_at",
    )

    list_display_links = (
        "id",
        "trip",
    )

    list_filter = (
        "triggered_by_role",
        "status",
        "created_at",
    )

    search_fields = (
        "id",
        "trip__id",
        "triggered_by_user__phone_number",
        "triggered_by_user__first_name",
        "triggered_by_user__last_name",
        "note",
    )

    autocomplete_fields = (
        "trip",
        "triggered_by_user",
    )

    readonly_fields = (
        "id",
        "created_at",
    )

    fieldsets = (
        (
            "SOS Event",
            {
                "fields": (
                    "id",
                    "trip",
                    "triggered_by_user",
                    "triggered_by_role",
                    "status",
                )
            },
        ),
        (
            "Details",
            {
                "fields": (
                    "location",
                    "note",
                    "resolved_at",
                )
            },
        ),
        (
            "System",
            {
                "fields": (
                    "created_at",
                )
            },
        ),
    )

    ordering = (
        "-created_at",
    )