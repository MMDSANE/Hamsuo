# matching/admin.py

from django.contrib import admin

from .models import PassengerRequest


@admin.register(PassengerRequest)
class PassengerRequestAdmin(admin.ModelAdmin):
    """
    Django Admin configuration for PassengerRequest.

    اطلاعات اصلی درخواست Passenger، وضعیت Matching،
    Auction پیدا شده و Compatibility Score را نمایش می‌دهد.
    """

    # ستون‌های قابل مشاهده در لیست درخواست‌ها
    list_display = [
        "id",
        "passenger",
        "status",
        "matched_auction",
        "compatibility_score",
        "created_at",
    ]

    # فیلترهای سمت راست Admin
    list_filter = [
        "status",
        "created_at",
    ]

    # فیلدهای قابل جست‌وجو
    search_fields = [
        "passenger__phone_number",
        "id",
        "matched_auction__id",
    ]

    # فیلدهایی که Admin نباید مستقیماً ویرایش کند
    readonly_fields = [
        "id",
        "created_at",
        "updated_at",
    ]