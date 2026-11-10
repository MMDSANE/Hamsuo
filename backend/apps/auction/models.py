import uuid

from django.conf import settings
from django.db import models

from apps.intent.models import DriverIntent


class Auction(models.Model):
    """
    نماینده یک پیشنهاد سفر که از روی DriverIntent فعال ساخته می‌شود.

    راننده درصد تخفیف را تعیین می‌کند و Auction برای مسافران واجد شرایط
    نمایش داده می‌شود. مسافر فقط می‌تواند این پیشنهاد را قبول یا رد کند.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACTIVE = "active", "Active"
        EXPIRED = "expired", "Expired"
        CLOSED = "closed", "Closed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    driver_intent = models.OneToOneField(
        DriverIntent,
        on_delete=models.CASCADE,
        related_name="auction",
    )

    discount_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
    )

    # پارامترهای Policy
    time_window = models.ForeignKey(
        "policy.TimeWindow",
        on_delete=models.PROTECT,
        related_name="auctions",
        null=True,
        blank=True,
    )

    region_rule = models.ForeignKey(
        "policy.RegionRule",
        on_delete=models.PROTECT,
        related_name="auctions",
        null=True,
        blank=True,
    )

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
    )

    activated_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    # --- پذیرش چندمسافره ---
    # ظرفیت سفر؛ در لحظه‌ی اولین پذیرش از Policy خوانده و اینجا ثبت می‌شود
    # تا تغییر تنظیمات ادمین وسط سفر چیزی را خراب نکند. ۱ = تک‌مسافره.
    passenger_capacity = models.PositiveSmallIntegerField(default=1)

    # پایان پنجره‌ی پذیرش مسافران اضافی (ساعت معتبر سمت سرور).
    # null = پنجره‌ای وجود ندارد/ندارد. این فیلد با expires_at (انقضای
    # معمول حراج) و started_at سفر یکی نیست.
    additional_passengers_until = models.DateTimeField(null=True, blank=True)

    # مدت پنجره‌ی انتظار (ثانیه)؛ در لحظه‌ی اولین پذیرش از تنظیمات مدیریتی
    # خوانده و اینجا ثبت می‌شود تا تغییر تنظیمات روی حراج جاری اثر نگذارد.
    # با ورود هر مسافر جدید، پنجره دوباره به همین اندازه شروع می‌شود.
    additional_passenger_window_seconds = models.PositiveIntegerField(default=0)

    # تعداد مسافری که «خود راننده» هنگام ثبت حراج انتخاب کرده است
    # (۱ = همسفر نمی‌خواهد، ۲ و بیشتر = تا سقف تنظیم ادمین).
    # null = حراج قدیمی/بدون انتخاب؛ ظرفیت همان سقف ادمین است.
    driver_max_passengers = models.PositiveSmallIntegerField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "auction_auction"
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["expires_at"]),
            models.Index(fields=["additional_passengers_until"]),
        ]

    def __str__(self):
        return f"Auction({self.driver_intent_id}) - {self.status}"


class AuctionOffer(models.Model):
    """
    ثبت تصمیم یک Passenger درباره یک Auction.

    راننده قبلاً تخفیف را در Auction تعیین کرده است.
    Passenger فقط می‌تواند پیشنهاد را قبول یا رد کند.

    هر Passenger برای هر Auction فقط یک تصمیم می‌تواند ثبت کند.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        REJECTED = "rejected", "Rejected"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    auction = models.ForeignKey(
        Auction,
        on_delete=models.CASCADE,
        related_name="offers",
    )

    passenger = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="auction_offers",
        limit_choices_to={"role": "passenger"},
    )

    passenger_request = models.ForeignKey(
        "matching.PassengerRequest",
        on_delete=models.PROTECT,
        related_name="auction_offers",
        null=True,
        blank=True,
    )

    compatibility_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
    )

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "auction_offer"
        indexes = [
            models.Index(fields=["status"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["auction", "passenger_request"],
                name="unique_offer_per_request",
            )
        ]

    def __str__(self):
        return f"PassengerDecision({self.passenger_id} -> {self.auction_id}) - {self.status}"


class DailyQuota(models.Model):
    """
    سهمیه روزانه Auction برای هر راننده.
    """

    driver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="daily_quotas",
        limit_choices_to={"role": "driver"},
    )

    date = models.DateField()

    max_auctions = models.PositiveSmallIntegerField(default=1)

    used_auctions = models.PositiveSmallIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "auction_daily_quota"
        constraints = [
            models.UniqueConstraint(
                fields=["driver", "date"],
                name="unique_quota_per_driver_per_day",
            )
        ]

    @property
    def remaining(self):
        return max(self.max_auctions - self.used_auctions, 0)

    def __str__(self):
        return (
            f"Quota({self.driver_id}, {self.date}) "
            f"{self.used_auctions}/{self.max_auctions}"
        )