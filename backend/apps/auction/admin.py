from django.contrib import admin

from .models import Auction, AuctionOffer, DailyQuota


@admin.register(Auction)
class AuctionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "driver_intent",
        "driver",
        "discount_percent",
        "status",
        "activated_at",
        "expires_at",
        "created_at",
    )

    list_display_links = (
        "id",
        "driver_intent",
    )

    list_filter = (
        "status",
        "time_window",
        "region_rule",
        "activated_at",
        "expires_at",
        "created_at",
    )

    search_fields = (
        "id",
        "driver_intent__id",
        "driver_intent__driver__phone_number",
        "driver_intent__driver__first_name",
        "driver_intent__driver__last_name",
    )

    autocomplete_fields = (
        "driver_intent",
        "time_window",
        "region_rule",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "Auction",
            {
                "fields": (
                    "id",
                    "driver_intent",
                    "status",
                    "discount_percent",
                )
            },
        ),
        (
            "Policy",
            {
                "fields": (
                    "time_window",
                    "region_rule",
                )
            },
        ),
        (
            "Lifecycle",
            {
                "fields": (
                    "activated_at",
                    "expires_at",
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

    @admin.display(description="Driver")
    def driver(self, obj):
        return obj.driver_intent.driver


@admin.register(AuctionOffer)
class AuctionOfferAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "auction",
        "passenger",
        "compatibility_score",
        "status",
        "created_at",
        "updated_at",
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
        "auction__id",
        "auction__driver_intent__driver__phone_number",
        "passenger__phone_number",
        "passenger__first_name",
        "passenger__last_name",
    )

    autocomplete_fields = (
        "auction",
        "passenger",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "Offer",
            {
                "fields": (
                    "id",
                    "auction",
                    "passenger",
                    "status",
                )
            },
        ),
        (
            "Matching",
            {
                "fields": (
                    "compatibility_score",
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


@admin.register(DailyQuota)
class DailyQuotaAdmin(admin.ModelAdmin):
    list_display = (
        "driver",
        "date",
        "max_auctions",
        "used_auctions",
        "remaining_auctions",
        "created_at",
    )

    list_display_links = (
        "driver",
        "date",
    )

    list_filter = (
        "date",
        "created_at",
    )

    search_fields = (
        "driver__phone_number",
        "driver__first_name",
        "driver__last_name",
    )

    autocomplete_fields = (
        "driver",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "Quota",
            {
                "fields": (
                    "driver",
                    "date",
                    "max_auctions",
                    "used_auctions",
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
        "-date",
        "driver",
    )

    @admin.display(description="Remaining")
    def remaining_auctions(self, obj):
        return obj.remaining
