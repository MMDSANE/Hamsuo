# matching/serializers.py

from django.contrib.gis.geos import Point
from rest_framework import serializers

from .models import PassengerRequest


class PointInputSerializer(serializers.Serializer):
    """ورودی مختصات جغرافیایی به شکل ساده برای Frontend."""
    latitude = serializers.FloatField(min_value=-90, max_value=90)
    longitude = serializers.FloatField(min_value=-180, max_value=180)


class PassengerRequestCreateSerializer(serializers.Serializer):
    """ورودی ثبت درخواست جدید مسافر."""
    origin = PointInputSerializer()
    destination = PointInputSerializer()

    def validate(self, attrs):
        origin = attrs["origin"]
        destination = attrs["destination"]
        if (
                origin["latitude"] == destination["latitude"]
                and origin["longitude"] == destination["longitude"]
        ):
            raise serializers.ValidationError("مبدأ و مقصد نمی‌توانند یکسان باشند.")
        return attrs

    def to_points(self):
        """تبدیل داده‌ی اعتبارسنجی‌شده به دو شیء Point."""
        data = self.validated_data
        origin = Point(
            data["origin"]["longitude"], data["origin"]["latitude"], srid=4326
        )
        destination = Point(
            data["destination"]["longitude"], data["destination"]["latitude"], srid=4326
        )
        return origin, destination


class PassengerRequestSerializer(serializers.ModelSerializer):
    """خروجی کامل یک PassengerRequest برای نمایش به کلاینت."""
    passenger_id = serializers.UUIDField(source="passenger.id", read_only=True)
    matched_driver_id = serializers.UUIDField(
        source="matched_intent.driver.id", read_only=True, allow_null=True
    )

    class Meta:
        model = PassengerRequest
        fields = [
            "id",
            "passenger_id",
            "origin_point",
            "destination_point",
            "status",
            "matched_intent",
            "matched_driver_id",
            "compatibility_score",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class AdminPassengerRequestSerializer(serializers.ModelSerializer):
    """خروجی مخصوص پنل Admin با اطلاعات خوانا و مختصات ساده."""
    passenger_id = serializers.UUIDField(source="passenger.id", read_only=True)
    passenger_phone_number = serializers.CharField(source="passenger.phone_number", read_only=True)

    matched_driver_id = serializers.UUIDField(
        source="matched_intent.driver.id", read_only=True, allow_null=True
    )
    matched_driver_phone_number = serializers.CharField(
        source="matched_intent.driver.phone_number", read_only=True, allow_null=True
    )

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
            "matched_intent",
            "matched_driver_id",
            "matched_driver_phone_number",
            "compatibility_score",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_origin(self, obj):
        return {"latitude": obj.origin_point.y, "longitude": obj.origin_point.x}

    def get_destination(self, obj):
        return {"latitude": obj.destination_point.y, "longitude": obj.destination_point.x}
