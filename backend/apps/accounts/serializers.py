from django.utils import timezone
from rest_framework import serializers

from .models import User, DriverProfile, PassengerProfile, AdminProfile


class DriverProfileSerializer(serializers.ModelSerializer):
    """
    Serializer مربوط به DriverProfile.

    اطلاعات هویتی و خودروی راننده را مدیریت می‌کند.
    وضعیت verification توسط سیستم مدیریت می‌شود و کاربر
    اجازه تغییر مستقیم آن را ندارد.
    """

    class Meta:
        model = DriverProfile
        fields = [
            "national_id",
            "license_number",
            "vehicle_plate",
            "vehicle_model",
            "vehicle_color",
            "is_verified",
            "is_active_driver",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "is_verified",
            "created_at",
            "updated_at",
        ]

    def validate_national_id(self, value):
        """
        اعتبارسنجی کد ملی.

        در این مرحله فقط مقدار عددی و طول استاندارد بررسی می‌شود.
        اعتبارسنجی کامل کد ملی می‌تواند در مرحله بعد اضافه شود.
        """

        if value and (not value.isdigit() or len(value) != 10):
            raise serializers.ValidationError(
                "کد ملی باید شامل ۱۰ رقم باشد."
            )

        return value


class PassengerProfileSerializer(serializers.ModelSerializer):
    """
    Serializer مربوط به PassengerProfile.

    وضعیت verification فقط توسط سیستم مدیریت می‌شود.
    """

    class Meta:
        model = PassengerProfile
        fields = [
            "is_verified",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "is_verified",
            "created_at",
            "updated_at",
        ]


class AdminProfileSerializer(serializers.ModelSerializer):
    """
    Serializer مربوط به AdminProfile.

    اطلاعات AdminProfile فعلاً فقط شامل زمان ایجاد و بروزرسانی است.
    """

    class Meta:
        model = AdminProfile
        fields = [
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "created_at",
            "updated_at",
        ]


class UserSerializer(serializers.ModelSerializer):
    """
    Serializer اصلی User.

    این Serializer برای نمایش اطلاعات کاربر و بروزرسانی
    اطلاعات عمومی قابل ویرایش User استفاده می‌شود.

    فیلدهای حساس مانند Role، شماره تلفن، وضعیت فعال بودن
    و تأیید شماره تلفن از طریق این Serializer قابل تغییر نیستند.
    """

    driver_profile = DriverProfileSerializer(read_only=True)
    passenger_profile = PassengerProfileSerializer(read_only=True)
    admin_profile = AdminProfileSerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "phone_number",
            "role",
            "first_name",
            "last_name",
            "birth_date",
            "gender",
            "is_phone_verified",
            "is_active",
            "driver_profile",
            "passenger_profile",
            "admin_profile",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "phone_number",
            "role",
            "is_phone_verified",
            "is_active",
            "created_at",
            "updated_at",
            "driver_profile",
            "passenger_profile",
            "admin_profile",
        ]

    def validate_birth_date(self, value):
        """
        بررسی می‌کند که تاریخ تولد در آینده نباشد.
        """

        if value and value > timezone.localdate():
            raise serializers.ValidationError(
                "تاریخ تولد نمی‌تواند در آینده باشد."
            )

        return value


class PasswordLoginSerializer(serializers.Serializer):
    """
    Serializer ورود با شماره تلفن و رمز عبور.
    """

    # شماره تلفن کاربر
    phone_number = serializers.CharField(
        max_length=20,
    )

    # رمز عبور کاربر
    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )


class RequestOTPSerializer(serializers.Serializer):
    """
    Serializer درخواست ارسال OTP.
    """

    # شماره تلفن دریافت‌کننده OTP
    phone_number = serializers.CharField(
        max_length=20,
    )


class VerifyOTPSerializer(serializers.Serializer):
    """
    Serializer تأیید OTP.
    """

    # شماره تلفن کاربر
    phone_number = serializers.CharField(
        max_length=20,
    )

    # کد OTP واردشده توسط کاربر
    otp = serializers.CharField(
        max_length=6,
        min_length=6,
    )