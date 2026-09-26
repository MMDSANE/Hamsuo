"""
Auction Services
================

Business Logic مربوط به Auction، تصمیم Passenger و DailyQuota.

جریان اصلی:

    DriverIntent (ACTIVE)
            ↓
    create_auction()
            ↓
    Auction (ACTIVE)
            ↓
    Passenger مشاهده Auction
            ↓
    Passenger قبول یا رد می‌کند
            ↓
    ACCEPTED → Auction CLOSED
    REJECTED → Auction همچنان ACTIVE

در این معماری:
- Driver درصد تخفیف را تعیین می‌کند.
- Passenger هیچ قیمتی پیشنهاد نمی‌دهد.
- Passenger فقط Auction را Accept یا Reject می‌کند.
"""

from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from core.exceptions import EligibilityError, InvalidStateTransitionError
from apps.intent.models import DriverIntent
from apps.matching.models import PassengerRequest
from apps.policy.services import (
    check_auction_allowed,
    get_daily_auction_quota,
    get_default_auction_duration_minutes,
)

from .models import Auction, AuctionOffer, DailyQuota
from realtime.services import notify_driver

# ---------------------------------------------------------------------------
# قوانین Auction
# ---------------------------------------------------------------------------
# سقف تخفیف، مدت Auction و سهمیه روزانه از اپ policy خوانده می‌شوند:
#   check_auction_allowed()            → سقف تخفیف + ساعت/منطقه
#   get_default_auction_duration_minutes()
#   get_daily_auction_quota()
# ---------------------------------------------------------------------------

def _find_compatible_pending_requests(driver_intent, params=None):
    """
    پیدا کردن PassengerRequestهای PENDING که با مسیر این driver_intent
    سازگارند — برای Push کردن Offer جدید یا حذف Offer (وقتی Auction
    بسته/منقضی می‌شود).

    Import داخل تابع است تا وابستگی چرخه‌ای بین auction و matching
    (که خودش از auction.get_active_auctions استفاده می‌کند) پیش نیاید.
    """

    from apps.matching.models import PassengerRequest
    from apps.matching.services import compatibility_score, route_overlap
    from apps.policy.services import get_matching_params

    params = params or get_matching_params()
    matches = []

    for request in PassengerRequest.objects.filter(
        status=PassengerRequest.Status.PENDING
    ):
        if not route_overlap(request, driver_intent, params):
            continue

        score = compatibility_score(request, driver_intent, params)

        if score >= params.min_acceptable_score:
            matches.append((request, score))

    return matches


def _broadcast_new_offer(auction):
    from realtime.services import notify_passenger
    from apps.settlement.services import calculate_fare

    final_price = calculate_fare(auction.driver_intent, auction.discount_percent)

    for request, score in _find_compatible_pending_requests(auction.driver_intent):
        notify_passenger(
            request.passenger_id,
            "offer.new",
            {
                "auction_id": str(auction.id),
                "compatibility_score": score,
                "final_price": str(final_price),
                "discount_percent": str(auction.discount_percent),
            },
        )


def _broadcast_offer_gone(auction):
    from realtime.services import notify_passenger

    for request, _score in _find_compatible_pending_requests(auction.driver_intent):
        notify_passenger(
            request.passenger_id,
            "offer.gone",
            {"auction_id": str(auction.id)},
        )

    # مسافری که قبلاً همین Auction رویش MATCHED شده بود (حتی اگر الان
    # دیگر PENDING نباشد) هم باید خبردار شود که پیشنهادش از دست رفته.
    from apps.matching.models import PassengerRequest

    matched_passenger_ids = PassengerRequest.objects.filter(
        matched_auction=auction,
        status=PassengerRequest.Status.MATCHED,
    ).values_list("passenger_id", flat=True)

    for passenger_id in matched_passenger_ids:
        notify_passenger(passenger_id, "offer.gone", {"auction_id": str(auction.id)})

def _get_or_create_daily_quota(driver) -> DailyQuota:
    """
    گرفتن یا ساخت سهمیه روز جاری راننده.
    """

    today = timezone.localdate()

    quota, _created = DailyQuota.objects.get_or_create(
        driver=driver,
        date=today,
        defaults={
            "max_auctions": get_daily_auction_quota(),
            "used_auctions": 0,
        },
    )

    return quota


