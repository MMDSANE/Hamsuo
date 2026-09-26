"""
Matching Services
=================

Business Logic مربوط به Matching.

در معماری Hamsuo:

    PassengerRequest
          ↓
    Active Auctions
          ↓
    Route Overlap
          ↓
    Compatibility Score
          ↓
    چند Match معتبر
          ↓
    AuctionOffer برای هر Match
          ↓
    Passenger تصمیم می‌گیرد:
        Accept / Reject

نکته مهم:

    Driver درصد تخفیف را تعیین می‌کند.
    Passenger هیچ قیمت جدیدی پیشنهاد نمی‌دهد.

هر PassengerRequest می‌تواند چند AuctionOffer داشته باشد.

نکته Realtime:
    _create_offer_if_compatible() تنها نقطه‌ای است که واقعاً یک
    AuctionOffer می‌سازد. هم find_matches() (وقتی مسافر خودش
    Request می‌زند) و هم create_offers_for_new_auction() (وقتی
    راننده‌ی جدیدی Auction می‌زند) از همین یک تابع استفاده می‌کنند
    تا هیچ‌وقت این دو مسیر از هم عقب نیفتند.
"""

from django.db import transaction

from core.exceptions import (
    BusinessLogicError,
    InvalidStateTransitionError,
)

from core.utils import haversine_meters

from apps.accounts.models import User
from apps.auction.models import AuctionOffer
from apps.auction.services import get_active_auctions
from apps.policy.services import get_matching_params

from .models import PassengerRequest


def _distance_point_to_segment_meters(
    point,
    seg_start,
    seg_end,
):
    """
    محاسبه تقریبی فاصله یک نقطه از مسیر Driver.

    در MVP مسیر Driver به صورت خط مستقیم بین Origin و Destination
    در نظر گرفته می‌شود.
    """

    dist_to_start = haversine_meters(
        point,
        seg_start,
    )

    dist_to_end = haversine_meters(
        point,
        seg_end,
    )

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
    بررسی سازگاری مسیر Passenger و Driver.

    قوانین فعلی MVP:

        1. مبدأ Passenger باید به مسیر Driver نزدیک باشد.
        2. مقصد Passenger باید به مقصد Driver نزدیک باشد.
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

    params = params or get_matching_params()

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
    محاسبه Compatibility Score.

    وزن‌ها:

        Origin      → 40٪
        Destination → 60٪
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

    params = params or get_matching_params()

    origin_score = max(
        0.0,
        1 - (
            origin_distance
            / params.max_origin_distance_meters
        ),
    )

    destination_score = max(
        0.0,
        1 - (
            destination_distance
            / params.max_destination_distance_meters
        ),
    )

    final_score = (
        origin_score * params.origin_weight
        + destination_score * params.destination_weight
    )

    return round(
        final_score,
        3,
    )


def _create_offer_if_compatible(passenger_request, auction, params):
    """
    اگر مسیر Passenger و این Auction سازگار باشند و AuctionOffer ای
    قبلاً برای همین جفت (auction, passenger_request) ساخته نشده
    باشد، یک AuctionOffer جدید می‌سازد.

    اگر Offer تازه ساخته شود و وضعیت PassengerRequest هنوز PENDING
    یا NO_MATCH باشد، به MATCHED تغییر می‌کند.

    این تنها نقطه‌ای است که AuctionOffer ساخته می‌شود — هم توسط
    find_matches (مسافر → همه Auctionهای فعال) و هم توسط
    create_offers_for_new_auction (یک Auction تازه → همه مسافرهای
    در جریان) صدا زده می‌شود، تا این دو مسیر هیچ‌وقت از هم جدا نیفتند.

    خروجی: AuctionOffer تازه، یا None (سازگار نبود یا از قبل بود).
    """

    intent = auction.driver_intent

    if not route_overlap(passenger_request, intent, params):
        return None

    score = compatibility_score(passenger_request, intent, params)

    if score < params.min_acceptable_score:
        return None

    existing = AuctionOffer.objects.filter(
        auction=auction,
        passenger_request=passenger_request,
    ).first()

    if existing is not None:
        return None

    offer = AuctionOffer.objects.create(
        auction=auction,
        passenger=passenger_request.passenger,
        passenger_request=passenger_request,
        compatibility_score=score,
        status=AuctionOffer.Status.PENDING,
    )

    if passenger_request.status in (
        PassengerRequest.Status.PENDING,
        PassengerRequest.Status.NO_MATCH,
    ):
        passenger_request.status = PassengerRequest.Status.MATCHED
        passenger_request.save(
            update_fields=["status", "updated_at"]
        )

    return offer


