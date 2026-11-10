from decimal import Decimal

from django.contrib.gis.geos import Point
from rest_framework import serializers

from apps.settlement.services import calculate_fare
from apps.auction.services import get_joining_state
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
    """

    passenger_id = serializers.UUIDField(
        source="passenger.id",
        read_only=True,
    )

    matches = serializers.SerializerMethodField()

    class Meta:
        model = PassengerRequest
        fields = [
            "id",
            "passenger_id",
            "origin_point",
            "destination_point",
            "status",
            "matches",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_matches(self, obj):
        """
        تمام Matchهای مربوط به این PassengerRequest را برمی‌گرداند.
        """
        matches = []

        for offer in obj.auction_offers.select_related(
                "auction__driver_intent__driver",
                "auction__trip",
        ).all():
            auction = offer.auction
            driver_intent = auction.driver_intent
            driver = driver_intent.driver

            # استخراج مقصد راننده از DriverIntent
            destination = None
            if driver_intent.destination_point:
                destination = {
                    "latitude": driver_intent.destination_point.y,
                    "longitude": driver_intent.destination_point.x,
                }

            matches.append(
                {
                    "id": str(offer.id),
                    "auction_id": str(auction.id),
                    "driver_id": str(driver.id),
                    "driver_name": driver.full_name or "راننده",
                    "compatibility_score": offer.compatibility_score,
                    "status": offer.status,
                    "final_price": calculate_fare(
                        driver_intent,
                        auction.discount_percent,
                    ),
                    "discount_percent": auction.discount_percent,
                    **{
                        key: value
                        for key, value in get_joining_state(auction).items()
                        if key != "can_join"
                    },
                    "destination": destination,  # ← اضافه شد
                    "created_at": offer.created_at,
                    "updated_at": offer.updated_at,
                }
            )

        return matches

class AdminPassengerRequestSerializer(serializers.ModelSerializer):
    """
    خروجی PassengerRequest برای پنل Admin.

    تمام Matchهای مربوط به Request نمایش داده می‌شوند.
    """

    passenger_id = serializers.UUIDField(
        source="passenger.id",
        read_only=True,
    )

    passenger_phone_number = serializers.CharField(
        source="passenger.phone_number",
        read_only=True,
    )

    matches = serializers.SerializerMethodField()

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
            "matches",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields

    def get_matches(self, obj):
        """
        تمام Matchهای مربوط به این PassengerRequest را برمی‌گرداند.
        """

        matches = []

        for offer in obj.auction_offers.select_related(
            "auction__driver_intent__driver",
        ).all():
            auction = offer.auction
            driver_intent = auction.driver_intent
            driver = driver_intent.driver

            matches.append(
                {
                    "id": str(offer.id),
                    "auction_id": str(auction.id),
                    "driver_id": str(driver.id),
                    "driver_phone_number": driver.phone_number,
                    "compatibility_score": offer.compatibility_score,
                    "status": offer.status,
                    "final_price": calculate_fare(
                        driver_intent,
                        auction.discount_percent,
                    ),
                    "discount_percent": auction.discount_percent,
                    "created_at": offer.created_at,
                    "updated_at": offer.updated_at,
                }
            )

        return matches

    def get_origin(self, obj):
        return {
            "latitude": obj.origin_point.y,
            "longitude": obj.origin_point.x,
        }

    def get_destination(self, obj):
        return {
            "latitude": obj.destination_point.y,
            "longitude": obj.destination_point.x,
        }