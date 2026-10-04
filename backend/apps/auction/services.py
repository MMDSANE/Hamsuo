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

def _point_payload(point):
    if point is None:
        return None

    return {
        "latitude": point.y,
        "longitude": point.x,
    }

def _broadcast_new_offer(auction):
    """
    برای همه PassengerRequestهای در جریان (PENDING/MATCHED/NO_MATCH)
    که مسیرشان با این Auction تازه سازگار است، یک AuctionOffer واقعی
    می‌سازد (از طریق matching.services) و برای هرکدام Realtime
    Notification می‌فرستد.

    مهم: قبلاً این تابع فقط Notify می‌کرد و هیچ AuctionOffer ای
    نمی‌ساخت — یعنی با Refresh کردن صفحه، پیشنهاد جدید گم می‌شد.
    الان واقعاً رکورد دیتابیس ساخته می‌شود.
    """

    from apps.matching.services import create_offers_for_new_auction
    from realtime.services import notify_passenger
    from apps.settlement.services import calculate_fare

    created_offers = create_offers_for_new_auction(auction)

    if not created_offers:
        return

    final_price = calculate_fare(
        auction.driver_intent,
        auction.discount_percent,
    )

    for offer in created_offers:
        notify_passenger(
            offer.passenger_id,
            "offer.new",
            {
                "id": str(offer.id),
                "auction_id": str(auction.id),
                "driver_id": str(auction.driver_intent.driver_id),

                "origin": _point_payload(auction.driver_intent.origin_point),
                "destination": _point_payload(auction.driver_intent.destination_point),

                "compatibility_score": float(offer.compatibility_score),
                "status": offer.status,
                "final_price": str(final_price),
                "discount_percent": str(auction.discount_percent),
                "created_at": offer.created_at.isoformat(),
                "updated_at": offer.updated_at.isoformat(),
            },
        )