def create_passenger_request(
    passenger,
    origin_point,
    destination_point,
) -> PassengerRequest:
    """
    ایجاد PassengerRequest جدید.

    نکته:

    MATCHED دیگر به معنی Trip فعال نیست.
    بنابراین وجود Requestهای MATCHED مانع ایجاد Request جدید نیست.

    تنها ACCEPTED به معنی این است که Passenger یک Match را
    پذیرفته و وارد جریان Trip شده است.
    """

    if passenger.role != User.Role.PASSENGER:
        raise BusinessLogicError(
            "فقط کاربران با نقش passenger می‌توانند درخواست ثبت کنند."
        )

    has_accepted_request = PassengerRequest.objects.filter(
        passenger=passenger,
        status=PassengerRequest.Status.ACCEPTED,
    ).exists()

    if has_accepted_request:
        raise BusinessLogicError(
            "شما در حال حاضر یک سفر پذیرفته‌شده دارید."
        )

    return PassengerRequest.objects.create(
        passenger=passenger,
        origin_point=origin_point,
        destination_point=destination_point,
        status=PassengerRequest.Status.PENDING,
    )


@transaction.atomic
def find_matches(
    passenger_request: PassengerRequest,
) -> PassengerRequest:
    """
    پیدا کردن تمام Auctionهای سازگار با PassengerRequest.

    برای هر Auction معتبر یک AuctionOffer ساخته می‌شود (از طریق
    _create_offer_if_compatible، که خودش idempotent است).

    نتیجه:

        PassengerRequest
            ├── AuctionOffer 1
            ├── AuctionOffer 2
            └── ...
    """

    if passenger_request.status not in [
        PassengerRequest.Status.PENDING,
        PassengerRequest.Status.MATCHED,
        PassengerRequest.Status.NO_MATCH,
    ]:
        raise InvalidStateTransitionError(
            f"درخواست در وضعیت «{passenger_request.status}» "
            "قابل Matching نیست."
        )

    active_auctions = get_active_auctions()
    params = get_matching_params()

    for auction in active_auctions:
        _create_offer_if_compatible(passenger_request, auction, params)

    if passenger_request.auction_offers.exists():
        if passenger_request.status != PassengerRequest.Status.MATCHED:
            passenger_request.status = PassengerRequest.Status.MATCHED
            passenger_request.save(
                update_fields=[
                    "status",
                    "updated_at",
                ]
            )
    elif passenger_request.status == PassengerRequest.Status.PENDING:
        passenger_request.status = PassengerRequest.Status.NO_MATCH
        passenger_request.save(
            update_fields=[
                "status",
                "updated_at",
            ]
        )

    return passenger_request


@transaction.atomic
def create_offers_for_new_auction(auction, params=None):
    """
    ساخت AuctionOffer واقعی برای همه PassengerRequestهای در جریان
    (PENDING / MATCHED / NO_MATCH) که مسیرشان با این Auction تازه
    سازگار است.

    چرا لازم است:
    بدون این تابع، find_matches فقط وقتی صدا زده می‌شود که خودِ
    Passenger درخواست بزند. یعنی وقتی یک راننده‌ی جدید بعداً
    Auction می‌سازد، مسافرهایی که از قبل منتظرند (چه هنوز هیچ Match
    نداشته باشند، چه از قبل حداقل یک پیشنهاد دیگر داشته باشند) هرگز
    این Auction تازه را نمی‌بینند — این همان چیزی است که باید
    Realtime باشد (دقیقاً مثل اسنپ/تپسی).

    این تابع از apps.auction.services (به‌صورت Deferred Import، برای
    جلوگیری از Import چرخه‌ای) صدا زده می‌شود.

    خروجی: لیست AuctionOffer های تازه ساخته‌شده (برای Notify کردن).
    """

    params = params or get_matching_params()

    eligible_requests = PassengerRequest.objects.filter(
        status__in=[
            PassengerRequest.Status.PENDING,
            PassengerRequest.Status.MATCHED,
            PassengerRequest.Status.NO_MATCH,
        ]
    )

    created_offers = []

    for passenger_request in eligible_requests:
        offer = _create_offer_if_compatible(
            passenger_request, auction, params
        )

        if offer is not None:
            created_offers.append(offer)

    return created_offers


def cancel_request(
    passenger_request: PassengerRequest,
) -> PassengerRequest:
    """
    لغو کامل PassengerRequest توسط Passenger.

    Reject کردن یک AuctionOffer با لغو کل Request متفاوت است.
    """

    if passenger_request.status in [
        PassengerRequest.Status.ACCEPTED,
        PassengerRequest.Status.CANCELLED,
    ]:
        raise InvalidStateTransitionError(
            f"درخواست در وضعیت «{passenger_request.status}» "
            "قابل لغو نیست."
        )

    passenger_request.status = PassengerRequest.Status.CANCELLED

    passenger_request.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    return passenger_request