def check_and_consume_daily_quota(driver) -> DailyQuota:
    with transaction.atomic():
        quota = (
            DailyQuota.objects
            .select_for_update()
            .filter(
                driver=driver,
                date=timezone.localdate(),
            )
            .first()
        )

        if quota is None:
            quota = _get_or_create_daily_quota(driver)

            quota = (
                DailyQuota.objects
                .select_for_update()
                .get(pk=quota.pk)
            )
        else:
            # Policy باید در لحظه بررسی شود.
            # اگر Admin سهمیه روزانه را تغییر داده باشد،
            # مقدار DailyQuota فعلی نیز باید با Policy هماهنگ شود.
            current_max_auctions = get_daily_auction_quota()

            if quota.max_auctions != current_max_auctions:
                quota.max_auctions = current_max_auctions

                quota.save(
                    update_fields=[
                        "max_auctions",
                        "updated_at",
                    ]
                )

        if quota.remaining <= 0:
            raise EligibilityError(
                "سهمیه روزانه Auction این راننده به پایان رسیده است."
            )

        quota.used_auctions += 1

        quota.save(
            update_fields=[
                "used_auctions",
                "updated_at",
            ]
        )

        return quota


@transaction.atomic
def create_auction(
        driver_intent: DriverIntent,
        discount_percent,
        duration_minutes=None,
) -> Auction:
    """
    ساخت Auction توسط Driver.

    Driver در این مرحله:
    - مسیر را قبلاً Lock کرده است.
    - درصد تخفیف را تعیین می‌کند.
    - مدت اعتبار Auction را تعیین می‌کند.

    Passenger در این مرحله هیچ دخالتی ندارد.
    """

    # Intent باید ACTIVE باشد.
    if driver_intent.status != DriverIntent.Status.ACTIVE:
        raise InvalidStateTransitionError(
            f"Intent در وضعیت «{driver_intent.status}» قابل تبدیل "
            f"به Auction نیست. فقط Intentهای ACTIVE مجاز هستند."
        )

    # هر Intent فقط یک Auction دارد.
    if hasattr(driver_intent, "auction"):
        raise InvalidStateTransitionError(
            "این Intent قبلاً یک Auction دارد."
        )

    # بررسی Policy: ساعت‌ها و منطقه‌های ممنوع + سقف تخفیف.
    # قبل از مصرف سهمیه انجام می‌شود تا درخواست ردشده سهمیه مصرف نکند.
    policy = check_auction_allowed(driver_intent)

    # بررسی سقف تخفیف.
    if discount_percent > policy.max_discount_percent:
        raise EligibilityError(
            f"تخفیف نمی‌تواند بیشتر از "
            f"{policy.max_discount_percent.normalize():f}٪ باشد."
        )

    # تخفیف باید مثبت باشد.
    if discount_percent <= 0:
        raise EligibilityError(
            "درصد تخفیف باید بزرگ‌تر از صفر باشد."
        )

    # مصرف سهمیه راننده.
    check_and_consume_daily_quota(
        driver_intent.driver
    )

    # اگر مدت مشخص نشده باشد، مقدار پیش‌فرض استفاده می‌شود.
    duration = (
        duration_minutes
        or get_default_auction_duration_minutes()
    )

    now = timezone.now()

    # ساخت Auction فعال.
    auction = Auction.objects.create(
        driver_intent=driver_intent,
        discount_percent=discount_percent,
        time_window=policy.time_window,
        region_rule=policy.region_rule,
        status=Auction.Status.ACTIVE,
        activated_at=now,
        expires_at=now + timedelta(minutes=duration),
    )

    # به همه مسافرهای منتظر که مسیرشان با این Auction تازه سازگار است،
    # بلافاصله Push می‌شود — دقیقاً همان «راننده‌های جدید هی نشان داده شوند».
    _broadcast_new_offer(auction)

    return auction


@transaction.atomic
def expire_auction(auction: Auction) -> Auction:
    """
    منقضی کردن یک Auction فعال.
    """

    auction = (
        Auction.objects
        .select_for_update()
        .get(pk=auction.pk)
    )

    if auction.status != Auction.Status.ACTIVE:
        raise InvalidStateTransitionError(
            f"Auction در وضعیت «{auction.status}» "
            "قابل انقضا نیست."
        )

    auction.status = Auction.Status.EXPIRED

    auction.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    notify_driver(
        auction.driver_intent.driver_id,
        "auction.expired",
        {"auction_id": str(auction.id)},
    )

    _broadcast_offer_gone(auction)

    return auction


