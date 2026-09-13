from django.contrib import admin

from .models import DriverRating, TrustScore


@admin.register(TrustScore)
class TrustScoreAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "score",
        "created_at",
        "updated_at",
    )

    list_display_links = (
        "id",
        "user",
    )

    list_filter = (
        "created_at",
        "updated_at",
    )

    search_fields = (
        "id",
        "user__phone_number",
        "user__first_name",
        "user__last_name",
    )

    autocomplete_fields = (
        "user",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "Trust Score",
            {
                "fields": (
                    "id",
                    "user",
                    "score",
                )
            },
        ),
        (
            "History",
            {
                "fields": (
                    "history",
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
        "-updated_at",
    )


@admin.register(DriverRating)
class DriverRatingAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "trip",
        "driver",
        "passenger",
        "rating",
        "created_at",
    )

    list_display_links = (
        "id",
        "driver",
    )

    list_filter = (
        "rating",
        "created_at",
    )

    search_fields = (
        "id",
        "trip__id",
        "driver__phone_number",
        "driver__first_name",
        "driver__last_name",
        "passenger__phone_number",
        "passenger__first_name",
        "passenger__last_name",
        "comment",
    )

    autocomplete_fields = (
        "trip",
        "driver",
        "passenger",
    )

    readonly_fields = (
        "id",
        "created_at",
    )

    fieldsets = (
        (
            "Rating",
            {
                "fields": (
                    "id",
                    "trip",
                    "driver",
                    "passenger",
                    "rating",
                )
            },
        ),
        (
            "Comment",
            {
                "fields": (
                    "comment",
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