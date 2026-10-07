"""
AccountService
==============

لایه اصلی Business Logic مربوط به حساب‌های کاربری HAMSUO.

مسئولیت‌های اصلی:
- ساخت User و Profile
- دریافت و بروزرسانی User
- مدیریت DriverProfile
- ثبت DriverApplication
- بررسی و تأیید/رد DriverApplication

قوانین مهم Driver:
- هر Driver فقط یک National ID دارد.
- هر Driver فقط یک Vehicle Plate دارد.
- National ID نمی‌تواند بین دو Driver مشترک باشد.
- Vehicle Plate نمی‌تواند بین دو Driver مشترک باشد.
- این موارد هم هنگام ثبت Application و هم هنگام Approval بررسی می‌شوند.
"""

from django.db import IntegrityError, transaction
from django.db.models import Q
from .models import (
    User,
    DriverProfile,
    PassengerProfile,
    AdminProfile,
    DriverApplication,
)


class AccountService:
    """
    سرویس مرکزی مدیریت حساب‌های کاربران HAMSUO.
    """

    ALLOWED_UPDATE_FIELDS = {
        "first_name",
        "last_name",
        "birth_date",
        "gender",
    }

    DRIVER_PROFILE_UPDATE_FIELDS = {
        "national_id",
        "license_number",
        "vehicle_plate",
        "vehicle_model",
        "vehicle_color",
    }

    # ------------------------------------------------------------------
    # User
    # ------------------------------------------------------------------

    @staticmethod
    @transaction.atomic
    def create_user(
        phone_number,
        role,
        password=None,
        first_name="",
        last_name="",
        birth_date=None,
        gender=None,
    ):
        valid_roles = {
            User.Role.DRIVER,
            User.Role.PASSENGER,
            User.Role.ADMIN,
        }

        if role not in valid_roles:
            raise ValueError("Role کاربر معتبر نیست.")

        user = User.objects.create_user(
            phone_number=phone_number,
            password=password,
            role=role,
            first_name=first_name,
            last_name=last_name,
            birth_date=birth_date,
            gender=gender,
        )

        if role == User.Role.DRIVER:
            DriverProfile.objects.create(user=user)

        elif role == User.Role.PASSENGER:
            PassengerProfile.objects.create(user=user)

        elif role == User.Role.ADMIN:
            AdminProfile.objects.create(user=user)

        return user

    @staticmethod
    def get_user_by_phone(phone_number):
        return User.objects.filter(
            phone_number=phone_number
        ).first()

    @staticmethod
    @transaction.atomic
    def update_user(user, **validated_data):
        updated_fields = []

        for field, value in validated_data.items():
            if field not in AccountService.ALLOWED_UPDATE_FIELDS:
                raise ValueError(
                    f"فیلد {field} قابل ویرایش نیست."
                )

            setattr(user, field, value)
            updated_fields.append(field)

        if updated_fields:
            updated_fields.append("updated_at")

            user.save(
                update_fields=updated_fields
            )

        return user

    @staticmethod
    def get_user_profile(user):
        if user.role == User.Role.DRIVER:
            return getattr(
                user,
                "driver_profile",
                None,
            )

        if user.role == User.Role.PASSENGER:
            return getattr(
                user,
                "passenger_profile",
                None,
            )

        if user.role == User.Role.ADMIN:
            return getattr(
                user,
                "admin_profile",
                None,
            )

        return None

    # ------------------------------------------------------------------
    # Driver Profile
    # ------------------------------------------------------------------

    @staticmethod
    @transaction.atomic
    def update_driver_profile(user, **validated_data):
        if user.role != User.Role.DRIVER:
            raise ValueError(
                "فقط Driver می‌تواند DriverProfile داشته باشد."
            )

        profile = getattr(
            user,
            "driver_profile",
            None,
        )

        if profile is None:
            profile = DriverProfile.objects.create(
                user=user
            )

        updated_fields = []

        for field, value in validated_data.items():

            if field not in AccountService.DRIVER_PROFILE_UPDATE_FIELDS:
                raise ValueError(
                    f"فیلد {field} قابل ویرایش نیست."
                )

            # ----------------------------------------------------------
            # جلوگیری از ثبت National ID تکراری
            # ----------------------------------------------------------

            if field == "national_id" and value:
                duplicate_national_id = (
                    DriverProfile.objects
                    .filter(
                        national_id=value,
                    )
                    .exclude(
                        user=user,
                    )
                    .exists()
                )

                if duplicate_national_id:
                    raise ValueError(
                        "این کد ملی قبلاً برای یک راننده ثبت شده است."
                    )

            # ----------------------------------------------------------
            # جلوگیری از ثبت Plate تکراری
            # ----------------------------------------------------------

            if field == "vehicle_plate" and value:
                duplicate_vehicle_plate = (
                    DriverProfile.objects
                    .filter(
                        vehicle_plate=value,
                    )
                    .exclude(
                        user=user,
                    )
                    .exists()
                )

                if duplicate_vehicle_plate:
                    raise ValueError(
                        "این شماره پلاک قبلاً برای یک راننده ثبت شده است."
                    )

            setattr(
                profile,
                field,
                value,
            )

            updated_fields.append(field)

        if updated_fields:
            updated_fields.append("updated_at")

            try:
                profile.save(
                    update_fields=updated_fields
                )
            except IntegrityError:
                raise ValueError(
                    "کد ملی یا شماره پلاک قبلاً برای راننده دیگری ثبت شده است."
                )

        return profile

    # ------------------------------------------------------------------
    # Passenger Profile
    # ------------------------------------------------------------------

    @staticmethod
    @transaction.atomic
    def update_passenger_profile(user, **validated_data):
        if user.role != User.Role.PASSENGER:
            raise ValueError(
                "فقط Passenger می‌تواند PassengerProfile داشته باشد."
            )

        profile = getattr(
            user,
            "passenger_profile",
            None,
        )

        if profile is None:
            profile = PassengerProfile.objects.create(
                user=user
            )

        if validated_data:
            raise ValueError(
                "در حال حاضر هیچ فیلدی از PassengerProfile قابل ویرایش نیست."
            )

        return profile

    # ------------------------------------------------------------------
    # Admin Profile
    # ------------------------------------------------------------------

    @staticmethod
    @transaction.atomic
    def update_admin_profile(user, **validated_data):
        if user.role != User.Role.ADMIN:
            raise ValueError(
                "فقط Admin می‌تواند AdminProfile داشته باشد."
            )

        profile = getattr(
            user,
            "admin_profile",
            None,
        )

        if profile is None:
            profile = AdminProfile.objects.create(
                user=user
            )

        if validated_data:
            raise ValueError(
                "در حال حاضر هیچ فیلدی از AdminProfile قابل ویرایش نیست."
            )

        return profile

    # ------------------------------------------------------------------
    # Registration
    # ------------------------------------------------------------------

    @staticmethod
    @transaction.atomic
    def register_user(phone_number):
        if User.objects.filter(
            phone_number=phone_number,
        ).exists():
            raise ValueError(
                "این شماره تلفن قبلاً ثبت‌نام کرده است."
            )

        user = User.objects.create(
            phone_number=phone_number,
            role=User.Role.PASSENGER,
            is_phone_verified=False,
            is_active=True,
        )

        PassengerProfile.objects.create(
            user=user,
        )

        return user

    # ------------------------------------------------------------------
    # Driver Application Validation
    # ------------------------------------------------------------------

    @staticmethod
    def _validate_driver_identity_data(
        *,
        user,
        national_id,
        vehicle_plate,
    ):
        """
        بررسی می‌کند National ID و Vehicle Plate
        قبلاً برای Driver دیگری استفاده نشده باشند.

        این بررسی هم DriverProfileهای موجود را بررسی می‌کند
        و هم Applicationهای Pending سایر کاربران را.
        """

        # --------------------------------------------------------------
        # National ID در DriverProfile
        # --------------------------------------------------------------

        if DriverProfile.objects.filter(
            national_id=national_id,
        ).exclude(
            user=user,
        ).exists():
            raise ValueError(
                "این کد ملی قبلاً برای یک راننده ثبت شده است."
            )

        # --------------------------------------------------------------
        # Vehicle Plate در DriverProfile
        # --------------------------------------------------------------

        if DriverProfile.objects.filter(
            vehicle_plate=vehicle_plate,
        ).exclude(
            user=user,
        ).exists():
            raise ValueError(
                "این شماره پلاک قبلاً برای یک راننده ثبت شده است."
            )

        # --------------------------------------------------------------
        # National ID در Applicationهای Pending
        # --------------------------------------------------------------

        if DriverApplication.objects.filter(
            national_id=national_id,
            status=DriverApplication.Status.PENDING,
        ).exclude(
            user=user,
        ).exists():
            raise ValueError(
                "این کد ملی در یک درخواست Driver در حال بررسی است."
            )

        # --------------------------------------------------------------
        # Vehicle Plate در Applicationهای Pending
        # --------------------------------------------------------------

        if DriverApplication.objects.filter(
            vehicle_plate=vehicle_plate,
            status=DriverApplication.Status.PENDING,
        ).exclude(
            user=user,
        ).exists():
            raise ValueError(
                "این شماره پلاک در یک درخواست Driver در حال بررسی است."
            )

    # ------------------------------------------------------------------
    # Driver Application
    # ------------------------------------------------------------------

    @staticmethod
    @transaction.atomic
    def apply_for_driver(
        user,
        national_id,
        license_number,
        vehicle_plate,
        vehicle_model,
        vehicle_color,
    ):
        """
        ثبت درخواست Driver شدن توسط Passenger.

        National ID و Vehicle Plate قبل از ایجاد Application
        بررسی می‌شوند تا اطلاعات یک راننده برای دو نفر ثبت نشود.
        """

        if user.role != User.Role.PASSENGER:
            raise ValueError(
                "فقط Passenger می‌تواند درخواست Driver شدن بدهد."
            )

        existing_application = (
            DriverApplication.objects
            .filter(
                user=user,
            )
            .first()
        )

        if existing_application:

            if (
                existing_application.status
                == DriverApplication.Status.PENDING
            ):
                raise ValueError(
                    "درخواست Driver شما در حال بررسی است."
                )

            if (
                existing_application.status
                == DriverApplication.Status.APPROVED
            ):
                raise ValueError(
                    "این کاربر قبلاً به‌عنوان Driver تأیید شده است."
                )

        # --------------------------------------------------------------
        # بررسی مالکیت National ID و Plate
        # --------------------------------------------------------------

        AccountService._validate_driver_identity_data(
            user=user,
            national_id=national_id,
            vehicle_plate=vehicle_plate,
        )

        # --------------------------------------------------------------
        # درخواست قبلی Reject شده
        # --------------------------------------------------------------

        if existing_application:
            existing_application.national_id = national_id
            existing_application.license_number = license_number
            existing_application.vehicle_plate = vehicle_plate
            existing_application.vehicle_model = vehicle_model
            existing_application.vehicle_color = vehicle_color
            existing_application.status = (
                DriverApplication.Status.PENDING
            )
            existing_application.rejection_reason = None

            try:
                existing_application.save()
            except IntegrityError:
                raise ValueError(
                    "کد ملی یا شماره پلاک قبلاً در سیستم ثبت شده است."
                )

            return existing_application

        # --------------------------------------------------------------
        # درخواست جدید
        # --------------------------------------------------------------

        try:
            application = DriverApplication.objects.create(
                user=user,
                national_id=national_id,
                license_number=license_number,
                vehicle_plate=vehicle_plate,
                vehicle_model=vehicle_model,
                vehicle_color=vehicle_color,
            )
        except IntegrityError:
            raise ValueError(
                "کد ملی یا شماره پلاک قبلاً در سیستم ثبت شده است."
            )

        return application

    # ------------------------------------------------------------------
    # Driver Application Review
    # ------------------------------------------------------------------

    @staticmethod
    @transaction.atomic
    def review_driver_application(
        application,
        status,
        rejection_reason=None,
    ):
        """
        بررسی درخواست Driver توسط Admin.

        هنگام Approval دوباره National ID و Plate بررسی می‌شوند
        تا حتی در صورت Race Condition نیز Driver تکراری ایجاد نشود.
        """

        if application.status != DriverApplication.Status.PENDING:
            raise ValueError(
                "فقط درخواست‌های در حال بررسی قابل بررسی هستند."
            )

        user = application.user

        # --------------------------------------------------------------
        # Approval
        # --------------------------------------------------------------

        if status == DriverApplication.Status.APPROVED:

            # ----------------------------------------------------------
            # بررسی مجدد اطلاعات هویتی و خودرو
            # ----------------------------------------------------------

            AccountService._validate_driver_identity_data(
                user=user,
                national_id=application.national_id,
                vehicle_plate=application.vehicle_plate,
            )

            try:
                DriverProfile.objects.create(
                    user=user,
                    national_id=application.national_id,
                    license_number=application.license_number,
                    vehicle_plate=application.vehicle_plate,
                    vehicle_model=application.vehicle_model,
                    vehicle_color=application.vehicle_color,
                )

                user.role = User.Role.DRIVER

                user.save(
                    update_fields=[
                        "role",
                        "updated_at",
                    ]
                )

            except IntegrityError:
                raise ValueError(
                    "کد ملی یا شماره پلاک قبلاً برای راننده دیگری ثبت شده است."
                )

            application.status = (
                DriverApplication.Status.APPROVED
            )

            application.rejection_reason = None

        # --------------------------------------------------------------
        # Rejection
        # --------------------------------------------------------------

        elif status == DriverApplication.Status.REJECTED:

            if not rejection_reason:
                raise ValueError(
                    "برای رد درخواست، دلیل رد الزامی است."
                )

            application.status = (
                DriverApplication.Status.REJECTED
            )

            application.rejection_reason = rejection_reason

        else:
            raise ValueError(
                "وضعیت بررسی معتبر نیست."
            )

        application.save(
            update_fields=[
                "status",
                "rejection_reason",
                "updated_at",
            ]
        )

        return application

