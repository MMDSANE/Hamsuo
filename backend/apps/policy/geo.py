"""
Policy Geo Helpers
==================

ابزارهای ساده برای کار با boundary منطقه‌ها (GeoJSON در RegionRule.boundary).

در MVP بررسی «نقطه داخل منطقه» با الگوریتم Ray Casting انجام می‌شود
و به PostGIS وابسته نیست. اگر بعداً boundary به PolygonField ارتقا پیدا کند،
فقط همین فایل باید عوض شود.

فرمت‌های پشتیبانی‌شده: Polygon، MultiPolygon و Feature حاوی آن‌ها.
مختصات GeoJSON به شکل [longitude, latitude] است
(همان x و y در Pointهای GeoDjango).
"""

from django.core.exceptions import ValidationError


def _extract_geometry(boundary):
    if not isinstance(boundary, dict):
        return None

    if boundary.get("type") == "Feature":
        boundary = boundary.get("geometry")

        if not isinstance(boundary, dict):
            return None

    return boundary


def _polygons(boundary):
    """
    لیست Polygonهای یک boundary را برمی‌گرداند.
    هر Polygon لیستی از Ringهاست (اولی بیرونی، بقیه حفره).
    اگر فرمت پشتیبانی نشود None برمی‌گرداند.
    """

    geometry = _extract_geometry(boundary)

    if geometry is None:
        return None

    geometry_type = geometry.get("type")
    coordinates = geometry.get("coordinates")

    if not isinstance(coordinates, (list, tuple)) or not coordinates:
        return None

    if geometry_type == "Polygon":
        return [coordinates]

    if geometry_type == "MultiPolygon":
        return list(coordinates)

    return None


def validate_boundary(value):
    """
    Validator برای RegionRule.boundary.

    مقدارهای خالی توسط خود فیلد (null/blank) مدیریت می‌شوند.
    """

    polygons = _polygons(value)

    if not polygons:
        raise ValidationError(
            "boundary باید GeoJSON از نوع Polygon یا MultiPolygon باشد."
        )

    try:
        for polygon in polygons:
            if not polygon:
                raise ValueError

            for ring in polygon:
                if len(ring) < 4:
                    raise ValueError

                for position in ring:
                    float(position[0])
                    float(position[1])
    except (TypeError, ValueError, IndexError):
        raise ValidationError(
            "ساختار مختصات boundary معتبر نیست "
            "(هر Ring حداقل ۴ نقطه به شکل [lng, lat] لازم دارد)."
        )


def _ring_contains(ring, x, y) -> bool:
    inside = False
    j = len(ring) - 1

    for i in range(len(ring)):
        xi, yi = float(ring[i][0]), float(ring[i][1])
        xj, yj = float(ring[j][0]), float(ring[j][1])

        if (yi > y) != (yj > y):
            x_cross = (xj - xi) * (y - yi) / (yj - yi) + xi

            if x < x_cross:
                inside = not inside

        j = i

    return inside


def point_in_boundary(point, boundary) -> bool:
    """
    آیا نقطه (با ویژگی‌های x و y) داخل boundary است؟

    boundary نامعتبر یا خالی هیچ نقطه‌ای را شامل نمی‌شود.
    """

    polygons = _polygons(boundary)

    if not polygons:
        return False

    x, y = point.x, point.y

    try:
        for polygon in polygons:
            outer, *holes = polygon

            if _ring_contains(outer, x, y) and not any(
                _ring_contains(hole, x, y) for hole in holes
            ):
                return True
    except (TypeError, ValueError, IndexError):
        return False

    return False
