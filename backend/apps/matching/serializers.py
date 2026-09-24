from decimal import Decimal

from django.contrib.gis.geos import Point
from rest_framework import serializers

from apps.settlement.services import calculate_fare

from .models import PassengerRequest


class PointInputSerializer(serializers.Serializer):
    """ورودی مختصات جغرافیایی به شکل ساده برای Frontend."""

    latitude = serializers.FloatField(
        min_value=-90,
        max_value=90,
    )

    longitude = serializers.FloatField(
        min_value=-180,
        max_value=180,
    )


class PassengerRequestCreateSerializer(serializers.Serializer):
    """ورودی ثبت درخواست جدید Passenger."""

    origin = PointInputSerializer()
    destination = PointInputSerializer()

    def validate(self, attrs):
        origin = attrs["origin"]
        destination = attrs["destination"]

        # جلوگیری از یکسان بودن مبدأ و مقصد.
        if (
            origin["latitude"] == destination["latitude"]
            and origin["longitude"] == destination["longitude"]
        ):
            raise serializers.ValidationError(
                "مبدأ و مقصد نمی‌توانند یکسان باشند."
            )

        return attrs

    def to_points(self):
        """تبدیل مختصات اعتبارسنجی‌شده به Point با SRID 4326."""

        data = self.validated_data

        origin = Point(
            data["origin"]["longitude"],
            data["origin"]["latitude"],
            srid=4326,
        )

        destination = Point(
            data["destination"]["longitude"],
            data["destination"]["latitude"],
            srid=4326,
        )

        return origin, destination


class PassengerRequestSerializer(serializers.ModelSerializer):
    """
    خروجی PassengerRequest برای کلاینت.

    Passenger می‌تواند Auction متصل‌شده و اطلاعات Driver را
    از طریق نتیجه Matching مشاهده کند.
    """

    passenger_id = serializers.UUIDField(
        source="passenger.id",
        read_only=True,
    )

    # Driver از مسیر:
    # PassengerRequest → Auction → DriverIntent → Driver
    matched_driver_id = serializers.UUIDField(
        source="matched_auction.driver_intent.driver.id",
        read_only=True,
        allow_null=True,
    )

    # قیمت نهایی (بعد از تخفیف) همان Auctionِ Match‌شده —
    # چیزی که مسافر باید ببیند تا تصمیم بگیرد Accept کند یا نه.
    final_price = serializers.SerializerMethodField()

    class Meta:
        model = PassengerRequest

        fields = [
            "id",
            "passenger_id",
            "origin_point",
            "destination_point",
            "status",
            "matched_auction",
            "matched_driver_id",
            "final_price",
            "compatibility_score",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields

    def get_final_price(self, obj) -> Decimal | None:
        if obj.matched_auction_id is None:
            return None

        auction = obj.matched_auction

        return calculate_fare(
            auction.driver_intent,
            auction.discount_percent,
        )


class AdminPassengerRequestSerializer(serializers.ModelSerializer):
    """
    خروجی PassengerRequest برای پنل Admin.

    علاوه بر نتیجه Matching، اطلاعات Passenger و Driver
    نیز در اختیار Admin قرار می‌گیرد.
    """

    passenger_id = serializers.UUIDField(
        source="passenger.id",
        read_only=True,
    )

    passenger_phone_number = serializers.CharField(
        source="passenger.phone_number",
        read_only=True,
    )

    # اطلاعات Driver از مسیر:
    # Auction → DriverIntent → Driver
    matched_driver_id = serializers.UUIDField(
        source="matched_auction.driver_intent.driver.id",
        read_only=True,
        allow_null=True,
    )

    matched_driver_phone_number = serializers.CharField(
        source="matched_auction.driver_intent.driver.phone_number",
        read_only=True,
        allow_null=True,
    )

    final_price = serializers.SerializerMethodField()

    origin = serializers.SerializerMethodField()
    destination = serializers.SerializerMethodField()

    class Meta:
        model = PassengerRequest

        fields = [
            "id",
            "passenger_id",
            "passenger_phone_number",
            "origin",
            "destination",
            "status",
            "matched_auction",
            "matched_driver_id",
            "matched_driver_phone_number",
            "final_price",
            "compatibility_score",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields

    def get_final_price(self, obj) -> Decimal | None:
        if obj.matched_auction_id is None:
            return None

        auction = obj.matched_auction

        return calculate_fare(
            auction.driver_intent,
            auction.discount_percent,
        )

    def get_origin(self, obj):
        """تبدیل Point مبدأ به latitude/longitude برای Frontend."""

        return {
            "latitude": obj.origin_point.y,
            "longitude": obj.origin_point.x,
        }

    def get_destination(self, obj):
        """تبدیل Point مقصد به latitude/longitude برای Frontend."""

        return {
            "latitude": obj.destination_point.y,
            "longitude": obj.destination_point.x,
        }