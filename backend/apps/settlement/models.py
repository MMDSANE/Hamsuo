"""
Settlement Models
=================

مسئول محاسبه کرایه، اعمال تخفیف Auction و مدیریت Refund.

مدل‌ها همان‌هایی هستند که کاربر تعریف کرده؛ فقط `clean()` برای
Validation اضافه شده (طبق الگوی apps/policy).
"""

import uuid
from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.trip.models import Trip


class Payment(models.Model):
    class Method(models.TextChoices):
        WALLET = "wallet", "Wallet"
        CARD = "card", "Card"
        CASH = "cash", "Cash"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        PAID = "paid", "Paid"
        FAILED = "failed", "Failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    trip = models.ForeignKey(Trip, on_delete=models.PROTECT, related_name="payments")
    passenger = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="payments",
        null=True,
        blank=True,
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    method = models.CharField(max_length=10, choices=Method.choices)
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
    )

    authority = models.CharField(
        max_length=64,
        unique=True,
        null=True,
        blank=True,
    )

    ref_id = models.CharField(
        max_length=64,
        null=True,
        blank=True,
    )

    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "settlement_payment"
        indexes = [models.Index(fields=["status"])]
        constraints = [
            models.UniqueConstraint(
                fields=["trip", "passenger"],
                condition=models.Q(status="paid"),
                name="uniq_paid_payment_per_trip_passenger",
            )
        ]

    def clean(self):
        if self.status == self.Status.PAID and self.paid_at is None:
            raise ValidationError(
                {"paid_at": "برای پرداخت PAID باید paid_at ثبت شود."}
            )

    def __str__(self):
        return f"Payment({self.trip_id}) {self.amount} - {self.status}"


class RefundPolicy(models.Model):
    """
    قواعد Refund — پارامترهایی مثل درصد و بازه زمانی، طبق اصل
    'Policy نباید Hardcode شود'.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100)
    max_refund_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("100"))],
    )
    valid_hours_after_trip = models.PositiveSmallIntegerField(default=24)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "settlement_refund_policy"

    def __str__(self):
        return self.name


class Settlement(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SETTLED = "settled", "Settled"
        REFUNDED = "refunded", "Refunded"
        PARTIALLY_REFUNDED = "partially_refunded", "Partially Refunded"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    trip = models.ForeignKey(
        Trip, on_delete=models.PROTECT, related_name="settlements"
    )
    passenger = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="settlements",
        null=True,
        blank=True,
    )
    payment = models.ForeignKey(
        Payment, on_delete=models.SET_NULL, related_name="settlements", null=True, blank=True
    )
    refund_policy = models.ForeignKey(
        RefundPolicy, on_delete=models.SET_NULL, related_name="settlements", null=True, blank=True
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0"))],
    )
    refund_amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(Decimal("0"))],
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "settlement_settlement"
        indexes = [models.Index(fields=["status"])]
        constraints = [
            models.UniqueConstraint(
                fields=["trip", "passenger"],
                name="uniq_settlement_per_trip_passenger",
            )
        ]

    def clean(self):
        if self.refund_amount and self.amount and self.refund_amount > self.amount:
            raise ValidationError(
                {"refund_amount": "مبلغ Refund نمی‌تواند از مبلغ کل بیشتر باشد."}
            )

    def __str__(self):
        return f"Settlement(Trip {self.trip_id}) - {self.status}"
