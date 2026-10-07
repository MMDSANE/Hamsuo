"""
خروجی CSV کاربران برای ادمین.
UTF-8 با BOM (اکسل فارسی)، استریم و batch، محافظ CSV-injection.
کد ملی و شماره گواهینامه عمداً در خروجی نیست (اطلاعات حساس).
"""

import csv

from django.http import StreamingHttpResponse
from django.utils import timezone

MAX_EXPORT_ROWS = 50_000
BATCH_SIZE = 1000

ROLE_FA = {"driver": "راننده", "passenger": "مسافر", "admin": "مدیر سیستم"}
GENDER_FA = {"male": "مرد", "female": "زن"}

HEADERS = [
    "شناسه کاربر",
    "شماره همراه",
    "نام",
    "نام خانوادگی",
    "نقش",
    "جنسیت",
    "تاریخ تولد",
    "تأیید شماره",
    "وضعیت حساب",
    "تاریخ عضویت",
    "پلاک",
    "مدل خودرو",
    "رنگ خودرو",
    "تأیید مدارک راننده",
    "راننده فعال",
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


def _yn(value):
    return "بله" if value else "خیر"


def _row(u):
    p = getattr(u, "driver_profile", None)  # برای غیرراننده None

    return [
        str(u.id),
        _phone(u.phone_number),
        _safe(u.first_name),
        _safe(u.last_name),
        ROLE_FA.get(u.role, u.role),
        GENDER_FA.get(u.gender, "") if u.gender else "",
        u.birth_date.isoformat() if u.birth_date else "",
        _yn(u.is_phone_verified),
        "فعال" if u.is_active else "غیرفعال",
        _dt(u.created_at),
        _safe(p.vehicle_plate) if p else "",
        _safe(p.vehicle_model) if p else "",
        _safe(p.vehicle_color) if p else "",
        _yn(p.is_verified) if p else "",
        _yn(p.is_active_driver) if p else "",
    ]


def _iter_csv(queryset, total):
    writer = csv.writer(_Echo())

    yield "\ufeff"
    yield writer.writerow(HEADERS)

    for start in range(0, total, BATCH_SIZE):
        for user in queryset[start:start + BATCH_SIZE]:
            yield writer.writerow(_row(user))


def build_users_csv_response(queryset, total):
    stamp = timezone.localtime().strftime("%Y%m%d-%H%M")
    response = StreamingHttpResponse(
        _iter_csv(queryset, total),
        content_type="text/csv; charset=utf-8",
    )
    response["Content-Disposition"] = (
        f'attachment; filename="hamsuo-users-{stamp}.csv"'
    )
    response["Cache-Control"] = "no-store"
    return response