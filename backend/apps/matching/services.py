"""
Matching Services
=================

این فایل مسئول تمام Business Logic مربوط به Matching است.

در معماری Hamsuo:

    PassengerRequest
          ↓
    get_active_auctions()
          ↓
    Active Auction
          ↓
    auction.driver_intent
          ↓
    route_overlap()
          ↓
    compatibility_score()
          ↓
    بهترین Auction
          ↓
    Passenger تصمیم می‌گیرد:
        Accept / Reject

نکته مهم:

    Driver درصد تخفیف را تعیین می‌کند.
    Passenger هیچ قیمت جدیدی پیشنهاد نمی‌دهد.

Matching فقط بهترین Auction را برای PassengerRequest پیدا می‌کند.

ثبت تصمیم نهایی Passenger درباره Auction
در Auction Service انجام می‌شود.
"""

from core.exceptions import (
    BusinessLogicError,
    InvalidStateTransitionError,
)

from core.utils import haversine_meters

from apps.accounts.models import User
from apps.auction.services import get_active_auctions
from apps.policy.services import get_matching_params

from .models import PassengerRequest

# ---------------------------------------------------------------------------
# پارامترهای Matching
# ---------------------------------------------------------------------------
# آستانه‌های فاصله، حداقل امتیاز و وزن‌ها از اپ policy خوانده می‌شوند
# (get_matching_params) و یک‌بار برای هر درخواست در find_best_match گرفته می‌شوند.
# ---------------------------------------------------------------------------


def _distance_point_to_segment_meters(
        point,
        seg_start,
        seg_end,
):
    """
    محاسبه تقریبی فاصله یک نقطه از مسیر Driver.

    در MVP مسیر Driver به صورت خط مستقیم بین Origin و Destination
    در نظر گرفته می‌شود.

    در مراحل بعدی می‌توان این منطق را با Routing واقعی
    یا محاسبات دقیق‌تر PostGIS جایگزین کرد.
    """

    # فاصله نقطه تا مبدأ Driver
    dist_to_start = haversine_meters(
        point,
        seg_start,
    )

    # فاصله نقطه تا مقصد Driver
    dist_to_end = haversine_meters(
        point,
        seg_end,
    )

    # در نسخه MVP نزدیک‌ترین سر مسیر را به عنوان
    # فاصله تقریبی از مسیر در نظر می‌گیریم.
    return min(
        dist_to_start,
        dist_to_end,
    )


def route_overlap(
        passenger_request: PassengerRequest,
        driver_intent,
        params=None,
) -> bool:
    """
    بررسی می‌کند آیا مسیر Passenger با مسیر Driver سازگار است یا خیر.

    قوانین فعلی MVP:

        1. مبدأ Passenger باید به مسیر Driver نزدیک باشد.
        2. مقصد Passenger باید به مقصد Driver نزدیک باشد.
    """

    # فاصله مبدأ Passenger تا مسیر Driver
    origin_distance = _distance_point_to_segment_meters(
        passenger_request.origin_point,
        driver_intent.origin_point,
        driver_intent.destination_point,
    )

    # فاصله مقصد Passenger تا مقصد Driver
    destination_distance = haversine_meters(
        passenger_request.destination_point,
        driver_intent.destination_point,
    )

    params = params or get_matching_params()

    # هر دو شرط باید برقرار باشند.
    return (
            origin_distance <= params.max_origin_distance_meters
            and destination_distance <= params.max_destination_distance_meters
    )


def compatibility_score(
        passenger_request: PassengerRequest,
        driver_intent,
        params=None,
) -> float:
    """
    محاسبه امتیاز سازگاری مسیر Passenger و Driver.

    خروجی بین 0 و 1 است.

    وزن‌ها:

        Origin      → 40٪
        Destination → 60٪
    """

    # فاصله مبدأ Passenger از مسیر Driver
    origin_distance = _distance_point_to_segment_meters(
        passenger_request.origin_point,
        driver_intent.origin_point,
        driver_intent.destination_point,
    )

    # فاصله مقصد Passenger تا مقصد Driver
    destination_distance = haversine_meters(
        passenger_request.destination_point,
        driver_intent.destination_point,
    )

    params = params or get_matching_params()

    # تبدیل فاصله Origin به امتیاز
    origin_score = max(
        0.0,
        1 - (
                origin_distance
                / params.max_origin_distance_meters
        ),
    )

    # تبدیل فاصله Destination به امتیاز
    destination_score = max(
        0.0,
        1 - (
                destination_distance
                / params.max_destination_distance_meters
        ),
    )

    # مقصد اهمیت بیشتری دارد.
    final_score = (
            origin_score * params.origin_weight
            + destination_score * params.destination_weight
    )

    # نگه داشتن سه رقم اعشار
    return round(
        final_score,
        3,
    )


