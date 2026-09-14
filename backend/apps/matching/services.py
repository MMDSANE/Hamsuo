# matching/services.py

"""
Matching Services
=================

منطق اصلی تطبیق مسیر مسافر با مسیر رانندگان فعال.
هیچ Business Logic نباید در View یا Model قرار بگیرد.

دو فاکتور اصلی برای سازگاری:
    1. route_overlap()        → آیا مسیرها هم‌جهت و هم‌پوشان هستند؟
    2. compatibility_score()  → عدد نهایی سازگاری (0 تا 1)

نکته حیاتی درباره‌ی منطق Reverse Ride-Hailing:
    برخلاف اسنپ عادی، اینجا این مسافر نیست که "نزدیک‌ترین راننده" را پیدا می‌کند؛
    بلکه این مسیر مسافر است که باید با مسیر از پیش قفل‌شده‌ی راننده هم‌خوان باشد.
    یعنی معیار اصلی این است که:
        - مبدأ مسافر نزدیک به (مبدأ یا مسیر) راننده باشد
        - مقصد مسافر نزدیک به مقصد راننده باشد
        - این باعث نمی‌شود راننده مسیرش را عوض کند (چون مقصدش قفل است)
"""

from django.utils import timezone

from core.exceptions import BusinessLogicError, InvalidStateTransitionError
from core.utils import haversine_meters
from apps.accounts.models import User
from apps.intent.models import DriverIntent

from .models import PassengerRequest


# ---------------------------------------------------------------------------
# ثابت‌های تنظیمات Matching
# طبق اصل README، این‌ها باید در آینده از اپ policy خوانده شوند.
# فعلاً موقتاً اینجا Hardcode شده‌اند.
# ---------------------------------------------------------------------------
MAX_ORIGIN_DISTANCE_METERS = 5000       # حداکثر فاصله مجاز مبدأ مسافر تا مسیر راننده
MAX_DESTINATION_DISTANCE_METERS = 5000  # حداکثر فاصله مجاز مقصد مسافر تا مقصد راننده
MIN_ACCEPTABLE_SCORE = 0.5              # حداقل امتیاز قابل قبول برای پیشنهاد Match


def _distance_point_to_segment_meters(point, seg_start, seg_end):
    """
    محاسبه‌ی تقریبی فاصله یک نقطه تا نزدیک‌ترین نقطه روی خط مستقیم
    بین seg_start و seg_end (خط مسیر راننده).

    این یک تقریب ساده و کافی برای MVP است (نه محاسبه‌ی دقیق Geodesic روی
    نقشه واقعی خیابان‌ها؛ برای آن باید از یک سرویس Routing مثل Mapbox
    Directions API استفاده شود که در فازهای بعدی اضافه خواهد شد).

    فعلاً فاصله‌ی نقطه تا نزدیک‌ترین نقطه از دو سر مسیر را برمی‌گردانیم؛
    این ساده‌ترین و امن‌ترین تقریب برای جلوگیری از پیچیدگی زودهنگام است.
    """
    dist_to_start = haversine_meters(point, seg_start)
    dist_to_end = haversine_meters(point, seg_end)
    return min(dist_to_start, dist_to_end)


def route_overlap(passenger_request: PassengerRequest, driver_intent: DriverIntent) -> bool:
    """
    بررسی می‌کند آیا مسیر مسافر با مسیر راننده هم‌جهت و هم‌پوشان است یا نه.

    شرط هم‌پوشانی (نسخه ساده MVP):
        - مبدأ مسافر باید در محدوده‌ی مجاز نسبت به مسیر راننده باشد
          (نزدیک به origin یا destination راننده)
        - مقصد مسافر باید در محدوده‌ی مجاز نسبت به مقصد راننده باشد
          (چون مقصد راننده قفل شده و تغییر نمی‌کند)

    خروجی: True اگر هم‌پوشانی برقرار باشد، در غیر این صورت False.
    """
    origin_distance = _distance_point_to_segment_meters(
        passenger_request.origin_point,
        driver_intent.origin_point,
        driver_intent.destination_point,
    )

    destination_distance = haversine_meters(
        passenger_request.destination_point,
        driver_intent.destination_point,
    )

    return (
        origin_distance <= MAX_ORIGIN_DISTANCE_METERS
        and destination_distance <= MAX_DESTINATION_DISTANCE_METERS
    )


def compatibility_score(passenger_request: PassengerRequest, driver_intent: DriverIntent) -> float:
    """
    محاسبه‌ی امتیاز سازگاری بین یک درخواست مسافر و یک Intent راننده.

    خروجی عددی بین 0 و 1 است:
        1.0  → کاملاً سازگار (فاصله‌ها نزدیک به صفر)
        0.0  → کاملاً ناسازگار (فاصله‌ها در مرز حداکثر مجاز یا بیشتر)

    فرمول (نسخه ساده MVP، قابل ارتقا به الگوریتم پیچیده‌تر یا ML در آینده):
        امتیاز مبدأ = 1 - (فاصله مبدأ / حداکثر مجاز مبدأ)
        امتیاز مقصد = 1 - (فاصله مقصد / حداکثر مجاز مقصد)
        امتیاز نهایی = میانگین وزنی این دو (مقصد اهمیت بیشتری دارد،
                       چون مقصد راننده قفل است و نباید عوض شود)
    """
    origin_distance = _distance_point_to_segment_meters(
        passenger_request.origin_point,
        driver_intent.origin_point,
        driver_intent.destination_point,
    )
    destination_distance = haversine_meters(
        passenger_request.destination_point,
        driver_intent.destination_point,
    )

    # اگر از حد مجاز بیشتر باشد، امتیاز صفر در نظر گرفته می‌شود
    origin_score = max(0.0, 1 - (origin_distance / MAX_ORIGIN_DISTANCE_METERS))
    destination_score = max(0.0, 1 - (destination_distance / MAX_DESTINATION_DISTANCE_METERS))

    # وزن‌دهی: مقصد ۶۰٪ اهمیت، مبدأ ۴۰٪ اهمیت
    final_score = (origin_score * 0.4) + (destination_score * 0.6)

    return round(final_score, 3)


