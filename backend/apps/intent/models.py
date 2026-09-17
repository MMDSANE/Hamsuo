import uuid
from django.conf import settings
from django.contrib.gis.db import models as gis_models
from django.db import models


class DriverIntent(models.Model):
    """
    ثبت Intent راننده — نقطه شروع زنجیره اصلی Hamsuo:
    Driver Intent → Destination Lock → Eligibility → Auction
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        LOCKED = "locked", "Locked"
        ACTIVE = "active", "Active"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    driver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="driver_intents",
        limit_choices_to={"role": "driver"},
    )

    origin_point = gis_models.PointField(geography=True)
    destination_point = gis_models.PointField(geography=True)

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
    )
    locked_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "intent_driver_intent"
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["driver", "status"]),
        ]

    def __str__(self):
        return f"Intent({self.driver_id}) - {self.status}"


class LockedDestination(models.Model):
    """
    ثبت رسمی قفل‌شدن مقصد یک DriverIntent.
    پس از ایجاد، destination_point مرتبط نباید به‌صورت عادی تغییر کند —
    این محدودیت باید هم در Application Layer و هم در Database Layer اعمال شود.
    """

    driver_intent = models.OneToOneField(
        DriverIntent, on_delete=models.CASCADE, related_name="locked_destination"
    )
    locked_point = gis_models.PointField(geography=True)
    locked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "intent_locked_destination"

    def __str__(self):
        return f"LockedDestination for Intent {self.driver_intent_id}"