def _broadcast_offer_gone(auction):
    """
    اطلاع‌رسانی به همه مسافرهایی که یک AuctionOffer در انتظار
    (PENDING) برای این Auction دارند — یعنی این Auction از لیست
    پیشنهادهای فعال آن‌ها حذف می‌شود (Expire/Close شده).

    مستقیماً از روی AuctionOfferهای واقعی خوانده می‌شود، نه با
    حدس زدن دوباره‌ی Route — چون این رکوردها واقعاً در دیتابیس
    وجود دارند. برای accept_auction هم درست کار می‌کند، چون آن Offer
    که واقعاً Accept شده قبل از این فراخوانی دیگر PENDING نیست.
    """

    from realtime.services import notify_passenger

    pending_offers = AuctionOffer.objects.filter(
        auction=auction,
        status=AuctionOffer.Status.PENDING,
    ).values_list("id", "passenger_id")

    for offer_id, passenger_id in pending_offers:
        notify_passenger(
            passenger_id,
            "offer.gone",
            {
                "id": str(offer_id),
                "auction_id": str(auction.id),
            },
        )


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
    """
    بررسی و مصرف سهمیه روزانه Auction.

    مقدار max_auctions در لحظه بررسی با Policy فعلی هماهنگ می‌شود.
    """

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

    if driver_intent.status != DriverIntent.Status.ACTIVE:
        raise InvalidStateTransitionError(
            f"Intent در وضعیت «{driver_intent.status}» قابل تبدیل "
            f"به Auction نیست. فقط Intentهای ACTIVE مجاز هستند."
        )

    if hasattr(driver_intent, "auction"):
        raise InvalidStateTransitionError(
            "این Intent قبلاً یک Auction دارد."
        )

    policy = check_auction_allowed(driver_intent)

    if discount_percent > policy.max_discount_percent:
        raise EligibilityError(
            f"تخفیف نمی‌تواند بیشتر از "
            f"{policy.max_discount_percent.normalize():f}٪ باشد."
        )

    if discount_percent <= 0:
        raise EligibilityError(
            "درصد تخفیف باید بزرگ‌تر از صفر باشد."
        )

    check_and_consume_daily_quota(
        driver_intent.driver
    )

    duration = (
        duration_minutes
        or get_default_auction_duration_minutes()
    )

    now = timezone.now()

    auction = Auction.objects.create(
        driver_intent=driver_intent,
        discount_percent=discount_percent,
        time_window=policy.time_window,
        region_rule=policy.region_rule,
        status=Auction.Status.ACTIVE,
        activated_at=now,
        expires_at=now + timedelta(minutes=duration),
    )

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
        {
            "auction_id": str(auction.id),
        },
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
            {
                "auction_id": str(auction.id),
            },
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

    در معماری جدید، AuctionOffer از قبل هنگام Matching ساخته شده
    و وضعیت آن PENDING است.

    بنابراین هنگام Accept:

        PENDING → ACCEPTED

    و Offer جدید برای همان PassengerRequest ساخته نمی‌شود.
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

    offer = (
        AuctionOffer.objects
        .select_for_update()
        .filter(
            auction=auction,
            passenger=passenger,
            status=AuctionOffer.Status.PENDING,
            passenger_request__status=PassengerRequest.Status.MATCHED,
        )
        .order_by("-passenger_request__created_at")
        .first()
    )

    if offer is None:
        raise InvalidStateTransitionError(
            "پیشنهاد فعال مربوط به این Auction برای مسافر پیدا نشد."
        )

    passenger_request = offer.passenger_request

    if passenger_request is None:
        raise InvalidStateTransitionError(
            "Offer به PassengerRequest معتبر متصل نیست."
        )

    if passenger_request.status != PassengerRequest.Status.MATCHED:
        raise InvalidStateTransitionError(
            f"PassengerRequest در وضعیت "
            f"«{passenger_request.status}» قابل قبول نیست."
        )

    offer.status = AuctionOffer.Status.ACCEPTED

    if compatibility_score is not None:
        offer.compatibility_score = compatibility_score

    offer.save(
        update_fields=[
            "status",
            "compatibility_score",
            "updated_at",
        ]
    )

    passenger_request.status = PassengerRequest.Status.ACCEPTED

    passenger_request.save(
        update_fields=[
            "status",
            "updated_at",
        ]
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


@transaction.atomic
def reject_auction(
    auction: Auction,
    passenger,
    compatibility_score=None,
) -> AuctionOffer:
    """
    رد کردن یک Auction توسط Passenger.

    Reject کردن یک Offer فقط همان Offer را رد می‌کند.
    Auction همچنان ACTIVE باقی می‌ماند تا Passengerهای دیگر
    بتوانند آن را قبول کنند.
    """

    auction = (
        Auction.objects
        .select_for_update()
        .get(pk=auction.pk)
    )

    if auction.status != Auction.Status.ACTIVE:
        raise InvalidStateTransitionError(
            f"Auction در وضعیت «{auction.status}» "
            "قابل رد کردن نیست."
        )

    offer = (
        AuctionOffer.objects
        .select_for_update()
        .filter(
            auction=auction,
            passenger=passenger,
            status=AuctionOffer.Status.PENDING,
            passenger_request__status=PassengerRequest.Status.MATCHED,
        )
        .order_by("-passenger_request__created_at")
        .first()
    )

    if offer is None:
        raise InvalidStateTransitionError(
            "پیشنهاد فعال مربوط به این Auction برای مسافر پیدا نشد."
        )

    if offer.passenger_request is None:
        raise InvalidStateTransitionError(
            "Offer به PassengerRequest معتبر متصل نیست."
        )

    offer.status = AuctionOffer.Status.REJECTED

    if compatibility_score is not None:
        offer.compatibility_score = compatibility_score

    offer.save(
        update_fields=[
            "status",
            "compatibility_score",
            "updated_at",
        ]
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
