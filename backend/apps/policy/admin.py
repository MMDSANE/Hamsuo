from django.contrib import admin

from .models import DiscountCap, PolicySetting, RegionRule, TimeWindow


@admin.register(PolicySetting)
class PolicySettingAdmin(admin.ModelAdmin):
    list_display = ("key", "value", "is_active", "updated_at")
    list_filter = ("is_active",)
    search_fields = ("key",)


@admin.register(DiscountCap)
class DiscountCapAdmin(admin.ModelAdmin):
    list_display = ("name", "max_percent", "is_active", "updated_at")
    list_filter = ("is_active",)


class TimeWindowInline(admin.TabularInline):
    model = TimeWindow
    extra = 0
    fields = ("name", "rule_type", "start_time", "end_time", "days_of_week", "is_active")


@admin.register(RegionRule)
class RegionRuleAdmin(admin.ModelAdmin):
    list_display = ("name", "status", "max_discount_percent", "is_active", "updated_at")
    list_filter = ("status", "is_active")
    search_fields = ("name",)
    inlines = [TimeWindowInline]


@admin.register(TimeWindow)
class TimeWindowAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "rule_type",
        "start_time",
        "end_time",
        "region_rule",
        "is_active",
    )
    list_filter = ("rule_type", "is_active", "region_rule")
    search_fields = ("name",)
