from django.contrib import admin

from .models import Payment, RefundPolicy, Settlement


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "trip",
        "amount",
        "method",
        "status",
        "paid_at",
        "created_at",
    )

    list_display_links = (
        "id",
        "trip",
    )

    list_filter = (
        "method",
        "status",
        "paid_at",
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
    )

    fieldsets = (
        (
            "Payment",
            {
                "fields": (
                    "id",
                    "trip",
                    "amount",
                    "method",
                    "status",
                )
            },
        ),
        (
            "Lifecycle",
            {
                "fields": (
                    "paid_at",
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


@admin.register(RefundPolicy)
class RefundPolicyAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "max_refund_percent",
        "valid_hours_after_trip",
        "is_active",
        "created_at",
        "updated_at",
    )

    list_filter = (
        "is_active",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "id",
        "name",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "Refund Policy",
            {
                "fields": (
                    "id",
                    "name",
                    "max_refund_percent",
                    "valid_hours_after_trip",
                    "is_active",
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


@admin.register(Settlement)
class SettlementAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "trip",
        "payment",
        "refund_policy",
        "amount",
        "refund_amount",
        "status",
        "created_at",
        "updated_at",
    )

    list_display_links = (
        "id",
        "trip",
    )

    list_filter = (
        "status",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "id",
        "trip__id",
        "payment__id",
        "trip__driver__phone_number",
        "trip__driver__first_name",
        "trip__driver__last_name",
        "refund_policy__name",
    )

    autocomplete_fields = (
        "trip",
        "payment",
        "refund_policy",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "Settlement",
            {
                "fields": (
                    "id",
                    "trip",
                    "payment",
                    "refund_policy",
                    "status",
                )
            },
        ),
        (
            "Amounts",
            {
                "fields": (
                    "amount",
                    "refund_amount",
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