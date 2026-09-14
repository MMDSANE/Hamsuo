# matching/models.py

"""
Matching Models
===============

طبق طراحی اولیه README، اپ matching قرار بود بدون Model باشد،
اما طبق سناریوی واقعی محصول (مسافر باید بتواند درخواست بدهد،
سیستم آن را بررسی کند، و نتیجه Match به او پیشنهاد شود)،
نیاز به نگهداری وضعیت درخواست مسافر داریم.

بنابراین PassengerRequest اینجا اضافه شده است — این تنها مدل
این اپ است و مسئولیت آن صرفاً نگهداری درخواست مسافر و نتیجه
Match است؛ منطق محاسبه (compatibility_score, route_overlap)
همچنان در services.py باقی می‌ماند، نه در مدل.
"""

import uuid
from django.conf import settings
from django.contrib.gis.db import models as gis_models
from django.db import models


class PassengerRequest(models.Model):
    """
    درخواست سفر یک مسافر — شبیه یک درخواست عادی اسنپ.
    این درخواست پس از ثبت، در سیستم Matching بررسی می‌شود تا
    ببیند آیا با یک DriverIntent فعال سازگار است یا نه.
    """

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"        # تازه ثبت شده، هنوز بررسی نشده
        MATCHED = "matched", "Matched"          # یک راننده سازگار پیدا شد و پیشنهاد داده شد
        ACCEPTED = "accepted", "Accepted"       # مسافر پیشنهاد را قبول کرد
        REJECTED = "rejected", "Rejected"       # مسافر پیشنهاد را رد کرد
        NO_MATCH = "no_match", "No Match"       # هیچ راننده سازگاری پیدا نشد
        CANCELLED = "cancelled", "Cancelled"    # مسافر خودش درخواست را لغو کرد

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    passenger = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="passenger_requests",
        limit_choices_to={"role": "passenger"},
    )

    origin_point = gis_models.PointField(geography=True)
    destination_point = gis_models.PointField(geography=True)

    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING
    )

    # راننده‌ای که به‌عنوان بهترین گزینه پیشنهاد شده (در صورت وجود)
    matched_intent = models.ForeignKey(
        "intent.DriverIntent",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="matched_passenger_requests",
    )

    # امتیاز سازگاری محاسبه‌شده در لحظه Match (برای لاگ و بررسی بعدی)
    compatibility_score = models.FloatField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "matching_passenger_request"
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["passenger", "status"]),
        ]
        ordering = ["-created_at"]

    def __str__(self):
        return f"PassengerRequest({self.passenger_id}) - {self.status}"