def create_passenger_request(
        passenger,
        origin_point,
        destination_point,
) -> PassengerRequest:
    """
    ایجاد PassengerRequest جدید.

    هر Passenger در هر لحظه فقط می‌تواند یک Request
    در جریان داشته باشد.

    وضعیت‌های PENDING / MATCHED / ACCEPTED
    به معنی وجود یک Request فعال هستند.

    Matching در find_best_match() انجام می‌شود.
    """

    # فقط Passenger می‌تواند PassengerRequest ایجاد کند.
    if passenger.role != User.Role.PASSENGER:
        raise BusinessLogicError(
            "فقط کاربران با نقش passenger می‌توانند درخواست ثبت کنند."
        )

    # بررسی می‌کنیم Passenger از قبل Request در جریان دارد یا نه.
    has_active_request = PassengerRequest.objects.filter(
        passenger=passenger,
        status__in=[
            PassengerRequest.Status.PENDING,
            PassengerRequest.Status.MATCHED,
            PassengerRequest.Status.ACCEPTED,
        ],
    ).exists()

    # جلوگیری از ایجاد چند Request همزمان.
    if has_active_request:
        raise BusinessLogicError(
            "شما در حال حاضر یک درخواست فعال دارید. "
            "لطفاً تا تعیین وضغیت درخواست فعلی صبر کنید."
        )

    # ایجاد Request جدید در وضعیت PENDING.
    return PassengerRequest.objects.create(
        passenger=passenger,
        origin_point=origin_point,
        destination_point=destination_point,
        status=PassengerRequest.Status.PENDING,
    )


def find_best_match(
        passenger_request: PassengerRequest,
) -> PassengerRequest:
    """
    پیدا کردن بهترین Auction فعال برای PassengerRequest.

    جریان:

        PassengerRequest
              ↓
        Active Auctions
              ↓
        Route Overlap
              ↓
        Compatibility Score
              ↓
        Best Auction
              ↓
        Passenger تصمیم می‌گیرد

    این تابع فقط Matching را انجام می‌دهد.

    هیچ AuctionOfferای ایجاد نمی‌کند و هیچ Accept/Rejectای
    ثبت نمی‌کند.
    """

    # فقط درخواست‌های PENDING می‌توانند وارد Matching شوند.
    if passenger_request.status != PassengerRequest.Status.PENDING:
        raise InvalidStateTransitionError(
            f"درخواست در وضعیت «{passenger_request.status}» "
            "قابل بررسی مجدد نیست."
        )

    # دریافت Auctionهای فعال از Auction Service
    active_auctions = get_active_auctions()

    # پارامترهای Matching یک‌بار از Policy خوانده می‌شوند.
    params = get_matching_params()

    # در ابتدا هیچ Auctionای انتخاب نشده است.
    best_auction = None

    # بهترین امتیاز فعلاً صفر است.
    best_score = 0.0

    # بررسی تمام Auctionهای فعال
    for auction in active_auctions:

        # مسیر Driver از DriverIntent مربوط به Auction گرفته می‌شود.
        intent = auction.driver_intent

        # مرحله اول: بررسی هم‌پوشانی مسیر
        if not route_overlap(
                passenger_request,
                intent,
                params,
        ):
            continue

        # مرحله دوم: محاسبه Compatibility Score
        score = compatibility_score(
            passenger_request,
            intent,
            params,
        )

        # مرحله سوم: انتخاب بهترین Auction
        if score > best_score:
            best_score = score
            best_auction = auction

    # اگر Auction مناسب پیدا شد
    if (
            best_auction is not None
            and best_score >= params.min_acceptable_score
    ):
        # ثبت بهترین Auction روی PassengerRequest
        passenger_request.matched_auction = best_auction

        # ذخیره امتیاز Matching
        passenger_request.compatibility_score = best_score

        # تغییر وضعیت به MATCHED
        passenger_request.status = PassengerRequest.Status.MATCHED

        # ذخیره نتیجه Matching
        passenger_request.save(
            update_fields=[
                "matched_auction",
                "compatibility_score",
                "status",
                "updated_at",
            ]
        )

    # اگر Auction مناسبی پیدا نشد
    else:
        # تغییر وضعیت به NO_MATCH
        passenger_request.status = PassengerRequest.Status.NO_MATCH

        # ذخیره نتیجه
        passenger_request.save(
            update_fields=[
                "status",
                "updated_at",
            ]
        )

    return passenger_request


def cancel_request(
        passenger_request: PassengerRequest,
) -> PassengerRequest:
    """
    لغو PassengerRequest توسط Passenger.

    درخواست‌های ACCEPTED و CANCELLED قابل لغو مجدد نیستند.

    نکته:

        لغو PassengerRequest با Accept/Reject Auction متفاوت است.
        تصمیم Auction در Auction Service مدیریت می‌شود.
    """

    # بررسی وضعیت‌های غیرقابل لغو
    if passenger_request.status in [
        PassengerRequest.Status.ACCEPTED,
        PassengerRequest.Status.CANCELLED,
    ]:
        raise InvalidStateTransitionError(
            f"درخواست در وضعیت «{passenger_request.status}» "
            "قابل لغو نیست."
        )

    # تغییر وضعیت به CANCELLED
    passenger_request.status = PassengerRequest.Status.CANCELLED

    # ذخیره تغییر
    passenger_request.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    return passenger_request