def expire_due_auctions() -> int:
    """
    منقضی کردن تمام Auctionهایی که زمانشان تمام شده است.
    """

    now = timezone.now()

    due_auctions = list(
        Auction.objects
        .filter(
            status=Auction.Status.ACTIVE,
            expires_at__lte=now,
        )
        .select_related("driver_intent")
    )

    if not due_auctions:
        return 0

    Auction.objects.filter(
        id__in=[auction.id for auction in due_auctions]
    ).update(
        status=Auction.Status.EXPIRED,
        updated_at=now,
    )

    for auction in due_auctions:
        notify_driver(
            auction.driver_intent.driver_id,
            "auction.expired",
            {"auction_id": str(auction.id)},
        )
        _broadcast_offer_gone(auction)

    return len(due_auctions)



@transaction.atomic
def accept_auction(
        auction: Auction,
        passenger,
        compatibility_score=None,
) -> AuctionOffer:
    """
    قبول کردن یک Auction توسط Passenger.
    """

    auction = (
        Auction.objects
        .select_for_update()
        .get(pk=auction.pk)
    )

    if auction.status != Auction.Status.ACTIVE:
        raise InvalidStateTransitionError(
            f"Auction در وضعیت «{auction.status}» "
            "قابل قبول نیست."
        )

    existing_offer = AuctionOffer.objects.filter(
        auction=auction,
        passenger=passenger,
    ).first()

    if existing_offer is not None:
        raise InvalidStateTransitionError(
            "شما قبلاً برای این Auction تصمیم ثبت کرده‌اید."
        )

    passenger_request = PassengerRequest.objects.filter(
        passenger=passenger,
        matched_auction=auction,
        status=PassengerRequest.Status.MATCHED,
    ).first()

    if passenger_request is None:
        raise InvalidStateTransitionError(
            "درخواست مسافر مرتبط با این Auction پیدا نشد."
        )

    offer = AuctionOffer.objects.create(
        auction=auction,
        passenger=passenger,
        passenger_request=passenger_request,
        compatibility_score=compatibility_score,
        status=AuctionOffer.Status.ACCEPTED,
    )

    passenger_request.status = PassengerRequest.Status.ACCEPTED
    passenger_request.save(
        update_fields=["status", "updated_at"]
    )

    from apps.trip.services import create_trip_from_accepted_offer

    trip = create_trip_from_accepted_offer(offer)

    auction.status = Auction.Status.CLOSED

    auction.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    notify_driver(
        auction.driver_intent.driver_id,
        "auction.accepted",
        {
            "auction_id": str(auction.id),
            "trip_id": str(trip.id),
        },
    )

    _broadcast_offer_gone(auction)

    return offer

def reject_auction(
        auction: Auction,
        passenger,
        compatibility_score=None,
) -> AuctionOffer:
    """
    رد کردن یک Auction توسط Passenger.

    Reject کردن یک Auction باعث بسته شدن آن نمی‌شود؛
    چون ممکن است Passengerهای دیگری آن را قبول کنند.
    """

    # Auction باید فعال باشد.
    if auction.status != Auction.Status.ACTIVE:
        raise InvalidStateTransitionError(
            f"Auction در وضعیت «{auction.status}» "
            "قابل رد کردن نیست."
        )

    # بررسی تصمیم قبلی Passenger.
    existing_offer = AuctionOffer.objects.filter(
        auction=auction,
        passenger=passenger,
    ).first()

    if existing_offer is not None:
        raise InvalidStateTransitionError(
            "شما قبلاً برای این Auction تصمیم ثبت کرده‌اید."
        )

    # ثبت رد Passenger.
    offer = AuctionOffer.objects.create(
        auction=auction,
        passenger=passenger,
        compatibility_score=compatibility_score,
        status=AuctionOffer.Status.REJECTED,
    )

    return offer


def get_active_auctions():
    """
    برگرداندن تمام Auctionهای فعال.

    Passenger از این لیست پیشنهادهای موجود را مشاهده می‌کند.
    """

    return (
        Auction.objects
        .filter(status=Auction.Status.ACTIVE)
        .select_related(
            "driver_intent",
            "driver_intent__driver",
        )
    )
