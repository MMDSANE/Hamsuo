from django.contrib import admin

from .models import DiscountCap, RegionRule, TimeWindow


@admin.register(TimeWindow)
class TimeWindowAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "start_time",
        "end_time",
        "is_active",
        "created_at",
        "updated_at",
    )

    list_filter = (
        "is_active",
        "start_time",
        "end_time",
        "created_at",
    )

    search_fields = (
        "name",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "Time Window",
            {
                "fields": (
                    "name",
                    "start_time",
                    "end_time",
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
        "start_time",
        "name",
    )


@admin.register(RegionRule)
class RegionRuleAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "max_discount_percent",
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
        "name",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "Region Rule",
            {
                "fields": (
                    "name",
                    "max_discount_percent",
                    "boundary",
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
        "name",
    )


@admin.register(DiscountCap)
class DiscountCapAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "max_percent",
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
        "name",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    fieldsets = (
        (
            "Discount Cap",
            {
                "fields": (
                    "name",
                    "max_percent",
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
        "name",
    )