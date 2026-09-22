"""
Policy Serializers
==================

فقط برای API مدیریتی Policy (فقط Admin).

طبق Rule 2 پروژه، هیچ ID‌ای در URL Path استفاده نمی‌شود؛ برای ویرایش یک
رکورد مشخص (TimeWindow / RegionRule / DiscountCap)، همان الگوی موجود در
`intent` (مثل `intent_id` در Body برای Complete) استفاده شده: شناسه در
Body ارسال می‌شود، نه در URL.

Validation مدل‌ها (متد `clean()` در models.py) از طریق `full_clean()`
در `validate()` هر Serializer اجرا و به خطای استاندارد DRF تبدیل می‌شود؛
بنابراین منطق Validation دوباره‌نویسی نشده و فقط یک‌بار در models.py است.
"""

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .defaults import SETTING_SPECS
from .models import DiscountCap, PolicySetting, RegionRule, TimeWindow


def run_model_clean(instance):
    """
    اجرای full_clean() مدل و تبدیل ValidationError جنگو به DRF.
    """

    try:
        instance.full_clean()
    except DjangoValidationError as exc:
        raise serializers.ValidationError(exc.message_dict if hasattr(exc, "message_dict") else exc.messages)


# ---------------------------------------------------------------------------
# PolicySetting
# ---------------------------------------------------------------------------

class PolicySettingSerializer(serializers.ModelSerializer):
    """
    نمایش یک PolicySetting (فقط خواندنی).
    """

    label = serializers.SerializerMethodField()

    class Meta:
        model = PolicySetting
        fields = ["key", "label", "value", "is_active", "updated_at"]

    def get_label(self, obj):
        spec = SETTING_SPECS.get(obj.key)
        return spec.label if spec else obj.key


class PolicySettingUpdateSerializer(serializers.Serializer):
    """
    ایجاد/به‌روزرسانی مقدار یک PolicySetting.

    Body:
        {"key": "min_driver_rating", "value": 4.5, "is_active": true}

    "key" باید یکی از کلیدهای شناخته‌شده در apps/policy/defaults.py باشد.
    "is_active" اختیاری است (پیش‌فرض True).
    """

    key = serializers.ChoiceField(choices=list(SETTING_SPECS.keys()))
    value = serializers.DecimalField(max_digits=12, decimal_places=4)
    is_active = serializers.BooleanField(required=False, default=True)

    def save(self, **kwargs):
        data = self.validated_data

        instance, _created = PolicySetting.objects.get_or_create(
            key=data["key"],
            defaults={"value": data["value"], "is_active": data["is_active"]},
        )

        instance.value = data["value"]
        instance.is_active = data["is_active"]

        run_model_clean(instance)
        instance.save(update_fields=["value", "is_active", "updated_at"])

        return instance


# ---------------------------------------------------------------------------
# DiscountCap
# ---------------------------------------------------------------------------

class DiscountCapSerializer(serializers.ModelSerializer):

    class Meta:
        model = DiscountCap
        fields = ["id", "name", "max_percent", "is_active", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, attrs):
        instance = self.instance or DiscountCap()

        for field, value in attrs.items():
            setattr(instance, field, value)

        run_model_clean(instance)
        return attrs


class DiscountCapUpdateSerializer(DiscountCapSerializer):
    """
    مثل DiscountCapSerializer، به‌علاوه "id" الزامی در Body
    برای مشخص کردن رکورد موردنظر (طبق Rule 2، نه در URL).
    """

    # نکته: بر خلاف intent/auction، مدل‌های policy از UUID به‌عنوان
    # کلید اصلی استفاده نمی‌کنند (BigAutoField پیش‌فرض جنگو).
    id = serializers.IntegerField()

    class Meta(DiscountCapSerializer.Meta):
        fields = DiscountCapSerializer.Meta.fields
        read_only_fields = ["created_at", "updated_at"]


# ---------------------------------------------------------------------------
# TimeWindow
# ---------------------------------------------------------------------------

class TimeWindowSerializer(serializers.ModelSerializer):

    class Meta:
        model = TimeWindow
        fields = [
            "id", "name", "rule_type", "start_time", "end_time",
            "days_of_week", "region_rule", "is_active",
            "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, attrs):
        instance = self.instance or TimeWindow()

        for field, value in attrs.items():
            setattr(instance, field, value)

        run_model_clean(instance)
        return attrs


class TimeWindowUpdateSerializer(TimeWindowSerializer):

    id = serializers.IntegerField()

    class Meta(TimeWindowSerializer.Meta):
        fields = TimeWindowSerializer.Meta.fields
        read_only_fields = ["created_at", "updated_at"]


# ---------------------------------------------------------------------------
# RegionRule
# ---------------------------------------------------------------------------

class RegionRuleSerializer(serializers.ModelSerializer):
    time_windows = TimeWindowSerializer(many=True, read_only=True)

    class Meta:
        model = RegionRule
        fields = [
            "id", "name", "status", "max_discount_percent", "boundary",
            "is_active", "time_windows", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, attrs):
        instance = self.instance or RegionRule()

        for field, value in attrs.items():
            setattr(instance, field, value)

        run_model_clean(instance)
        return attrs


class RegionRuleUpdateSerializer(RegionRuleSerializer):

    id = serializers.IntegerField()

    class Meta(RegionRuleSerializer.Meta):
        fields = RegionRuleSerializer.Meta.fields
        read_only_fields = ["created_at", "updated_at"]
