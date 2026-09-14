# intent/services.py

"""
Intent Services
===============

این فایل تمام منطق Business Logic مربوط به DriverIntent را در بر می‌گیرد.
طبق اصل معماری Hamsuo، این منطق نباید در View یا Model قرار بگیرد؛
View فقط این توابع را صدا می‌زند.

زنجیره وضعیت (Status) یک Intent به این شکل است:

    PENDING → LOCKED → ACTIVE → COMPLETED

هر Intent باید دقیقاً همین مسیر را طی کند و امکان پرش یا برگشت به عقب وجود ندارد.
"""

from django.db import transaction
from django.utils import timezone
from django.contrib.gis.measure import D
from apps.accounts.models import User
from core.exceptions import (
    EligibilityError,
    InvalidStateTransitionError,
)
from core.utils import haversine_meters
from .models import DriverIntent, LockedDestination


# ---------------------------------------------------------------------------
# ثابت‌های مربوط به قوانین Eligibility
# طبق اصل امنیتی README: "پارامترها نباید Hardcode شوند و باید از policy خوانده شوند".
# فعلاً چون اپ policy هنوز منطق Runtime ندارد، این مقادیر به‌صورت موقت اینجا
# تعریف شده‌اند. وقتی policy تکمیل شد، این دو خط باید از آن‌جا خوانده شوند.
# ---------------------------------------------------------------------------
MIN_TRIP_DISTANCE_METERS = 500  # حداقل فاصله مجاز بین مبدأ و مقصد


def _get_active_statuses():
    """
    وضعیت‌هایی که یعنی راننده در حال حاضر یک Intent «در جریان» دارد.
    این تابع کمکی برای جلوگیری از تکرار کد در چند جای این فایل است.
    """
    return [
        DriverIntent.Status.PENDING,
        DriverIntent.Status.LOCKED,
        DriverIntent.Status.ACTIVE,
    ]


def create_driver_intent(driver, origin_point, destination_point):
    if driver.role != User.Role.DRIVER:
        raise EligibilityError("فقط کاربران با نقش راننده می‌توانند مسیر ثبت کنند.")

    # --- بررسی فاصله با استفاده از Distance واقعی GeoDjango ---
    # چون فیلدها geography=True هستند، متد distance() یک عدد بر حسب متر
    # برمی‌گرداند وقتی PointField هر دو geography باشند و از .distance()
    # روی QuerySet استفاده شود. برای مقایسه مستقیم بین دو Point در پایتون
    # (بدون Query)، از geopy یا محاسبه Haversine دستی استفاده می‌کنیم
    # تا وابسته به دیتابیس نباشیم:
    from math import radians, sin, cos, sqrt, atan2

    distance_meters = haversine_meters(origin_point, destination_point)

    if distance_meters < MIN_TRIP_DISTANCE_METERS:
        raise EligibilityError(
            "فاصله مبدأ تا مقصد بسیار کم است و قابل ثبت به‌عنوان Intent نیست."
        )

    has_active_intent = DriverIntent.objects.filter(
        driver=driver, status__in=_get_active_statuses()
    ).exists()

    if has_active_intent:
        raise EligibilityError(
            "شما در حال حاضر یک Intent فعال دارید و نمی‌توانید Intent جدید ثبت کنید."
        )

    return DriverIntent.objects.create(
        driver=driver,
        origin_point=origin_point,
        destination_point=destination_point,
        status=DriverIntent.Status.PENDING,
    )


@transaction.atomic
def lock_destination(intent: DriverIntent):
    """
    مرحله ۲: قفل کردن مقصد.

    این تابع باید Atomic باشد چون طبق اصل امنیتی README، مقصد قفل‌شده
    نباید هرگز در حالت میانی (نصفه‌کاره) باقی بماند؛ یا کل عملیات
    با موفقیت انجام می‌شود یا اصلاً هیچ تغییری اعمال نمی‌شود.

    select_for_update باعث می‌شود اگر دو Request همزمان برای یک Intent
    بیایند (مثلاً به دلیل Retry شبکه)، فقط یکی از آن‌ها موفق شود.
    """

    # --- قفل کردن ردیف در سطح دیتابیس برای جلوگیری از Race Condition ---
    intent = DriverIntent.objects.select_for_update().get(pk=intent.pk)

    # --- بررسی اینکه Intent در وضعیت درستی برای Lock شدن باشد ---
    if intent.status != DriverIntent.Status.PENDING:
        raise InvalidStateTransitionError(
            f"Intent در وضعیت «{intent.status}» قابل Lock شدن نیست. "
            f"فقط Intentهای PENDING قابل Lock هستند."
        )

    # --- بررسی اینکه قبلاً یک LockedDestination برای این Intent ساخته نشده باشد ---
    # (این حالت نباید عملاً رخ دهد چون status چک شد، اما به‌عنوان لایه ایمنی اضافه نگه داشته می‌شود)
    if hasattr(intent, "locked_destination"):
        raise InvalidStateTransitionError("این Intent قبلاً Lock شده است.")

    # --- ساخت رکورد رسمی Lock ---
    LockedDestination.objects.create(
        driver_intent=intent,
        locked_point=intent.destination_point,
    )

    # --- به‌روزرسانی وضعیت Intent ---
    intent.status = DriverIntent.Status.LOCKED
    intent.locked_at = timezone.now()
    intent.save(update_fields=["status", "locked_at", "updated_at"])

    return intent


