import uuid
from django.conf import settings
from django.contrib.gis.db import models as gis_models
from django.db import models

from apps.trip.models import Trip


class LiveTrackingSession(models.Model):
    """
    نشست ردیابی زنده یک Trip — با GPS Ping به‌روزرسانی می‌شود
    و پرچم‌های انحراف مسیر را نگه می‌دارد (بررسی دقیق‌تر توسط Celery task
    `check_route_deviation` و anomaly.detect_route_deviation انجام می‌شود).
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    trip = models.OneToOneField(
        Trip, on_delete=models.CASCADE, related_name="live_tracking_session"
    )

    last_location = gis_models.PointField(geography=True, null=True, blank=True)
    last_ping_at = models.DateTimeField(null=True, blank=True)

    deviation_flags = models.JSONField(default=list, blank=True)

    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "safety_live_tracking_session"
        indexes = [
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return f"LiveTracking(Trip {self.trip_id})"


class SafetyAlert(models.Model):
    """
    هشدارهای امنیتی تولیدشده در طول سفر (انحراف مسیر، توقف طولانی، تأخیر و ...).
    از SOSEvent جدا است چون SafetyAlert می‌تواند خودکار (سیستمی) هم باشد،
    در حالی که SOS همیشه اقدام صریح کاربر است.
    """

    class AlertType(models.TextChoices):
        ROUTE_DEVIATION = "route_deviation", "Route Deviation"
        PROLONGED_STOP = "prolonged_stop", "Prolonged Stop"
        DELAY = "delay", "Delay"
        CONNECTION_LOST = "connection_lost", "Connection Lost"
        OTHER = "other", "Other"

    class Severity(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    trip = models.ForeignKey(
        Trip, on_delete=models.CASCADE, related_name="safety_alerts"
    )
    live_tracking_session = models.ForeignKey(
        LiveTrackingSession,
        on_delete=models.SET_NULL,
        related_name="alerts",
        null=True,
        blank=True,
    )

    alert_type = models.CharField(max_length=20, choices=AlertType.choices)
    severity = models.CharField(
        max_length=10, choices=Severity.choices, default=Severity.LOW
    )
    location = gis_models.PointField(geography=True, null=True, blank=True)
    description = models.TextField(blank=True)

    is_resolved = models.BooleanField(default=False)
    resolved_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "safety_alert"
        indexes = [
            models.Index(fields=["alert_type"]),
            models.Index(fields=["severity"]),
            models.Index(fields=["is_resolved"]),
        ]

    def __str__(self):
        return f"SafetyAlert({self.alert_type}) - Trip {self.trip_id}"


class SOSEvent(models.Model):
    """
    اقدام صریح SOS توسط راننده یا مسافر در طول سفر.
    """

    class TriggeredBy(models.TextChoices):
        DRIVER = "driver", "Driver"
        PASSENGER = "passenger", "Passenger"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        ACKNOWLEDGED = "acknowledged", "Acknowledged"
        RESOLVED = "resolved", "Resolved"
        FALSE_ALARM = "false_alarm", "False Alarm"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    trip = models.ForeignKey(Trip, on_delete=models.CASCADE, related_name="sos_events")
    triggered_by_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="sos_events",
    )
    triggered_by_role = models.CharField(max_length=10, choices=TriggeredBy.choices)

    location = gis_models.PointField(geography=True, null=True, blank=True)
    status = models.CharField(
        max_length=15, choices=Status.choices, default=Status.ACTIVE
    )
    note = models.TextField(blank=True)

    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "safety_sos_event"
        indexes = [
            models.Index(fields=["status"]),
        ]

    def __str__(self):
        return f"SOS({self.triggered_by_role}) - Trip {self.trip_id}"