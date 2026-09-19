from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from .defaults import SETTING_SPECS
from .geo import validate_boundary


class PolicySetting(models.Model):
    """
    مقدارهای عددی قابل تنظیم توسط مدیر سیستم
    (حداقل امتیاز راننده، سهمیه روزانه، آستانه‌های Matching و ...).

    کلیدها در defaults.py تعریف شده‌اند. اگر برای یک کلید رکورد فعالی
    وجود نداشته باشد، مقدار پیش‌فرض همان فایل استفاده می‌شود.
    """

    key = models.CharField(
        max_length=64,
        unique=True,
        choices=[(key, spec.label) for key, spec in SETTING_SPECS.items()],
    )
    value = models.DecimalField(max_digits=12, decimal_places=4)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "policy_setting"

    def clean(self):
        spec = SETTING_SPECS.get(self.key)

        if spec is None or self.value is None:
            return

        try:
            value = Decimal(str(self.value))
        except InvalidOperation:
            raise ValidationError({"value": "مقدار عددی معتبر نیست."})

        if spec.integer and value != value.to_integral_value():
            raise ValidationError({"value": "این مقدار باید عدد صحیح باشد."})

        if spec.min_value is not None and value < spec.min_value:
            raise ValidationError(
                {"value": f"حداقل مقدار مجاز {spec.min_value} است."}
            )

        if spec.max_value is not None and value > spec.max_value:
            raise ValidationError(
                {"value": f"حداکثر مقدار مجاز {spec.max_value} است."}
            )

    def __str__(self):
        return f"{self.key} = {self.value}"


class RegionRule(models.Model):
    """
    قانون یک منطقه جغرافیایی.

    FREE    → محدودیت منطقه‌ای ندارد (فقط قوانین سراسری).
    LIMITED → سقف تخفیف این منطقه (max_discount_percent) اعمال می‌شود.
    BLOCKED → ثبت حراج در این منطقه ممنوع است.

    محدودیت‌های ساعتی همین منطقه با TimeWindowهای متصل به آن تعریف می‌شوند
    (مثلاً منطقه شلوغ فقط ساعت ۷ تا ۹ ممنوع).
    """

    class Status(models.TextChoices):
        FREE = "free", "Free"
        LIMITED = "limited", "Limited"
        BLOCKED = "blocked", "Blocked"

    name = models.CharField(max_length=100)
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.FREE,
    )
    max_discount_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("100"))],
        help_text="فقط برای وضعیت LIMITED استفاده می‌شود.",
    )
    boundary = models.JSONField(
        null=True,
        blank=True,
        validators=[validate_boundary],
        help_text="GeoJSON از نوع Polygon یا MultiPolygon با مختصات [lng, lat].",
    )  # در صورت نیاز به دقت بیشتر بعداً به GIS PolygonField ارتقا می‌یابد
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "policy_region_rule"

    def clean(self):
        if self.status == self.Status.LIMITED and self.max_discount_percent is None:
            raise ValidationError(
                {"max_discount_percent": "برای وضعیت LIMITED باید سقف تخفیف مشخص شود."}
            )

    def __str__(self):
        return self.name


class TimeWindow(models.Model):
    """
    بازه زمانی روزانه.

    BLOCKED → در این بازه ثبت حراج ممنوع است.
    ALLOWED → اگر دست‌کم یک بازه ALLOWED فعال وجود داشته باشد،
              حراج فقط داخل یکی از بازه‌های ALLOWED مجاز است.
    BLOCKED همیشه بر ALLOWED غلبه دارد.

    region_rule خالی  → قانون سراسری.
    region_rule پر    → فقط برای همان منطقه اعمال می‌شود.

    بازه می‌تواند از نیمه‌شب رد شود (مثلاً 22:00 تا 02:00).
    """

    class RuleType(models.TextChoices):
        ALLOWED = "allowed", "Allowed"
        BLOCKED = "blocked", "Blocked"

    name = models.CharField(max_length=100)
    rule_type = models.CharField(
        max_length=10,
        choices=RuleType.choices,
        default=RuleType.BLOCKED,
    )
    start_time = models.TimeField()
    end_time = models.TimeField()
    days_of_week = models.JSONField(
        default=list,
        blank=True,
        help_text=(
            "لیست روزهای هفته؛ خالی یعنی همه روزها. "
            "0=Monday ... 5=Saturday, 6=Sunday. "
            "برای بازه‌ای که از نیمه‌شب رد می‌شود، روز شروع بازه ملاک است."
        ),
    )
    region_rule = models.ForeignKey(
        RegionRule,
        on_delete=models.CASCADE,
        related_name="time_windows",
        null=True,
        blank=True,
    )
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "policy_time_window"

    def clean(self):
        if self.start_time is not None and self.start_time == self.end_time:
            raise ValidationError(
                {"end_time": "زمان شروع و پایان نباید یکسان باشد."}
            )

        days = self.days_of_week

        if days in (None, ""):
            return

        if not isinstance(days, list) or any(
            isinstance(day, bool) or not isinstance(day, int) or not 0 <= day <= 6
            for day in days
        ):
            raise ValidationError(
                {"days_of_week": "باید لیستی از اعداد ۰ تا ۶ باشد."}
            )

    def __str__(self):
        return f"{self.name} ({self.start_time}-{self.end_time})"


class DiscountCap(models.Model):
    """
    سقف تخفیف سراسری.

    اگر چند سقف فعال وجود داشته باشد، کمترین مقدار اعمال می‌شود.
    سقف منطقه‌ای در RegionRule تعریف می‌شود و سقف نهایی
    کمترین مقدار بین این دو است.
    """

    name = models.CharField(max_length=100)
    max_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01")), MaxValueValidator(Decimal("100"))],
    )
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "policy_discount_cap"

    def __str__(self):
        return f"{self.name} ({self.max_percent}%)"
