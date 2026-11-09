"""
Settlement Serializers
=======================

فقط برای API مدیریتی (Admin). fare_per_km از قبل جزو PolicySetting
است و از همان API تنظیمات Policy مدیریت می‌شود — اینجا تکرار نشده.
"""

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Payment, RefundPolicy, Settlement


def run_model_clean(instance):
    try:
        instance.full_clean()
    except DjangoValidationError as exc:
        raise serializers.ValidationError(
            exc.message_dict if hasattr(exc, "message_dict") else exc.messages
        )


class PointInputSerializer(serializers.Serializer):
    latitude = serializers.FloatField()
    longitude = serializers.FloatField()


class FarePreviewSerializer(serializers.Serializer):
    """
    Body: {"origin": {"latitude", "longitude"}, "destination": {...}}
    همان شکل ورودی origin/destination در DriverIntentCreateSerializer.
    """

    origin = PointInputSerializer()
    destination = PointInputSerializer()


class RefundPolicySerializer(serializers.ModelSerializer):

    class Meta:
        model = RefundPolicy
        fields = [
            "id", "name", "max_refund_percent", "valid_hours_after_trip",
            "is_active", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, attrs):
        instance = self.instance or RefundPolicy()

        for field, value in attrs.items():
            setattr(instance, field, value)

        run_model_clean(instance)
        return attrs


class RefundPolicyUpdateSerializer(RefundPolicySerializer):
    id = serializers.UUIDField()

    class Meta(RefundPolicySerializer.Meta):
        fields = RefundPolicySerializer.Meta.fields
        read_only_fields = ["created_at", "updated_at"]


class PaymentSerializer(serializers.ModelSerializer):
    """فقط خواندنی — Payment از طریق Flow پرداخت واقعی ساخته می‌شود، نه این API."""

    class Meta:
        model = Payment
        fields = ["id", "trip", "passenger", "amount", "method", "status", "paid_at", "created_at"]
        read_only_fields = fields


class SettlementSerializer(serializers.ModelSerializer):
    """فقط خواندنی — Settlement از Flow تکمیل Trip ساخته می‌شود، نه این API."""

    class Meta:
        model = Settlement
        fields = [
            "id", "trip", "passenger", "payment", "refund_policy",
            "amount", "refund_amount", "status",
            "created_at", "updated_at",
        ]
        read_only_fields = fields
