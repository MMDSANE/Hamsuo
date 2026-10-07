"""
خروجی CSV سفرها برای ادمین.

- UTF-8 با BOM تا اکسل فارسی را درست نشان دهد.
- استریم و batch؛ کل نتیجه در حافظه نمی‌ماند.
- محافظ CSV-injection.
- شماره‌ها به شکل ="..." تا اکسل صفر ابتدایی را نخورد.
"""

import csv

from django.http import StreamingHttpResponse
from django.utils import timezone

MAX_EXPORT_ROWS = 50_000
BATCH_SIZE = 1000

STATUS_FA = {
    "pending": "در انتظار شروع",
    "ongoing": "در حال انجام",
    "completed": "تکمیل‌شده",
    "cancelled": "لغو شده",
}

HEADERS = [
    "شناسه سفر",
    "وضعیت",
    "شماره راننده",
    "نام راننده",
    "پلاک",
    "تعداد مسافر",
    "شماره مسافران",
    "تخفیف (٪)",
    "کرایه نهایی (تومان)",
    "وضعیت حراج",
    "تعداد پیشنهاد",
    "پیشنهاد پذیرفته‌شده",
    "تاریخ ثبت",
    "شروع سفر",
    "پایان سفر",
]


class _Echo:
    def write(self, value):
        return value


def _is_number(s):
    try:
        float(s)
        return True
    except ValueError:
        return False


def _safe(value):
    """جلوگیری از اجرای فرمول در اکسل."""
    if value is None:
        return ""
    s = str(value)
    if s and (
        s[0] in ("=", "@", "\t", "\r")
        or (s[0] in "+-" and not _is_number(s))
    ):
        return "'" + s
    return s


def _phone(value):
    return f'="{value}"' if value else ""


def _dt(value):
    if not value:
        return ""
    return timezone.localtime(value).strftime("%Y-%m-%d %H:%M")


def _num(value):
    if value is None:
        return ""
    return str(int(round(float(value))))


def _row(t):
    driver = t.driver
    profile = getattr(driver, "driver_profile", None)
    auction = t.auction
    passengers = [tp.passenger for tp in t.trip_passengers.all()]

    return [
        str(t.id),
        STATUS_FA.get(t.status, t.status),
        _phone(driver.phone_number),
        _safe(driver.full_name),
        _safe(getattr(profile, "vehicle_plate", "") or ""),
        t.passenger_count,
        " | ".join(p.phone_number for p in passengers),
        _num(auction.discount_percent) if auction else "",
        _num(t.final_fare),
        _safe(auction.status) if auction else "",
        t.offer_count if auction else "",
        t.accepted_offer_count if auction else "",
        _dt(t.created_at),
        _dt(t.started_at),
        _dt(t.ended_at),
    ]


def _iter_csv(queryset, total):
    writer = csv.writer(_Echo())

    yield "\ufeff"
    yield writer.writerow(HEADERS)

    for start in range(0, total, BATCH_SIZE):
        for trip in queryset[start:start + BATCH_SIZE]:
            yield writer.writerow(_row(trip))


def build_trips_csv_response(queryset, total):
    stamp = timezone.localtime().strftime("%Y%m%d-%H%M")
    response = StreamingHttpResponse(
        _iter_csv(queryset, total),
        content_type="text/csv; charset=utf-8",
    )
    response["Content-Disposition"] = (
        f'attachment; filename="hamsuo-trips-{stamp}.csv"'
    )
    response["Cache-Control"] = "no-store"
    return response