def create_passenger_request(passenger, origin_point, destination_point) -> PassengerRequest:
    """
    ثبت درخواست جدید مسافر (شبیه ثبت درخواست عادی اسنپ).

    این تابع فقط رکورد را می‌سازد؛ پیدا کردن راننده سازگار در
    تابع جداگانه find_best_match انجام می‌شود تا مسئولیت‌ها
    از هم جدا بمانند.
    """
    if passenger.role != User.Role.PASSENGER:
        raise BusinessLogicError("فقط کاربران با نقش passenger می‌توانند درخواست ثبت کنند.")

    return PassengerRequest.objects.create(
        passenger=passenger,
        origin_point=origin_point,
        destination_point=destination_point,
        status=PassengerRequest.Status.PENDING,
    )


def find_best_match(passenger_request: PassengerRequest) -> PassengerRequest:
    """
    جست‌وجو در بین تمام DriverIntentهای ACTIVE برای پیدا کردن
    بهترین گزینه‌ی سازگار با درخواست مسافر.

    الگوریتم:
        ۱. تمام Intentهای ACTIVE را واکشی کن
        ۲. برای هرکدام route_overlap را بررسی کن (فیلتر سریع اولیه)
        ۳. برای آن‌هایی که Overlap دارند، compatibility_score را حساب کن
        ۴. بالاترین امتیاز را انتخاب کن (اگر از حداقل قابل قبول بیشتر بود)

    توجه: این نسخه MVP همه‌ی Intentهای فعال را در پایتون بررسی می‌کند
    که برای تعداد کم رکورد مشکلی ندارد؛ در آینده باید فیلتر جغرافیایی
    اولیه (GEOSEARCH در Redis یا PostGIS distance_lte) قبل از این حلقه
    اضافه شود تا در مقیاس بزرگ کارآمد بماند.
    """
    if passenger_request.status != PassengerRequest.Status.PENDING:
        raise InvalidStateTransitionError(
            f"درخواست در وضعیت «{passenger_request.status}» قابل بررسی مجدد نیست."
        )

    active_intents = DriverIntent.objects.filter(status=DriverIntent.Status.ACTIVE)

    best_intent = None
    best_score = 0.0

    for intent in active_intents:
        if not route_overlap(passenger_request, intent):
            continue

        score = compatibility_score(passenger_request, intent)

        if score > best_score:
            best_score = score
            best_intent = intent

    if best_intent is not None and best_score >= MIN_ACCEPTABLE_SCORE:
        passenger_request.matched_intent = best_intent
        passenger_request.compatibility_score = best_score
        passenger_request.status = PassengerRequest.Status.MATCHED
    else:
        passenger_request.status = PassengerRequest.Status.NO_MATCH

    passenger_request.save(
        update_fields=["matched_intent", "compatibility_score", "status", "updated_at"]
    )

    return passenger_request


def accept_match(passenger_request: PassengerRequest) -> PassengerRequest:
    """
    مسافر پیشنهاد Match را قبول می‌کند.

    این تابع فقط وضعیت را تغییر می‌دهد؛ ساخت Trip واقعی و لغو
    درخواست اسنپ عادی (که خارج از این سیستم اتفاق می‌افتد) جزو
    مسئولیت این تابع نیست — آن باید در فاز trip انجام شود.
    """
    if passenger_request.status != PassengerRequest.Status.MATCHED:
        raise InvalidStateTransitionError(
            f"درخواست در وضعیت «{passenger_request.status}» قابل تایید نیست. "
            f"فقط درخواست‌های MATCHED قابل تایید هستند."
        )

    passenger_request.status = PassengerRequest.Status.ACCEPTED
    passenger_request.save(update_fields=["status", "updated_at"])

    return passenger_request


def reject_match(passenger_request: PassengerRequest) -> PassengerRequest:
    """
    مسافر پیشنهاد Match را رد می‌کند.

    توجه: این تابع Intent راننده را تغییر نمی‌دهد — راننده همچنان
    ACTIVE باقی می‌ماند و می‌تواند به مسافر دیگری Match شود.
    """
    if passenger_request.status != PassengerRequest.Status.MATCHED:
        raise InvalidStateTransitionError(
            f"درخواست در وضعیت «{passenger_request.status}» قابل رد شدن نیست."
        )

    passenger_request.status = PassengerRequest.Status.REJECTED
    passenger_request.save(update_fields=["status", "updated_at"])

    return passenger_request


def cancel_request(passenger_request: PassengerRequest) -> PassengerRequest:
    """
    مسافر خودش درخواست را لغو می‌کند (قبل از Match یا حتی بعد از آن).
    """
    if passenger_request.status in [
        PassengerRequest.Status.ACCEPTED,
        PassengerRequest.Status.CANCELLED,
    ]:
        raise InvalidStateTransitionError(
            f"درخواست در وضعیت «{passenger_request.status}» قابل لغو نیست."
        )

    passenger_request.status = PassengerRequest.Status.CANCELLED
    passenger_request.save(update_fields=["status", "updated_at"])

    return passenger_request