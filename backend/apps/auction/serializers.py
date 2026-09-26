from decimal import Decimal

from rest_framework import serializers

from apps.settlement.services import calculate_fare

from .models import Auction, AuctionOffer


# =============================================================================
# Auction Serializer
# =============================================================================
# این Serializer برای نمایش Auction به Passenger استفاده می‌شود.
#
# Driver تخفیف را هنگام ایجاد Intent تعیین کرده است.
# Passenger فقط می‌تواند Auction را مشاهده و سپس Accept یا Reject کند.
#
# هیچ‌کدام از فیلدهای Auction مستقیماً توسط Passenger قابل تغییر نیستند.
# =============================================================================
class AuctionSerializer(serializers.ModelSerializer):

    # قیمت نهایی (بعد از تخفیف) — چیزی که مسافر باید ببیند، نه درصد خام.
    final_price = serializers.SerializerMethodField()

    class Meta:
        model = Auction

        fields = [
            "id",
            "driver_intent",
            "discount_percent",
            "final_price",
            "status",
            "activated_at",
            "expires_at",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "driver_intent",
            "discount_percent",
            "final_price",
            "status",
            "activated_at",
            "expires_at",
            "created_at",
            "updated_at",
        ]

    def get_final_price(self, obj) -> Decimal:
        return calculate_fare(
            obj.driver_intent,
            obj.discount_percent,
        )


# =============================================================================
# Admin Auction Serializer
# =============================================================================
# این Serializer مخصوص APIهای Admin است.
#
# Admin اطلاعات کامل‌تری از Auction دریافت می‌کند؛ از جمله Policyهای
# مرتبط با TimeWindow و RegionRule.
#
# تغییر Auction همچنان فقط از طریق Service Layer انجام می‌شود.
# =============================================================================
class AdminAuctionSerializer(serializers.ModelSerializer):

    final_price = serializers.SerializerMethodField()

    class Meta:
        model = Auction

        fields = [
            "id",
            "driver_intent",
            "discount_percent",
            "final_price",
            "time_window",
            "region_rule",
            "status",
            "activated_at",
            "expires_at",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "driver_intent",
            "discount_percent",
            "final_price",
            "status",
            "activated_at",
            "expires_at",
            "created_at",
            "updated_at",
        ]

    def get_final_price(self, obj) -> Decimal:
        return calculate_fare(
            obj.driver_intent,
            obj.discount_percent,
        )


# =============================================================================
# Auction Offer Serializer
# =============================================================================
# این Serializer تصمیم Passenger درباره یک Auction را نمایش می‌دهد.
#
# Passenger قیمت یا تخفیف جدیدی ارسال نمی‌کند.
# passenger از request.user گرفته می‌شود.
# passenger_request توسط Matching تعیین می‌شود.
# compatibility_score توسط Matching تعیین می‌شود.
# status نیز توسط Service تعیین می‌شود.
# =============================================================================
class AuctionOfferSerializer(serializers.ModelSerializer):

    class Meta:
        model = AuctionOffer

        fields = [
            "id",
            "auction",
            "passenger",
            "passenger_request",
            "compatibility_score",
            "status",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "passenger",
            "passenger_request",
            "compatibility_score",
            "status",
            "created_at",
            "updated_at",
        ]
