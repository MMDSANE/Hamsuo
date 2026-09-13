import uuid
from django.conf import settings
from django.db import models

from apps.intent.models import DriverIntent


class Auction(models.Model):
    """
    نمایندهٔ یک فرصت سفر که از روی DriverIntent فعال (Locked/Eligible) ساخته می‌شود
    و در اختیار مسافران واجد شرایط قرار می‌گیرد.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACTIVE = "active", "Active"
        EXPIRED = "expired", "Expired"
        CLOSED = "closed", "Closed"  # وقتی مسافر انتخاب شد و Trip ساخته شد

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    driver_intent = models.OneToOneField(
        DriverIntent, on_delete=models.CASCADE, related_name="auction"
    )

    discount_percent = models.DecimalField(max_digits=5, decimal_places=2)

    # پارامترهای Policy — Hardcode نمی‌شوند، از app policy خوانده می‌شوند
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
        max_length=10, choices=Status.choices, default=Status.PENDING
    )

    activated_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "auction_auction"
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["expires_at"]),
        ]

    def __str__(self):
        return f"Auction({self.driver_intent_id}) - {self.status}"


class AuctionOffer(models.Model):
    """
    ثبت انتخاب یک مسافر روی یک Auction فعال.
    چند مسافر می‌توانند برای یک Auction Offer ثبت کنند (تا زمانی که ظرفیت پر شود)،
    اما وضعیت نهایی هرکدام مستقل مشخص می‌شود.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        REJECTED = "rejected", "Rejected"
        CANCELLED = "cancelled", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    auction = models.ForeignKey(
        Auction, on_delete=models.CASCADE, related_name="offers"
    )
    passenger = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="auction_offers",
        limit_choices_to={"role": "passenger"},
    )

    compatibility_score = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True
    )
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING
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
                fields=["auction", "passenger"], name="unique_offer_per_passenger"
            )
        ]

    def __str__(self):
        return f"Offer({self.passenger_id} -> {self.auction_id}) - {self.status}"


class DailyQuota(models.Model):
    """
    سهمیه روزانه Auction برای هر راننده — طبق Celery task `reset_daily_quota`
    که هر نیمه‌شب این رکورد را ریست می‌کند.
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
                fields=["driver", "date"], name="unique_quota_per_driver_per_day"
            )
        ]

    @property
    def remaining(self):
        return max(self.max_auctions - self.used_auctions, 0)

    def __str__(self):
        return f"Quota({self.driver_id}, {self.date}) {self.used_auctions}/{self.max_auctions}"