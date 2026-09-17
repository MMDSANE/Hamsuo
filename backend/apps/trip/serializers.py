"""
Trip API Serializers

این فایل فقط وظیفهٔ تبدیل و اعتبارسنجی داده‌های API را دارد.

Business Logic مربوط به Trip داخل services.py قرار دارد
و Serializer مستقیماً وضعیت Trip را تغییر نمی‌دهد.
"""

from rest_framework import serializers

from .models import Trip, TripPassenger


class TripPassengerSerializer(serializers.ModelSerializer):
    """
    اطلاعات یک مسافر داخل Trip را برمی‌گرداند.
    """

    passenger_id = serializers.UUIDField(
        source="passenger.id",
        read_only=True,
    )

    class Meta:
        model = TripPassenger
        fields = [
            "passenger_id",
            "pickup_point",
            "dropoff_point",
            "status",
            "created_at",
        ]
        read_only_fields = fields


class TripSerializer(serializers.ModelSerializer):
    """
    اطلاعات کامل Trip برای Frontend.

    هیچ IDای برای عملیات داخل URL استفاده نمی‌شود.
    trip_id فقط در Response وجود دارد تا Frontend بتواند
    رکورد را در State خودش شناسایی کند.
    """

    passengers = TripPassengerSerializer(
        source="trip_passengers",
        many=True,
        read_only=True,
    )

    class Meta:
        model = Trip
        fields = [
            "id",
            "status",
            "route_polyline",
            "started_at",
            "ended_at",
            "created_at",
            "updated_at",
            "passengers",
        ]
        read_only_fields = fields
