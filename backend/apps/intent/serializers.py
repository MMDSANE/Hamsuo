# intent/serializers.py

"""
Intent Serializers
===================
تبدیل داده بین فرمت API (JSON) و مدل‌های DriverIntent / LockedDestination.
"""

from django.contrib.gis.geos import Point
from rest_framework import serializers

from .models import DriverIntent, LockedDestination


class PointInputSerializer(serializers.Serializer):
    """
    ساختار ورودی یک نقطه جغرافیایی از سمت Frontend.
    Frontend مختصات را به‌صورت latitude/longitude ساده می‌فرستد
    و این سریالایزر آن را به Point تبدیل می‌کند.
    """
    latitude = serializers.FloatField(min_value=-90, max_value=90)
    longitude = serializers.FloatField(min_value=-180, max_value=180)

    def to_point(self):
        """تبدیل داده اعتبارسنجی‌شده به شیء Point جغرافیایی."""
        data = self.validated_data
        return Point(data["longitude"], data["latitude"], srid=4326)


class DriverIntentCreateSerializer(serializers.Serializer):
    """
    ورودی ثبت Intent جدید.
    عمداً از ModelSerializer استفاده نشده چون ورودی (lat/lng) با
    فیلد واقعی مدل (PointField) فرق دارد و نیاز به تبدیل دستی است.
    """
    origin = PointInputSerializer()
    destination = PointInputSerializer()

    def validate(self, attrs):
        """
        بررسی اینکه مبدأ و مقصد کاملاً یکسان نباشند
        (این یک اعتبارسنجی سطحی است؛ بررسی فاصله دقیق در services انجام می‌شود).
        """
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


class LockedDestinationSerializer(serializers.ModelSerializer):
    """نمایش اطلاعات مقصد قفل‌شده در خروجی API."""

    class Meta:
        model = LockedDestination
        fields = ["locked_point", "locked_at"]


class DriverIntentSerializer(serializers.ModelSerializer):
    """
    خروجی کامل یک DriverIntent برای نمایش به کلاینت.
    شامل اطلاعات Lock (در صورت وجود) به‌صورت nested.
    """
    locked_destination = LockedDestinationSerializer(read_only=True)
    driver_id = serializers.UUIDField(source="driver.id", read_only=True)

    class Meta:
        model = DriverIntent
        fields = [
            "id",
            "driver_id",
            "origin_point",
            "destination_point",
            "status",
            "locked_at",
            "locked_destination",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields