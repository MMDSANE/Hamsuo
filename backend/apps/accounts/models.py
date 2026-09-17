import uuid
from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.core.validators import RegexValidator
from django.db import models


class UserManager(BaseUserManager):
    def create_user(self, phone_number, password=None, **extra_fields):
        if not phone_number:
            raise ValueError("شماره تلفن الزامی است.")

        user = self.model(phone_number=phone_number, **extra_fields)

        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()

        user.save(using=self._db)
        return user

    def create_superuser(self, phone_number, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", User.Role.ADMIN)
        extra_fields.setdefault("is_phone_verified", True)

        if not extra_fields.get("is_staff"):
            raise ValueError("Superuser باید is_staff=True داشته باشد.")

        if not extra_fields.get("is_superuser"):
            raise ValueError("Superuser باید is_superuser=True داشته باشد.")

        return self.create_user(phone_number, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    class Role(models.TextChoices):
        DRIVER = "driver", "Driver"
        PASSENGER = "passenger", "Passenger"
        ADMIN = "admin", "Admin"

    class Gender(models.TextChoices):
        MALE = "male", "Male"
        FEMALE = "female", "Female"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    phone_number = models.CharField(
        max_length=20,
        unique=True,
        validators=[
            RegexValidator(
                regex=r"^\+?[0-9]{10,19}$",
                message="شماره تلفن معتبر نیست.",
            )
        ],
    )

    role = models.CharField(
        max_length=10,
        choices=Role.choices,
    )

    first_name = models.CharField(
        max_length=50,
        blank=True,
    )

    last_name = models.CharField(
        max_length=50,
        blank=True,
    )

    birth_date = models.DateField(
        null=True,
        blank=True,
    )

    gender = models.CharField(
        max_length=10,
        choices=Gender.choices,
        null=True,
        blank=True,
    )

    is_phone_verified = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = "phone_number"
    REQUIRED_FIELDS = []

    class Meta:
        db_table = "accounts_user"
        indexes = [
            models.Index(fields=["phone_number"]),
            models.Index(fields=["role"]),
        ]

    def __str__(self):
        return f"{self.phone_number} ({self.get_role_display()})"

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()


class AdminProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="admin_profile",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "accounts_admin_profile"

    def __str__(self):
        return f"Admin: {self.user.phone_number}"


class DriverProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="driver_profile",
    )

    # امتیاز فعلی راننده از 0 تا 5.
    rating = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0.00,
    )

    national_id = models.CharField(
        max_length=20,
        unique=True,
        null=True,
        blank=True,
    )

    license_number = models.CharField(
        max_length=30,
        unique=True,
        null=True,
        blank=True,
    )

    vehicle_plate = models.CharField(
        max_length=20,
        unique=True,
        null=True,
        blank=True,
    )

    vehicle_model = models.CharField(
        max_length=100,
        blank=True,
    )

    vehicle_color = models.CharField(
        max_length=30,
        blank=True,
    )

    is_verified = models.BooleanField(default=False)
    is_active_driver = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "accounts_driver_profile"

    def __str__(self):
        return f"Driver: {self.user.phone_number}"


class PassengerProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="passenger_profile",
    )

    is_verified = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "accounts_passenger_profile"

    def __str__(self):
        return f"Passenger: {self.user.phone_number}"


class DriverApplication(models.Model):
    """
    درخواست تبدیل شدن Passenger به Driver.

    کاربر ابتدا به‌عنوان Passenger ثبت‌نام می‌کند.
    سپس در صورت تمایل درخواست Driver شدن می‌دهد.

    وضعیت درخواست:
        PENDING  -> در انتظار بررسی Admin
        APPROVED -> تأیید شده
        REJECTED -> رد شده

    تا زمانی که درخواست تأیید نشده باشد،
    کاربر همچنان Passenger باقی می‌ماند.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "در انتظار بررسی"
        APPROVED = "approved", "تأیید شده"
        REJECTED = "rejected", "رد شده"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="driver_application",
    )

    national_id = models.CharField(
        max_length=10,
    )

    license_number = models.CharField(
        max_length=50,
    )

    vehicle_plate = models.CharField(
        max_length=20,
    )

    vehicle_model = models.CharField(
        max_length=100,
    )

    vehicle_color = models.CharField(
        max_length=50,
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )

    rejection_reason = models.TextField(
        blank=True,
        null=True,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        db_table = "accounts_driver_application"

    def __str__(self):
        return f"Driver Application: {self.user.phone_number}"


class OTPCode(models.Model):
    """
    مدل نگهداری کدهای OTP.

    کد واقعی OTP در دیتابیس ذخیره نمی‌شود و فقط Hash آن نگهداری می‌شود.
    """

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    phone_number = models.CharField(
        max_length=20,
        db_index=True,
    )

    code_hash = models.CharField(
        max_length=128,
    )

    expires_at = models.DateTimeField()

    attempts = models.PositiveSmallIntegerField(
        default=0,
    )

    is_used = models.BooleanField(
        default=False,
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    class Meta:
        db_table = "accounts_otp_code"
        indexes = [
            models.Index(
                fields=["phone_number", "created_at"],
            ),
            models.Index(
                fields=["phone_number", "expires_at"],
            ),
        ]

    def __str__(self):
        return f"OTP: {self.phone_number}"
