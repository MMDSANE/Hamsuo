# core/utils.py

"""
Utility Functions
=================
توابع کمکی مشترک بین اپ‌های مختلف Hamsuo.
"""

from math import radians, sin, cos, sqrt, atan2


def haversine_meters(point1, point2) -> float:
    """
    محاسبه فاصله واقعی بین دو نقطه جغرافیایی (بر حسب متر)
    با استفاده از فرمول Haversine.

    ورودی‌ها باید Point از django.contrib.gis.geos باشند
    (point.x = longitude, point.y = latitude).

    این تابع مستقل از دیتابیس است، پس در محاسبات سریع پایتونی
    (بدون نیاز به Query) قابل استفاده است.
    """
    R = 6371000  # شعاع میانگین زمین بر حسب متر

    lat1, lon1 = radians(point1.y), radians(point1.x)
    lat2, lon2 = radians(point2.y), radians(point2.x)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    c = 2 * atan2(sqrt(a), sqrt(1 - a))

    return R * c