# ======================================================================
# Admin User List (جستجو، فیلتر، مرتب‌سازی)
# ======================================================================

_DIGITS = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
    "01234567890123456789",
)

# نام فیلد مرتب‌سازی (فرانت) → فیلدهای واقعی ORM
ADMIN_USER_ORDERING_PATHS = {
    "created_at": ["created_at"],
    "phone_number": ["phone_number"],
    "name": ["last_name", "first_name"],
    "role": ["role"],
    "is_active": ["is_active"],
    "is_phone_verified": ["is_phone_verified"],
}


def _normalize_text(value):
    """ارقام فارسی/عربی → انگلیسی، ی/ک عربی → فارسی."""
    return (
        value.translate(_DIGITS)
        .replace("ي", "ی")
        .replace("ك", "ک")
        .strip()
    )


def _user_search_q(term):
    phone_term = term
    if term.isdigit():
        phone_term = term.lstrip("0") or term  # 0912... و +98912... هر دو پیدا شوند

    return (
        Q(phone_number__icontains=phone_term)
        | Q(first_name__icontains=term)
        | Q(last_name__icontains=term)
        | Q(id__icontains=term)
        | Q(driver_profile__vehicle_plate__icontains=term)
        | Q(driver_profile__national_id__icontains=term)
        | Q(driver_profile__license_number__icontains=term)
    )


