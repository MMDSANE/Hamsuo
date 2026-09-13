import uuid
from django.db import models


class TimeWindow(models.Model):
    name = models.CharField(max_length=100)
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "policy_time_window"

    def __str__(self):
        return f"{self.name} ({self.start_time}-{self.end_time})"


class RegionRule(models.Model):
    name = models.CharField(max_length=100)
    max_discount_percent = models.DecimalField(max_digits=5, decimal_places=2)
    boundary = models.JSONField(null=True, blank=True)  # GeoJSON polygon، در صورت نیاز به دقت بیشتر بعداً به GIS PolygonField ارتقا می‌یابد
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "policy_region_rule"

    def __str__(self):
        return self.name


class DiscountCap(models.Model):
    name = models.CharField(max_length=100)
    max_percent = models.DecimalField(max_digits=5, decimal_places=2)
    is_active = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "policy_discount_cap"

    def __str__(self):
        return f"{self.name} ({self.max_percent}%)"