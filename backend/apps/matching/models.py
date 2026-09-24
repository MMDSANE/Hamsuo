"""
Matching Models
===============

مدل‌های مربوط به درخواست Passenger و نتیجه Matching.

در معماری Hamsuo:

    PassengerRequest
          ↓
    Active Auction
          ↓
    Auction.driver_intent
          ↓
    Passenger تصمیم می‌گیرد:
        ACCEPT / REJECT

Matching فقط نتیجه‌ی پیدا کردن Auction مناسب را نگهداری می‌کند.
منطق Matching داخل services.py قرار دارد.
"""

import uuid

from django.conf import settings
from django.contrib.gis.db import models as gis_models
from django.db import models


class PassengerRequest(models.Model):
    """
    درخواست سفر یک Passenger.

    وضعیت‌ها:

        PENDING
            درخواست تازه ایجاد شده و هنوز Matching نشده است.

        MATCHED
            یک Auction مناسب پیدا شده و به این درخواست متصل شده است.

        ACCEPTED
            Passenger Auction را پذیرفته است.

        REJECTED
            Passenger Auction را رد کرده است.

        NO_MATCH
            هیچ Auction مناسبی پیدا نشده است.

        CANCELLED
            Passenger درخواست خود را لغو کرده است.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        MATCHED = "matched", "Matched"
        ACCEPTED = "accepted", "Accepted"
        COMPLETED = "completed", "Completed"
        REJECTED = "rejected", "Rejected"
        NO_MATCH = "no_match", "No Match"
        CANCELLED = "cancelled", "Cancelled"

    # شناسه یکتای درخواست
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    # Passenger صاحب درخواست
    passenger = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="passenger_requests",
        limit_choices_to={"role": "passenger"},
    )

    # مبدأ سفر Passenger
    origin_point = gis_models.PointField(
        geography=True,
    )

    # مقصد سفر Passenger
    destination_point = gis_models.PointField(
        geography=True,
    )

    # وضعیت فعلی درخواست
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
    )

    # Auction انتخاب‌شده توسط Matching
    #
    # این رابطه نشان می‌دهد PassengerRequest با کدام
    # Auction فعال Match شده است.
    matched_auction = models.ForeignKey(
        "auction.Auction",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="matched_passenger_requests",
    )

    # امتیاز سازگاری مسیر در زمان Matching
    compatibility_score = models.FloatField(
        null=True,
        blank=True,
    )

    # زمان ایجاد درخواست
    created_at = models.DateTimeField(
        auto_now_add=True,
    )

    # آخرین زمان تغییر درخواست
    updated_at = models.DateTimeField(
        auto_now=True,
    )

    class Meta:
        db_table = "matching_passenger_request"

        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["passenger", "status"]),
        ]

        ordering = ["-created_at"]

    def __str__(self):
        return f"PassengerRequest({self.passenger_id}) - {self.status}"