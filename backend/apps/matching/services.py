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
"""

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

    # فقط زمانی جلوی Request جدید را می‌گیریم که Passenger
    # واقعاً یک Request پذیرفته‌شده داشته باشد.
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


def find_matches(
    passenger_request: PassengerRequest,
) -> PassengerRequest:
    """
    پیدا کردن تمام Auctionهای سازگار با PassengerRequest.

    برخلاف نسخه قبلی، فقط بهترین Auction انتخاب نمی‌شود.

    برای هر Auction معتبر یک AuctionOffer ساخته می‌شود.

    نتیجه:

        PassengerRequest
            ├── AuctionOffer 1
            ├── AuctionOffer 2
            ├── AuctionOffer 3
            └── ...

    Matchهای قبلی دوباره ساخته نمی‌شوند.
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

    created_offers = []

    for auction in active_auctions:

        intent = auction.driver_intent

        if not route_overlap(
            passenger_request,
            intent,
            params,
        ):
            continue

        score = compatibility_score(
            passenger_request,
            intent,
            params,
        )

        if score < params.min_acceptable_score:
            continue

        # اگر قبلاً برای همین Passenger و Auction Offer وجود دارد،
        # دوباره ساخته نمی‌شود.
        offer = AuctionOffer.objects.filter(
            auction=auction,
            passenger=passenger_request.passenger,
            passenger_request=passenger_request,
        ).first()

        if offer is not None:
            continue

        offer = AuctionOffer.objects.create(
            auction=auction,
            passenger=passenger_request.passenger,
            passenger_request=passenger_request,
            compatibility_score=score,
            status=AuctionOffer.Status.PENDING,
        )

        created_offers.append(offer)

    # اگر حداقل یک Match وجود داشته باشد،
    # Request در وضعیت MATCHED قرار می‌گیرد.
    if passenger_request.auction_offers.exists():
        if passenger_request.status != PassengerRequest.Status.MATCHED:
            passenger_request.status = PassengerRequest.Status.MATCHED
            passenger_request.save(
                update_fields=[
                    "status",
                    "updated_at",
                ]
            )

    # اگر هیچ Matchای وجود نداشته باشد،
    # Request به NO_MATCH می‌رود.
    elif passenger_request.status == PassengerRequest.Status.PENDING:
        passenger_request.status = PassengerRequest.Status.NO_MATCH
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