def get_admin_user_queryset(
    *,
    search=None,
    role=None,
    is_active=None,
    is_phone_verified=None,
    driver_verified=None,
    driver_active=None,
    created_from=None,
    created_to=None,
    ordering="-created_at",
):
    """هستهٔ مشترک list و export کاربران."""

    qs = User.objects.select_related("driver_profile")

    # هر کلمه باید جایی match شود (AND بین کلمات، OR بین فیلدها)
    if search:
        for term in _normalize_text(search).split():
            qs = qs.filter(_user_search_q(term))

    if role:
        qs = qs.filter(role__in=role)

    if is_active is not None:
        qs = qs.filter(is_active=is_active)

    if is_phone_verified is not None:
        qs = qs.filter(is_phone_verified=is_phone_verified)

    if driver_verified is not None:
        qs = qs.filter(driver_profile__is_verified=driver_verified)

    if driver_active is not None:
        qs = qs.filter(driver_profile__is_active_driver=driver_active)

    if created_from:
        qs = qs.filter(created_at__date__gte=created_from)
    if created_to:
        qs = qs.filter(created_at__date__lte=created_to)

    ordering = ordering or "-created_at"
    desc = ordering.startswith("-")
    fields = ADMIN_USER_ORDERING_PATHS.get(
        ordering.lstrip("-"), ["created_at"]
    )
    fields = [f"-{f}" if desc else f for f in fields]

    # tie-breaker برای pagination پایدار
    return qs.order_by(*fields, "-created_at", "id")