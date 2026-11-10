from decimal import Decimal

from rest_framework import serializers

from apps.settlement.services import calculate_fare

from .models import Auction, AuctionOffer

from .services import get_joining_state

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

class JoiningStateMixin:
    """پنج فیلد وضعیت پیوستن؛ برای هر Auction فقط یک بار محاسبه می‌شود."""

    def _joining(self, obj):
        cache = self.__dict__.setdefault("_joining_cache", {})

        if obj.pk not in cache:
            cache[obj.pk] = get_joining_state(obj)

        return cache[obj.pk]

    def get_passenger_count(self, obj):
        return self._joining(obj)["passenger_count"]

    def get_passenger_capacity(self, obj):
        return self._joining(obj)["passenger_capacity"]

    def get_joining_until(self, obj):
        return self._joining(obj)["joining_until"]

    def get_server_time(self, obj):
        return self._joining(obj)["server_time"]

    def get_can_join(self, obj):
        return self._joining(obj)["can_join"]

    def get_multi_eligible(self, obj):
        return self._joining(obj)["multi_eligible"]


class AuctionSerializer(JoiningStateMixin, serializers.ModelSerializer):

    final_price = serializers.SerializerMethodField()
    passenger_count = serializers.SerializerMethodField()
    passenger_capacity = serializers.SerializerMethodField()
    joining_until = serializers.SerializerMethodField()
    server_time = serializers.SerializerMethodField()
    can_join = serializers.SerializerMethodField()
    multi_eligible = serializers.SerializerMethodField()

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
            "passenger_count",
            "passenger_capacity",
            "joining_until",
            "server_time",
            "can_join",
            "multi_eligible",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields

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
            "passenger_capacity",
            "additional_passengers_until",
            "additional_passenger_window_seconds",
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
