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

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from django.core.exceptions import ObjectDoesNotExist
from datetime import timedelta
from core.exceptions import EligibilityError, InvalidStateTransitionError
from apps.intent.models import DriverIntent
from apps.matching.models import PassengerRequest
from apps.policy.services import (
    check_auction_allowed,
    get_additional_passenger_window_seconds,
    get_daily_auction_quota,
    get_default_auction_duration_minutes,
    get_max_passengers_per_trip,
    is_multi_passenger_enabled,
)
from apps.trip.models import Trip, TripPassenger

from .models import Auction, AuctionOffer, DailyQuota
from realtime.services import notify_driver, notify_passenger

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
                "driver_name": auction.driver_intent.driver.full_name or "راننده",

                "origin": _point_payload(auction.driver_intent.origin_point),
                "destination": _point_payload(auction.driver_intent.destination_point),

                "compatibility_score": float(offer.compatibility_score),
                "status": offer.status,
                "final_price": str(final_price),
                "discount_percent": str(auction.discount_percent),
                **{
                    key: value
                    for key, value in get_joining_state(auction).items()
                    if key != "can_join"
                },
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
    max_passengers=None,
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

    if max_passengers is not None:
        max_passengers = int(max_passengers)

        if max_passengers < 1:
            raise EligibilityError("تعداد مسافر باید حداقل ۱ باشد.")

        if max_passengers > 1:
            if not is_multi_passenger_enabled(
                driver_intent,
                discount_percent,
            ):
                raise EligibilityError(
                    "سفر چندمسافره فقط با حداکثر تخفیف مجاز و در صورت "
                    "فعال بودن این قابلیت امکان‌پذیر است."
                )

            admin_max = get_max_passengers_per_trip()

            if max_passengers > admin_max:
                raise EligibilityError(
                    f"حداکثر تعداد مسافر مجاز {admin_max} نفر است."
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
        driver_max_passengers=max_passengers,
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
            additional_passengers_until__isnull=True,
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


# ---------------------------------------------------------------------------
# پذیرش چندمسافره: helperها
# ---------------------------------------------------------------------------

def _active_trip_passenger_ids(trip):
    """مسافران معتبر سفر؛ مسافر لغوشده ظرفیت را اشغال نمی‌کند."""

    return list(
        trip.trip_passengers
        .exclude(status=TripPassenger.Status.CANCELLED)
        .values_list("passenger_id", flat=True)
    )


def _joining_payload(auction, trip, passenger_ids):
    """وضعیت تعداد/ظرفیت/تایمر (server_time برای شمارش معکوس سمت کلاینت)."""

    until = auction.additional_passengers_until

    return {
        "trip_id": str(trip.id) if trip else None,
        "auction_id": str(auction.id),
        "passenger_count": len(passenger_ids),
        "passenger_capacity": auction.passenger_capacity,
        "joining_until": until.isoformat() if until else None,
        "expires_at": auction.expires_at.isoformat() if auction.expires_at else None,
        "server_time": timezone.now().isoformat(),
    }

def _trip_of(auction):
    """Trip این Auction یا None (رابطه‌ی معکوس OneToOne خطا می‌دهد، None نمی‌دهد)."""

    try:
        return auction.trip
    except ObjectDoesNotExist:
        return None


def _effective_capacity(auction) -> int:
    """
    ظرفیت واقعی قبل از اولین پذیرش: min(سقف ادمین، انتخاب راننده).
    راننده‌ای که همسفر نخواسته (۱) تک‌مسافره می‌ماند.
    """

    capacity = get_max_passengers_per_trip()

    if auction.driver_max_passengers is not None:
        capacity = min(capacity, auction.driver_max_passengers)

    return capacity


def _multi_eligible(auction, trip) -> bool:
    """
    آیا این حراج (الان) می‌تواند چند مسافر داشته باشد؟

    بعد از اولین پذیرش، ظرفیتِ ثبت‌شده روی خود حراج معیار است (Snapshot).
    قبل از آن، همان شرط واقعی لحظه‌ی پذیرش اولین مسافر ارزیابی می‌شود
    (تنظیمات ادمین + تخفیف دقیقاً برابر سقف مجاز) تا نمایش با رفتار واقعی
    یکی باشد. حراجی که بسته/منقضی شده، دیگر هیچ همسفری نمی‌پذیرد.
    """

    if auction.status != Auction.Status.ACTIVE:
        return False

    if trip is not None:
        return (
            auction.passenger_capacity > 1
            and auction.additional_passengers_until is not None
            and timezone.now() < auction.additional_passengers_until
        )

    return bool(
        _effective_capacity(auction) >= 2
        and get_additional_passenger_window_seconds() > 0
        and is_multi_passenger_enabled(
            auction.driver_intent,
            auction.discount_percent,
        )
    )


def get_joining_state(auction, trip=None, active_count=None) -> dict:
    """
    وضعیت پیوستن مسافر برای API (منبع واحد، فقط سمت سرور).

    joining_until فقط وقتی مقدار دارد که پیوستن واقعاً ممکن است؛
    یعنی با پایان پنجره، پر شدن ظرفیت یا شروع سفر خودکار null می‌شود
    و فرانت تایمر را متوقف می‌کند. برای سفر تک‌مسافره همیشه null است.

    دو تایمر کاملاً جدا هستند:
        expires_at     → انقضای عادی حراج (تنظیم ادمین)
        joining_until  → انتظار برای ورود همسفر بعدی
    """

    if trip is None:
        trip = _trip_of(auction)

    if active_count is None:
        active_count = len(_active_trip_passenger_ids(trip)) if trip else 0

    now = timezone.now()
    until = auction.additional_passengers_until

    can_join = bool(
        trip is not None
        and auction.status == Auction.Status.ACTIVE
        and trip.status == Trip.Status.PENDING
        and until is not None
        and now < until
        and active_count < auction.passenger_capacity
    )

    multi_eligible = _multi_eligible(auction, trip)

    return {
        "passenger_count": active_count,
        "passenger_capacity": (
            auction.passenger_capacity
            if trip is not None
            else (
                _effective_capacity(auction) if multi_eligible else 1
            )
        ),
        "joining_until": until.isoformat() if can_join else None,
        "expires_at": auction.expires_at.isoformat() if auction.expires_at else None,
        "server_time": now.isoformat(),
        "can_join": can_join,
        "multi_eligible": multi_eligible,
    }

def _notify_joining_updated(auction, trip):
    """
    به مسافرانی که هنوز درباره‌ی این Auction تصمیم نگرفته‌اند (Offer در
    انتظار) تعداد مسافران و زمان باقی‌مانده را اطلاع می‌دهد.
    """

    payload = _joining_payload(
        auction,
        trip,
        _active_trip_passenger_ids(trip),
    )

    pending_passenger_ids = (
        AuctionOffer.objects
        .filter(auction=auction, status=AuctionOffer.Status.PENDING)
        .values_list("passenger_id", flat=True)
    )

    for passenger_id in pending_passenger_ids:
        notify_passenger(
            passenger_id,
            "auction.joining_updated",
            payload,
        )


def _close_joining(auction, trip, reason):
    """
    بستن پذیرش مسافر جدید (فقط پذیرش؛ سفر را شروع نمی‌کند).

    reason: "timeout" | "full" | "started"
    """

    auction.status = Auction.Status.CLOSED
    auction.save(update_fields=["status", "updated_at"])

    passenger_ids = _active_trip_passenger_ids(trip) if trip else []

    payload = {
        **_joining_payload(auction, trip, passenger_ids),
        "reason": reason,
    }

    notify_driver(
        auction.driver_intent.driver_id,
        "trip.joining_closed",
        payload,
    )

    for passenger_id in passenger_ids:
        notify_passenger(passenger_id, "trip.joining_closed", payload)

    # مسافرانی که تصمیم نگرفته بودند: پیشنهاد از لیستشان حذف می‌شود.
    _broadcast_offer_gone(auction)


def close_due_additional_windows() -> int:
    """
    حراج‌هایی را می‌بندد که پنجره‌ی پذیرش مسافر اضافی‌شان تمام شده
    یا سفرشان دیگر PENDING نیست (راننده شروع کرده).

    Celery Beat آن را هر ۳۰ ثانیه صدا می‌زند؛ اما درستی پذیرش به این
    Task وابسته نیست، چون accept_auction زمان را خودش بررسی می‌کند.
    """

    now = timezone.now()

    candidate_ids = list(
        Auction.objects
        .filter(
            status=Auction.Status.ACTIVE,
            additional_passengers_until__isnull=False,
        )
        .filter(
            Q(additional_passengers_until__lte=now)
            | Q(trip__status__in=[
                Trip.Status.ONGOING,
                Trip.Status.COMPLETED,
                Trip.Status.CANCELLED,
            ])
        )
        .values_list("id", flat=True)
    )

    closed = 0

    for auction_id in candidate_ids:
        with transaction.atomic():
            auction = (
                Auction.objects
                .select_for_update()
                .get(pk=auction_id)
            )

            if auction.status != Auction.Status.ACTIVE:
                continue

            trip = Trip.objects.filter(auction=auction).first()

            reason = (
                "started"
                if trip is not None and trip.status != Trip.Status.PENDING
                else "timeout"
            )

            _close_joining(auction, trip, reason)

            if trip is not None and trip.status == Trip.Status.PENDING:
                from apps.trip.services import cancel_empty_trip

                cancel_empty_trip(trip.pk)

            closed += 1

    return closed

@transaction.atomic
def accept_auction(
    auction: Auction,
    passenger,
    compatibility_score=None,
) -> AuctionOffer:
    """
    قبول کردن یک Auction توسط Passenger.

    تک‌مسافره (رفتار قبلی):
        اولین پذیرش → Trip + TripPassenger → Auction CLOSED.

    چندمسافره (فقط وقتی تخفیف دقیقاً برابر سقف نهایی مجاز است و
    ظرفیت/پنجره در Policy بیشتر از ۱ باشد):
        اولین پذیرش → Trip + TripPassenger، تایمر شروع می‌شود،
                       Auction ACTIVE می‌ماند.
        پذیرش‌های بعدی → همان Trip، تا وقتی:
                       سفر PENDING باشد، پنجره باز باشد و ظرفیت باقی بماند.
        پر شدن ظرفیت / پایان پنجره / شروع سفر → Auction CLOSED.

    قفل Auction همه‌ی پذیرش‌های هم‌زمان همان Auction را سریال می‌کند؛
    بنابراین ظرفیت هرگز بیشتر از حد مجاز نمی‌شود.
    """

    from apps.trip.services import create_trip_from_accepted_offer

    auction = (
        Auction.objects
        .select_for_update()
        .get(pk=auction.pk)
    )

    now = timezone.now()

    if auction.status != Auction.Status.ACTIVE:
        raise InvalidStateTransitionError(
            f"Auction در وضعیت «{auction.status}» "
            "قابل قبول نیست."
        )

    trip = (
        Trip.objects
        .select_for_update()
        .filter(auction=auction)
        .first()
    )

    is_first = trip is None

    # -----------------------------------------------------------------
    # پیوستن به سفر موجود: اعتبارسنجی سمت سرور
    # -----------------------------------------------------------------

    if not is_first:
        if trip.status != Trip.Status.PENDING:
            raise InvalidStateTransitionError(
                "سفر شروع شده است و پذیرش مسافر جدید ممکن نیست."
            )

        if (
            auction.additional_passengers_until is None
            or now >= auction.additional_passengers_until
        ):
            raise InvalidStateTransitionError(
                "زمان پیوستن مسافران اضافی به پایان رسیده است."
            )

        if (
            len(_active_trip_passenger_ids(trip))
            >= auction.passenger_capacity
        ):
            raise InvalidStateTransitionError(
                "ظرفیت این سفر تکمیل شده است."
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

    # Trip را می‌سازد یا مسافر را به Trip موجود اضافه می‌کند (Idempotent).
    trip = create_trip_from_accepted_offer(offer)

    driver_id = auction.driver_intent.driver_id

    # -----------------------------------------------------------------
    # اولین پذیرش
    # -----------------------------------------------------------------

    if is_first:
        capacity = _effective_capacity(auction)
        window_seconds = get_additional_passenger_window_seconds()

        multi = (
            capacity >= 2
            and window_seconds > 0
            and is_multi_passenger_enabled(
                auction.driver_intent,
                auction.discount_percent,
            )
        )

        if not multi:
            # رفتار قبلی تک‌مسافره
            auction.status = Auction.Status.CLOSED

            auction.save(
                update_fields=[
                    "status",
                    "updated_at",
                ]
            )

            notify_driver(
                driver_id,
                "auction.accepted",
                {
                    "auction_id": str(auction.id),
                    "trip_id": str(trip.id),
                },
            )

            _broadcast_offer_gone(auction)

            return offer

        auction.passenger_capacity = capacity
        auction.additional_passenger_window_seconds = window_seconds
        auction.additional_passengers_until = now + timedelta(
            seconds=window_seconds
        )

        auction.save(
            update_fields=[
                "passenger_capacity",
                "additional_passenger_window_seconds",
                "additional_passengers_until",
                "updated_at",
            ]
        )

        notify_driver(
            driver_id,
            "auction.accepted",
            _joining_payload(
                auction,
                trip,
                _active_trip_passenger_ids(trip),
            ),
        )

        _notify_joining_updated(auction, trip)

        return offer

    # -----------------------------------------------------------------
    # مسافر اضافی
    # -----------------------------------------------------------------

    passenger_ids = _active_trip_passenger_ids(trip)

    # با ورود هر مسافر جدید، تایمر انتظار از ابتدا محاسبه می‌شود
    # (مدت از Snapshot خود حراج است، نه تنظیمات جاری ادمین).
    if len(passenger_ids) < auction.passenger_capacity:
        auction.additional_passengers_until = now + timedelta(
            seconds=auction.additional_passenger_window_seconds
        )
        auction.save(
            update_fields=["additional_passengers_until", "updated_at"]
        )

    payload = _joining_payload(auction, trip, passenger_ids)

    notify_driver(driver_id, "trip.passenger_joined", payload)

    for passenger_id in passenger_ids:
        if passenger_id != passenger.id:
            notify_passenger(
                passenger_id,
                "trip.passenger_joined",
                payload,
            )

    if len(passenger_ids) >= auction.passenger_capacity:
        _close_joining(auction, trip, "full")
    else:
        _notify_joining_updated(auction, trip)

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
    برگرداندن Auctionهای قابل پذیرش.

    حراجی که پنجره‌ی پذیرش مسافر اضافی‌اش تمام شده یا سفرش دیگر
    PENDING نیست، حتی اگر Task بستن هنوز اجرا نشده باشد، قابل پذیرش
    نیست و در لیست/Matching نمی‌آید.
    """

    return (
        Auction.objects
        .filter(status=Auction.Status.ACTIVE)
        .exclude(additional_passengers_until__lte=timezone.now())
        .exclude(
            trip__status__in=[
                Trip.Status.ONGOING,
                Trip.Status.COMPLETED,
                Trip.Status.CANCELLED,
            ]
        )
        .select_related(
            "driver_intent",
            "driver_intent__driver",
            "trip",
        )
    )
