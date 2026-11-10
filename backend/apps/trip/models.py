import uuid
from django.conf import settings
from django.contrib.gis.db import models as gis_models
from django.db import models

from apps.auction.models import Auction


class Trip(models.Model):
    """
    نمایندهٔ یک سفر واقعی — می‌تواند از یک Auction بیاید (سفر Hamsuo)
    یا بدون Auction باشد (auction=null) برای سناریوهای دیگر.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ONGOING = "ongoing", "Ongoing"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    auction = models.OneToOneField(
        Auction,
        on_delete=models.SET_NULL,
        related_name="trip",
        null=True,
        blank=True,
    )
    driver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="trips_as_driver",
        limit_choices_to={"role": "driver"},
    )

    route_polyline = gis_models.LineStringField(geography=True, null=True, blank=True)

    # مبلغ کل سفر (تومان) = مجموع TripPassenger.fare مسافران فعال.
    # با ورود/خروج هر مسافر در Backend بازمحاسبه می‌شود؛ هرگز بین مسافران
    # تقسیم نمی‌شود. مبلغ هر مسافر در TripPassenger.fare نگه‌داری می‌شود.
    final_fare = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )

    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING
    )

    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "trip_trip"
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["driver", "status"]),
        ]

    def __str__(self):
        return f"Trip({self.id}) - {self.status}"


class TripPassenger(models.Model):
    """
    رابطه چند-به-چند بین Trip و مسافران — یک Trip می‌تواند چند مسافر داشته باشد
    (سناریوی هم‌مسیری چند نفر با یک راننده).
    """

    class Status(models.TextChoices):
        BOOKED = "booked", "Booked"
        PICKED_UP = "picked_up", "Picked Up"
        DROPPED_OFF = "dropped_off", "Dropped Off"
        CANCELLED = "cancelled", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    trip = models.ForeignKey(
        Trip, on_delete=models.CASCADE, related_name="trip_passengers"
    )
    passenger = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="trips_as_passenger",
        limit_choices_to={"role": "passenger"},
    )
    auction_offer = models.OneToOneField(
        "auction.AuctionOffer",
        on_delete=models.SET_NULL,
        related_name="trip_passenger",
        null=True,
        blank=True,
    )

    pickup_point = gis_models.PointField(geography=True, null=True, blank=True)
    dropoff_point = gis_models.PointField(geography=True, null=True, blank=True)

    # مبلغ قابل پرداخت همین مسافر (تومان)؛ در لحظه‌ی پیوستن ثبت می‌شود
    # (Snapshot) تا تغییر بعدی Policy روی سفر جاری اثر نگذارد.
    fare = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    # ترتیب سوار شدن (۱، ۲، ...) و زمان واقعی سوار شدن؛ فقط Backend تعیین می‌کند.
    pickup_order = models.PositiveSmallIntegerField(null=True, blank=True)
    picked_up_at = models.DateTimeField(null=True, blank=True)

    status = models.CharField(
        max_length=15, choices=Status.choices, default=Status.BOOKED
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "trip_trip_passenger"
        indexes = [
            models.Index(fields=["status"]),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["trip", "passenger"], name="unique_passenger_per_trip"
            )
        ]

    def __str__(self):
        return f"TripPassenger({self.passenger_id} on Trip {self.trip_id})"