from django.contrib import admin

from .models import Auction, AuctionOffer, DailyQuota


# =============================================================================
# Auction Admin
# =============================================================================

@admin.register(Auction)
class AuctionAdmin(admin.ModelAdmin):
    """
    Django Admin configuration for Auction.

    اطلاعات اصلی Auction، تخفیف تعیین‌شده توسط Driver،
    وضعیت و زمان فعال/منقضی شدن را نمایش می‌دهد.
    """

    # ستون‌های قابل مشاهده در لیست Admin
    list_display = [
        "id",
        "driver_intent",
        "discount_percent",
        "status",
        "activated_at",
        "expires_at",
        "created_at",
    ]

    # فیلترهای سمت راست Admin
    list_filter = [
        "status",
        "created_at",
        "activated_at",
    ]

    # فیلدهای قابل جست‌وجو
    search_fields = [
        "id",
        "driver_intent__id",
        "driver_intent__driver__phone_number",
    ]

    # مرتب‌سازی پیش‌فرض
    ordering = [
        "-created_at",
    ]


# =============================================================================
# Auction Offer Admin
# =============================================================================

@admin.register(AuctionOffer)
class AuctionOfferAdmin(admin.ModelAdmin):
    """
    Django Admin configuration for Passenger Decision.

    AuctionOffer در معماری فعلی نشان‌دهنده تصمیم Passenger
    درباره یک Auction است:

        ACCEPTED
        REJECTED

    Passenger قیمت جدیدی پیشنهاد نمی‌دهد.
    """

    # ستون‌های قابل مشاهده
    list_display = [
        "id",
        "auction",
        "passenger",
        "compatibility_score",
        "status",
        "created_at",
    ]

    # فیلترها
    list_filter = [
        "status",
        "created_at",
    ]

    # جست‌وجو
    search_fields = [
        "id",
        "auction__id",
        "passenger__phone_number",
    ]

    # مرتب‌سازی از جدیدترین
    ordering = [
        "-created_at",
    ]


# =============================================================================
# Daily Quota Admin
# =============================================================================

@admin.register(DailyQuota)
class DailyQuotaAdmin(admin.ModelAdmin):
    """
    Django Admin configuration for Driver DailyQuota.

    سهمیه روزانه Driver برای ایجاد Auction را نمایش می‌دهد.
    """

    # ستون‌های قابل مشاهده
    list_display = [
        "driver",
        "date",
        "max_auctions",
        "used_auctions",
        "remaining",
    ]

    # فیلتر بر اساس تاریخ
    list_filter = [
        "date",
    ]

    # جست‌وجوی Driver
    search_fields = [
        "driver__phone_number",
    ]

    # مرتب‌سازی از جدیدترین تاریخ
    ordering = [
        "-date",
    ]