from django.utils import timezone
from rest_framework import serializers

from .models import User, DriverProfile, PassengerProfile, AdminProfile, DriverApplication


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


class RegisterSerializer(serializers.Serializer):
    """
    Serializer ثبت‌نام اولیه کاربر.

    ثبت‌نام در HAMSUO فقط با شماره تلفن انجام می‌شود.
    کاربر در زمان ثبت‌نام Role انتخاب نمی‌کند.

    تمام کاربران جدید ابتدا Passenger هستند.
    اطلاعات تکمیلی پروفایل بعد از ورود توسط خود کاربر تکمیل می‌شود.
    """

    phone_number = serializers.CharField(
        max_length=20,
    )

    def validate_phone_number(self, value):
        """
        بررسی می‌کند که شماره تلفن قبلاً ثبت نشده باشد.
        """

        if User.objects.filter(
                phone_number=value,
        ).exists():
            raise serializers.ValidationError(
                "این شماره تلفن قبلاً ثبت‌نام کرده است."
            )

        return value


class DriverApplicationSerializer(serializers.ModelSerializer):
    """
    Serializer درخواست Driver شدن.

    Passenger اطلاعات موردنیاز راننده را ارسال می‌کند.
    وضعیت Application توسط سیستم مدیریت می‌شود
    و کاربر اجازه تغییر آن را ندارد.
    """

    class Meta:
        model = DriverApplication

        fields = [
            "id",
            "national_id",
            "license_number",
            "vehicle_plate",
            "vehicle_model",
            "vehicle_color",
            "status",
            "rejection_reason",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "status",
            "rejection_reason",
            "created_at",
            "updated_at",
        ]

    def validate_national_id(self, value):
        """
        کد ملی باید دقیقاً ۱۰ رقم باشد.
        """

        if not value.isdigit() or len(value) != 10:
            raise serializers.ValidationError(
                "کد ملی باید دقیقاً ۱۰ رقم باشد."
            )

        return value


class DriverApplicationListRequestSerializer(serializers.Serializer):
    """
    Serializer دریافت تنظیمات لیست درخواست‌های Driver.

    Pagination از طریق Body کنترل می‌شود
    و هیچ پارامتری داخل URL قرار نمی‌گیرد.
    """

    page = serializers.IntegerField(
        required=False,
        default=1,
        min_value=1,
    )

    page_size = serializers.IntegerField(
        required=False,
        default=20,
        min_value=1,
        max_value=100,
    )


class DriverApplicationReviewSerializer(serializers.Serializer):
    """
    Serializer بررسی درخواست Driver توسط Admin.

    Admin می‌تواند درخواست را:
    - approved
    - rejected

    کند.

    شناسه درخواست نیز از داخل Body دریافت می‌شود.
    در صورت Reject شدن، دلیل رد درخواست الزامی است.
    """

    application_id = serializers.UUIDField()

    status = serializers.ChoiceField(
        choices=[
            DriverApplication.Status.APPROVED,
            DriverApplication.Status.REJECTED,
        ]
    )

    rejection_reason = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True,
    )

    def validate(self, attrs):
        """
        بررسی اطلاعات نهایی Review.

        اگر درخواست Reject شود،
        دلیل رد الزامی است.

        اگر درخواست Approve شود،
        دلیل رد حذف می‌شود.
        """

        if (
                attrs["status"]
                == DriverApplication.Status.REJECTED
                and not attrs.get("rejection_reason")
        ):
            raise serializers.ValidationError(
                {
                    "rejection_reason": (
                        "برای رد درخواست، دلیل رد الزامی است."
                    )
                }
            )

        if (
                attrs["status"]
                == DriverApplication.Status.APPROVED
        ):
            attrs["rejection_reason"] = None

        return attrs


class AdminUserListSerializer(serializers.ModelSerializer):
    """
    Serializer نمایش کاربران در پنل Admin.

    اطلاعات پایه User را برای نمایش در جدول کاربران
    در اختیار Frontend قرار می‌دهد.
    """

    class Meta:
        model = User

        fields = [
            "id",
            "phone_number",
            "first_name",
            "last_name",
            "role",
            "is_phone_verified",
            "is_active",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields


class AdminUserDetailSerializer(serializers.ModelSerializer):
    """
    Serializer نمایش جزئیات کامل User برای Admin.

    اطلاعات User و Profileهای مرتبط را
    برای نمایش در پنل مدیریت برمی‌گرداند.
    """

    passenger_profile = PassengerProfileSerializer(
        read_only=True,
    )

    driver_profile = DriverProfileSerializer(
        read_only=True,
    )

    admin_profile = AdminProfileSerializer(
        read_only=True,
    )

    class Meta:
        model = User

        fields = [
            "id",
            "phone_number",
            "first_name",
            "last_name",
            "birth_date",
            "gender",
            "role",
            "is_phone_verified",
            "is_active",
            "is_staff",
            "created_at",
            "updated_at",
            "passenger_profile",
            "driver_profile",
            "admin_profile",
        ]

        read_only_fields = fields


class AdminUserDetailRequestSerializer(serializers.Serializer):
    """
    Serializer دریافت اطلاعات موردنیاز
    برای نمایش جزئیات یک User توسط Admin.
    """

    user_id = serializers.UUIDField()


class DriverApplicationAdminSerializer(DriverApplicationSerializer):
    user_id = serializers.UUIDField(source="user.id", read_only=True)
    phone_number = serializers.CharField(source="user.phone_number", read_only=True)
    full_name = serializers.SerializerMethodField()

    class Meta(DriverApplicationSerializer.Meta):
        fields = DriverApplicationSerializer.Meta.fields + ["user_id", "phone_number", "full_name"]
        read_only_fields = fields

    def get_full_name(self, obj):
        return obj.user.full_name


# ============================================================
# Admin User Filters (مشترک بین list و export)
# ============================================================

ADMIN_USER_ORDERING_FIELDS = [
    "created_at",
    "phone_number",
    "name",
    "role",
    "is_active",
    "is_phone_verified",
]

ADMIN_USER_ORDERING_CHOICES = (
    ADMIN_USER_ORDERING_FIELDS
    + [f"-{f}" for f in ADMIN_USER_ORDERING_FIELDS]
)


class AdminUserFilterSerializer(serializers.Serializer):
    """بدنه‌ی list و export کاربران (هر دو دقیقاً همین فیلترها)."""

    page = serializers.IntegerField(required=False, min_value=1, default=1)
    page_size = serializers.IntegerField(
        required=False, min_value=1, max_value=100, default=20
    )

    search = serializers.CharField(
        required=False, allow_blank=True, max_length=100
    )

    role = serializers.ListField(
        child=serializers.ChoiceField(choices=User.Role.choices),
        required=False,
    )

    is_active = serializers.BooleanField(required=False, allow_null=True)
    is_phone_verified = serializers.BooleanField(required=False, allow_null=True)

    # فقط روی رانندگان اثر دارد
    driver_verified = serializers.BooleanField(required=False, allow_null=True)
    driver_active = serializers.BooleanField(required=False, allow_null=True)

    created_from = serializers.DateField(required=False)
    created_to = serializers.DateField(required=False)

    ordering = serializers.ChoiceField(
        choices=ADMIN_USER_ORDERING_CHOICES,
        required=False,
        default="-created_at",
    )

    def validate(self, attrs):
        lo, hi = attrs.get("created_from"), attrs.get("created_to")
        if lo and hi and lo > hi:
            raise serializers.ValidationError(
                {"created_to": "created_to نباید کوچکتر از created_from باشد."}
            )
        return attrs