def check_eligibility(intent: DriverIntent) -> bool:
    """
    مرحله ۳: بررسی واجد شرایط بودن یک Intent برای فعال شدن.

    این تابع فقط True/False برنمی‌گرداند؛ در صورت رد شدن شرایط،
    Exception پرتاب می‌کند تا دلیل رد شدن برای Caller (و در نتیجه Frontend) مشخص باشد.

    بررسی‌های فعلی (نسخه ساده، قابل توسعه در آینده):
        ۱. Intent باید در وضعیت LOCKED باشد.
        ۲. راننده باید is_phone_verified = True باشد
           (طبق accounts، بدون تایید شماره تلفن نباید وارد فاز Auction شود).

    نکته: در آینده وقتی اپ trust تکمیل شود، بررسی TrustScore هم
    باید به همین تابع اضافه شود تا تمام منطق Eligibility در یک‌جا متمرکز بماند.
    """

    # --- بررسی وضعیت فعلی Intent ---
    if intent.status != DriverIntent.Status.LOCKED:
        raise InvalidStateTransitionError(
            f"Intent در وضعیت «{intent.status}» قابل بررسی Eligibility نیست. "
            f"فقط Intentهای LOCKED قابل بررسی هستند."
        )

    # --- بررسی تایید شماره تلفن راننده ---
    if not intent.driver.is_phone_verified:
        raise EligibilityError(
            "شماره تلفن راننده تایید نشده است و Intent نمی‌تواند فعال شود."
        )

    # در صورت عبور از تمام شرط‌ها، راننده واجد شرایط شناخته می‌شود
    return True


@transaction.atomic
def activate_intent(intent: DriverIntent):
    """
    مرحله ۴: فعال‌سازی نهایی Intent پس از عبور موفق از check_eligibility.

    این تابع خودش check_eligibility را صدا می‌زند تا Caller مجبور نباشد
    ترتیب صدا زدن توابع را حفظ کند و امکان فراموش کردن این چک از بین برود.

    پس از فعال شدن، این Intent آماده ورود به فاز بعدی زنجیره
    (matching → auction) است.
    """

    intent = DriverIntent.objects.select_for_update().get(pk=intent.pk)

    # --- اجرای بررسی Eligibility ---
    # اگر شرایط برقرار نباشد، این تابع خودش Exception مناسب را پرتاب می‌کند
    check_eligibility(intent)

    # --- تغییر وضعیت به ACTIVE ---
    intent.status = DriverIntent.Status.ACTIVE
    intent.save(update_fields=["status", "updated_at"])

    return intent


@transaction.atomic
def complete_intent(intent: DriverIntent):
    """
    مرحله پایانی: علامت‌گذاری Intent به‌عنوان تکمیل‌شده.

    این تابع باید از اپ trip صدا زده شود، دقیقاً در لحظه‌ای که
    سفر مرتبط با این Intent به پایان می‌رسد (Trip.status = completed).
    این‌جا مسئولیت trip بررسی نمی‌شود؛ فقط فرض بر این است که
    Caller (یعنی سرویس trip) در زمان درست این تابع را صدا می‌زند.
    """

    intent = DriverIntent.objects.select_for_update().get(pk=intent.pk)

    if intent.status != DriverIntent.Status.ACTIVE:
        raise InvalidStateTransitionError(
            f"Intent در وضعیت «{intent.status}» قابل تکمیل شدن نیست. "
            f"فقط Intentهای ACTIVE قابل تکمیل هستند."
        )

    intent.status = DriverIntent.Status.COMPLETED
    intent.save(update_fields=["status", "updated_at"])

    return intent


def get_active_intent_for_driver(driver):
    """
    تابع کمکی: برگرداندن Intent فعال فعلی یک راننده (در صورت وجود).

    این تابع در Viewها برای نمایش «آیا این راننده الان Intent باز دارد؟»
    استفاده می‌شود، مثلاً در صفحه اصلی اپ راننده.

    اگر Intent فعالی وجود نداشته باشد، None برمی‌گردد
    (به‌جای پرتاب Exception، چون نبودِ Intent فعال یک خطا نیست).
    """
    return DriverIntent.objects.filter(
        driver=driver, status__in=_get_active_statuses()
    ).first()