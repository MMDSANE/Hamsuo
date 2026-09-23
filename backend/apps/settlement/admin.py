from django.contrib import admin

from .models import Payment, RefundPolicy, Settlement


@admin.register(RefundPolicy)
class RefundPolicyAdmin(admin.ModelAdmin):
    list_display = ("name", "max_refund_percent", "valid_hours_after_trip", "is_active")
    list_filter = ("is_active",)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("trip", "amount", "method", "status", "paid_at", "created_at")
    list_filter = ("status", "method")


@admin.register(Settlement)
class SettlementAdmin(admin.ModelAdmin):
    list_display = ("trip", "amount", "refund_amount", "status", "updated_at")
    list_filter = ("status",)
