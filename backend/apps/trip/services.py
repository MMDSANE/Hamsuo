"""
Trip Service Layer

این فایل تمام Business Logic مربوط به Trip را در یک نقطه متمرکز می‌کند.

Flow اصلی HAMSUO:

    Accepted AuctionOffer
            ↓
    create_trip_from_accepted_offer()
            ↓
          Trip
            ↓
      TripPassenger
            ↓
        start_trip()
            ↓
        complete_trip()
            ↓
      complete_intent()

نکته:
- View نباید مستقیماً وضعیت Trip را تغییر دهد.
- تمام تغییرات مهم داخل transaction انجام می‌شوند.
- برای جلوگیری از Race Condition، رکوردهای حساس با select_for_update()
  قفل می‌شوند.
- مدل‌های موجود پروژه در این مرحله تغییر داده نمی‌شوند.
"""

from decimal import Decimal

from django.db import transaction
from django.utils import timezone
from django.db.models import (
    Count,
    F,
    IntegerField,
    OuterRef,
    Q,
    Subquery,
    Value,
)
from django.db.models.functions import Coalesce
from urllib.parse import urlencode
from apps.auction.models import Auction, AuctionOffer
from apps.intent.services import complete_intent
from apps.matching.models import PassengerRequest
from .models import Trip, TripPassenger
from apps.settlement.services import (
    calculate_fare,
    create_settlements_for_trip,
    ensure_settlement,
    remove_pending_settlement,
)
from core.utils import haversine_meters
from realtime.services import notify_driver, notify_passenger
from apps.auction.services import (
    _close_joining,
    _notify_joining_updated,
    expire_auction,
)
from apps.intent.models import DriverIntent


# ============================================================
# Helperهای چندمسافره
# ============================================================


def _active_passengers(trip):
    """مسافر لغوشده نه ظرفیت را اشغال می‌کند و نه در سفر حساب می‌شود."""

    return trip.trip_passengers.exclude(
        status=TripPassenger.Status.CANCELLED
    )


def _active_passenger_ids(trip):
    return list(_active_passengers(trip).values_list("passenger_id", flat=True))


def _lock_trip_and_auction(trip_pk):
    """
    ترتیب قفل همیشه Auction → Trip است (همان ترتیب accept_auction)
    تا بین پذیرش هم‌زمان و لغو/شروع Deadlock پیش نیاید.
    """

    auction_id = (
        Trip.objects
        .filter(pk=trip_pk)
        .values_list("auction_id", flat=True)
        .first()
    )

    auction = (
        Auction.objects.select_for_update().get(pk=auction_id)
        if auction_id
        else None
    )

    trip = Trip.objects.select_for_update().get(pk=trip_pk)

    return trip, auction


def _joining_open(auction):
    return (
        auction is not None
        and auction.status == Auction.Status.ACTIVE
        and auction.additional_passengers_until is not None
        and timezone.now() < auction.additional_passengers_until
    )


def _counts_payload(trip, auction):
    until = auction.additional_passengers_until if auction else None

    return {
        "trip_id": str(trip.id),
        "passenger_count": _active_passengers(trip).count(),
        "passenger_capacity": auction.passenger_capacity if auction else 1,
        "joining_until": until.isoformat() if until else None,
        "server_time": timezone.now().isoformat(),
    }

def recalculate_trip_total(trip):
    """
    مبلغ کل سفر = مجموع مبلغ مسافران فعال (هرگز تقسیم نمی‌شود).

    با هر ورود/خروج مسافر در Backend صدا زده می‌شود تا
    Trip.final_fare همیشه با مجموع TripPassenger.fare یکی باشد.
    """

    total = sum(
        (tp.fare or Decimal("0") for tp in _active_passengers(trip)),
        start=Decimal("0"),
    )

    trip.final_fare = total
    trip.save(update_fields=["final_fare", "updated_at"])

    return total


def _request_of(tp):
    offer = tp.auction_offer
    return offer.passenger_request if offer else None


def pickup_point_of(tp):
    if tp.pickup_point is not None:
        return tp.pickup_point

    request = _request_of(tp)
    return request.origin_point if request else None


def dropoff_point_of(tp):
    if tp.dropoff_point is not None:
        return tp.dropoff_point

    request = _request_of(tp)
    return request.destination_point if request else None


def get_pickup_stops(trip):
    """
    ترتیب سوار کردن مسافران (منبع واحد، فقط Backend).

    ۱. مسافرانی که سوار شده‌اند به ترتیب سوار شدنشان.
    ۲. بقیه حریصانه (Nearest-Neighbor): نزدیک‌ترین محل سوار شدن نسبت به
       موقعیت فعلی؛ موقعیت فعلی = آخرین مسافر سوارشده، و اگر هنوز کسی
       سوار نشده، مبدأ راننده (DriverIntent).

    خروجی: لیست دیکشنری {passenger_id, status, order, is_next, pickup,
    distance_m, row} مرتب‌شده؛ فقط اولین «سوارنشده» is_next است.
    """

    rows = list(
        _active_passengers(trip).select_related(
            "passenger", "auction_offer__passenger_request"
        )
    )

    intent = trip.auction.driver_intent if trip.auction_id else None
    current = intent.origin_point if intent else None

    done = sorted(
        (
            r for r in rows
            if r.status in (
                TripPassenger.Status.PICKED_UP,
                TripPassenger.Status.DROPPED_OFF,
            )
        ),
        key=lambda r: (r.pickup_order or 0, str(r.pk)),
    )
    remaining = [r for r in rows if r.status == TripPassenger.Status.BOOKED]

    if done:
        current = pickup_point_of(done[-1]) or current

    queue = []

    while remaining:
        origin = current

        def dist(r, origin=origin):
            point = pickup_point_of(r)

            if point is None or origin is None:
                return float("inf")

            return haversine_meters(origin, point)

        # tie-breaker پایدار: زمان پیوستن، سپس شناسه
        nxt = min(remaining, key=lambda r: (dist(r), r.created_at, str(r.pk)))
        remaining.remove(nxt)
        queue.append((nxt, dist(nxt)))
        current = pickup_point_of(nxt) or current

    stops = [(r, None) for r in done] + queue

    result = []
    next_marked = False

    for index, (r, distance) in enumerate(stops, start=1):
        is_next = r.status == TripPassenger.Status.BOOKED and not next_marked
        next_marked = next_marked or is_next

        result.append({
            "passenger_id": r.passenger_id,
            "status": r.status,
            "order": index,
            "is_next": is_next,
            "pickup": pickup_point_of(r),
            "distance_m": (
                int(distance)
                if distance is not None and distance != float("inf")
                else None
            ),
            "row": r,
        })

    return result


def all_picked_up(trip) -> bool:
    return not _active_passengers(trip).filter(
        status=TripPassenger.Status.BOOKED
    ).exists()


# ============================================================
# Trip Creation
# ============================================================

@transaction.atomic
def create_trip_from_accepted_offer(auction_offer):
    """
    یک Trip واقعی را از یک AuctionOffer پذیرفته‌شده ایجاد می‌کند.

    Flow:

        AuctionOffer(ACCEPTED)
                ↓
              Trip
                ↓
          TripPassenger

    شرایط:
    - AuctionOffer باید ACCEPTED باشد.
    - برای هر Auction فقط یک Trip ساخته می‌شود.
    - برای هر Accepted Offer فقط یک TripPassenger ساخته می‌شود.

    نکته:
    چون AuctionOffer فعلی مستقیماً به PassengerRequest متصل نیست،
    pickup_point و dropoff_point در این مرحله خالی می‌مانند.
    بعداً می‌توان این ارتباط را بدون تغییر Flow اصلی اضافه کرد.
    """

    # Offer را برای جلوگیری از ایجاد همزمان چند Trip قفل می‌کنیم.
    offer = (
        AuctionOffer.objects
        .select_for_update()
        .select_related(
            "auction__driver_intent__driver",
            "passenger",
        )
        .get(pk=auction_offer.pk)
    )

    # فقط Offer پذیرفته‌شده می‌تواند به Trip تبدیل شود.
    if offer.status != AuctionOffer.Status.ACCEPTED:
        raise ValueError(
            "Only an accepted auction offer can create a trip."
        )

    # Auction مربوط به این Offer را دریافت می‌کنیم.
    auction = offer.auction

    # اگر برای این Auction قبلاً Trip ساخته شده باشد،
    # Trip موجود را برمی‌گردانیم و Trip تکراری ایجاد نمی‌کنیم.
    # اگر برای این Auction قبلاً Trip ساخته شده باشد،
    # مسافر پذیرفته‌شده به همان Trip اضافه می‌شود (Idempotent).
    existing_trip = (
        Trip.objects
        .select_for_update()
        .filter(auction=auction)
        .first()
    )

    # مبلغ همین مسافر: مبلغ پیشنهادی راننده، مبلغ قابل پرداخت «هر مسافر»
    # است؛ بین مسافران تقسیم نمی‌شود. مبلغ کل سفر مجموع مبالغ مسافران است.
    passenger_fare = calculate_fare(
        driver_intent=auction.driver_intent,
        discount_percent=auction.discount_percent,
    )

    request = offer.passenger_request
    pickup = request.origin_point if request else None
    dropoff = request.destination_point if request else None

    if existing_trip:
        trip_passenger = TripPassenger.objects.filter(
            trip=existing_trip,
            passenger=offer.passenger,
        ).first()

        if trip_passenger is None:
            TripPassenger.objects.create(
                trip=existing_trip,
                passenger=offer.passenger,
                auction_offer=offer,
                status=TripPassenger.Status.BOOKED,
                fare=passenger_fare,
                pickup_point=pickup,
                dropoff_point=dropoff,
            )

        elif trip_passenger.status == TripPassenger.Status.CANCELLED:
            trip_passenger.status = TripPassenger.Status.BOOKED
            trip_passenger.auction_offer = offer
            trip_passenger.fare = passenger_fare
            trip_passenger.pickup_point = pickup
            trip_passenger.dropoff_point = dropoff
            trip_passenger.pickup_order = None
            trip_passenger.picked_up_at = None
            trip_passenger.save(
                update_fields=[
                    "status", "auction_offer", "fare", "pickup_point",
                    "dropoff_point", "pickup_order", "picked_up_at",
                    "updated_at",
                ]
            )

        recalculate_trip_total(existing_trip)
        ensure_settlement(existing_trip, offer.passenger_id, passenger_fare)

        return existing_trip

    # راننده از DriverIntent مربوط به Auction استخراج می‌شود.
    driver = auction.driver_intent.driver

    trip = Trip.objects.create(
        auction=auction,
        driver=driver,
        status=Trip.Status.PENDING,
        final_fare=passenger_fare,
    )

    # مسافر پذیرفته‌شده را به Trip متصل می‌کنیم.
    TripPassenger.objects.create(
        trip=trip,
        passenger=offer.passenger,
        auction_offer=offer,
        status=TripPassenger.Status.BOOKED,
        fare=passenger_fare,
        pickup_point=pickup,
        dropoff_point=dropoff,
    )

    ensure_settlement(trip, offer.passenger_id, passenger_fare)

    return trip


# ============================================================
# Trip Start
# ============================================================

@transaction.atomic
def start_trip(trip):
    """
    Trip را از PENDING به ONGOING می‌برد و پنجره‌ی پیوستن مسافر را می‌بندد.
    """

    trip, auction = _lock_trip_and_auction(trip.pk)

    if trip.status != Trip.Status.PENDING:
        raise ValueError(
            "Only a pending trip can be started."
        )

    if not _active_passengers(trip).exists():
        raise ValueError(
            "Trip has no active passengers."
        )

    # تا وقتی منتظر ورود همسفر بعدی هستیم، راننده حرکت نمی‌کند.
    # (پایان پنجره، پر شدن ظرفیت یا بسته شدن حراج این قفل را برمی‌دارد.)
    if (
        auction is not None
        and auction.status == Auction.Status.ACTIVE
        and _joining_open(auction)
        and _active_passengers(trip).count() < auction.passenger_capacity
    ):
        raise ValueError(
            "هنوز در انتظار پیوستن مسافران دیگر هستیم؛ "
            "تا پایان زمان انتظار سفر قابل شروع نیست."
        )

    # سفر چندمسافره: شروع فقط بعد از سوار شدن تک‌تک مسافران.
    if _active_passengers(trip).count() >= 2 and not all_picked_up(trip):
        raise ValueError(
            "ابتدا باید همه‌ی مسافران سوار شوند."
        )

    trip.started_at = timezone.now()
    trip.status = Trip.Status.ONGOING

    trip.save(
        update_fields=[
            "status",
            "started_at",
            "updated_at",
        ]
    )

    # از لحظه‌ی شروع، مسافر جدید پذیرفته نمی‌شود.
    if (
        auction is not None
        and auction.status == Auction.Status.ACTIVE
        and auction.additional_passengers_until is not None
    ):
        _close_joining(auction, trip, "started")

    for passenger_id in _active_passenger_ids(trip):
        notify_passenger(
            passenger_id,
            "trip.started",
            {"trip_id": str(trip.id)},
        )

    return trip


# ============================================================
# Pickup (سوار کردن مرحله‌ای مسافران)
# ============================================================

@transaction.atomic
def pickup_passenger(trip, driver, passenger_id):
    """
    ثبت «مسافر X سوار شد» توسط راننده.

    قواعد (همه سمت Backend):
      - فقط راننده‌ی همین سفر، فقط وقتی سفر PENDING است.
      - فقط وقتی پنجره‌ی انتظار همسفر بسته شده است.
      - فقط مسافری که اکنون «توقف بعدی» است؛ پرش از مرحله‌ها ممکن نیست.
      - کلیک تکراری روی مسافر سوارشده Idempotent است (وضعیت خراب نمی‌شود).
    """

    trip, auction = _lock_trip_and_auction(trip.pk)

    if trip.driver_id != driver.id:
        raise PermissionError("این سفر متعلق به شما نیست.")

    tp = (
        trip.trip_passengers
        .select_for_update()
        .filter(passenger_id=passenger_id)
        .exclude(status=TripPassenger.Status.CANCELLED)
        .first()
    )

    if tp is None:
        raise ValueError("این مسافر در سفر حضور ندارد.")

    # کلیک چندباره: مسافر قبلاً سوار شده است.
    if tp.status == TripPassenger.Status.PICKED_UP:
        return trip

    if trip.status != Trip.Status.PENDING:
        raise ValueError("سفر شروع شده است و سوار کردن مسافر ممکن نیست.")

    if _joining_open(auction) and (
        _active_passengers(trip).count() < auction.passenger_capacity
    ):
        raise ValueError(
            "هنوز در انتظار پیوستن مسافران دیگر هستیم؛ "
            "تا پایان زمان انتظار حرکت نکنید."
        )

    stops = get_pickup_stops(trip)
    expected = next((s for s in stops if s["is_next"]), None)

    if expected is None or expected["passenger_id"] != tp.passenger_id:
        raise ValueError(
            "ترتیب سوار کردن رعایت نشده است؛ ابتدا مسافر قبلی را سوار کنید."
        )

    already = _active_passengers(trip).filter(
        status=TripPassenger.Status.PICKED_UP
    ).count()

    tp.status = TripPassenger.Status.PICKED_UP
    tp.pickup_order = already + 1
    tp.picked_up_at = timezone.now()
    tp.save(update_fields=["status", "pickup_order", "picked_up_at", "updated_at"])

    payload = {
        "trip_id": str(trip.id),
        "passenger_id": str(tp.passenger_id),
        "pickup_order": tp.pickup_order,
        "all_picked_up": all_picked_up(trip),
    }

    notify_driver(trip.driver_id, "trip.passenger_picked_up", payload)
    notify_passenger(
        tp.passenger_id,
        "trip.passenger_picked_up",
        {"trip_id": str(trip.id), "passenger_id": str(tp.passenger_id)},
    )

    return trip

# ============================================================
# Trip Completion
# ============================================================

@transaction.atomic
def complete_trip(trip):
    """
    Trip را کامل می‌کند و در صورت وجود Auction،
    DriverIntent مربوط به آن را نیز COMPLETED می‌کند.
    """

    trip = (
        Trip.objects
        .select_for_update()
        .get(pk=trip.pk)
    )

    if trip.status != Trip.Status.ONGOING:
        raise ValueError(
            "Only an ongoing trip can be completed."
        )

    trip.ended_at = timezone.now()
    trip.status = Trip.Status.COMPLETED

    trip.save(
        update_fields=[
            "status",
            "ended_at",
            "updated_at",
        ]
    )

    if trip.auction_id:
        auction = trip.auction
        intent = auction.driver_intent

        complete_intent(intent)

        create_settlements_for_trip(
            trip=trip,
            driver_intent=intent,
            discount_percent=auction.discount_percent,
        )

        # passenger_ids = list(
        #     trip.trip_passengers.values_list(
        #         "passenger_id",
        #         flat=True,
        #     )
        # )

        passenger_ids = _active_passenger_ids(trip)

        if passenger_ids:
            PassengerRequest.objects.filter(
                passenger_id__in=passenger_ids,
                status__in=[
                    PassengerRequest.Status.PENDING,
                    PassengerRequest.Status.MATCHED,
                    PassengerRequest.Status.NO_MATCH,
                    PassengerRequest.Status.ACCEPTED,
                ],
            ).update(
                status=PassengerRequest.Status.COMPLETED,
                updated_at=timezone.now(),
            )

    notify_driver(
        trip.driver_id,
        "trip.completed",
        {"trip_id": str(trip.id)},
    )

    for passenger_id in _active_passenger_ids(trip):
        notify_passenger(
            passenger_id,
            "trip.completed",
            {
                "trip_id": str(trip.id),
                "final_fare": str(trip.final_fare),
            },
        )

    return trip

def _cancel_whole_trip(trip, auction, cancelled_by):
    """
    لغو کامل Trip (قفل‌ها از قبل گرفته شده‌اند).

    cancelled_by: "driver" | "passenger" | "system"
    Requestهای مسافران لغوشده دست نمی‌خورند (ممکن است Request جدید داشته باشند).
    """

    trip.status = Trip.Status.CANCELLED
    trip.ended_at = timezone.now()

    trip.save(
        update_fields=[
            "status",
            "ended_at",
            "updated_at",
        ]
    )

    passenger_ids = _active_passenger_ids(trip)

    if passenger_ids:
        PassengerRequest.objects.filter(
            passenger_id__in=passenger_ids,
            status__in=[
                PassengerRequest.Status.PENDING,
                PassengerRequest.Status.MATCHED,
                PassengerRequest.Status.NO_MATCH,
                PassengerRequest.Status.ACCEPTED,
            ],
        ).update(
            status=PassengerRequest.Status.CANCELLED,
            updated_at=timezone.now(),
        )

    if auction is not None:
        intent = auction.driver_intent

        if intent.status in (
            DriverIntent.Status.PENDING,
            DriverIntent.Status.LOCKED,
            DriverIntent.Status.ACTIVE,
        ):
            intent.status = DriverIntent.Status.CANCELLED
            intent.save(update_fields=["status", "updated_at"])

        if auction.status == Auction.Status.ACTIVE:
            expire_auction(auction)

    payload = {
        "trip_id": str(trip.id),
        "cancelled_by": cancelled_by,
    }

    if cancelled_by == "driver":
        for passenger_id in passenger_ids:
            notify_passenger(passenger_id, "trip.cancelled", payload)
    else:
        notify_driver(trip.driver_id, "trip.cancelled", payload)

    return trip


@transaction.atomic
def cancel_trip(trip, user):
    """
    لغو توسط Driver یا Passenger (فقط تا قبل از شروع سفر).

    Driver:    کل Trip لغو می‌شود.
    Passenger: فقط خودش از Trip حذف می‌شود؛ Trip و بقیه می‌مانند.
               اگر آخرین مسافر باشد و پنجره‌ی پیوستن بسته باشد،
               Trip خالی می‌ماند و بنابراین کامل لغو می‌شود.
    لغو تکراری یک مسافر Idempotent است.
    """

    trip, auction = _lock_trip_and_auction(trip.pk)

    if trip.driver_id == user.id:
        if trip.status != Trip.Status.PENDING:
            raise ValueError(
                "فقط سفرهای در انتظار شروع قابل لغو هستند، سفر شروع شده لغو نمی‌گردد."
            )

        return _cancel_whole_trip(trip, auction, "driver")

    trip_passenger = (
        trip.trip_passengers
        .select_for_update()
        .filter(passenger_id=user.id)
        .first()
    )

    if trip_passenger is None:
        raise PermissionError("شما در این سفر حضور ندارید.")

    if trip_passenger.status == TripPassenger.Status.CANCELLED:
        return trip

    if trip.status != Trip.Status.PENDING:
        raise ValueError(
            "فقط سفرهای در انتظار شروع قابل لغو هستند، سفر شروع شده لغو نمی‌گردد."
        )

    trip_passenger.status = TripPassenger.Status.CANCELLED
    trip_passenger.save(update_fields=["status", "updated_at"])

    # مبلغ این مسافر از مجموع سفر کم می‌شود و تسویه‌ی پرداخت‌نشده‌اش حذف.
    remove_pending_settlement(trip, user.id)
    recalculate_trip_total(trip)

    PassengerRequest.objects.filter(
        passenger_id=user.id,
        status__in=[
            PassengerRequest.Status.PENDING,
            PassengerRequest.Status.MATCHED,
            PassengerRequest.Status.NO_MATCH,
            PassengerRequest.Status.ACCEPTED,
        ],
    ).update(
        status=PassengerRequest.Status.CANCELLED,
        updated_at=timezone.now(),
    )

    remaining = _active_passenger_ids(trip)

    if not remaining and not _joining_open(auction):
        return _cancel_whole_trip(trip, auction, "passenger")

    payload = _counts_payload(trip, auction)

    notify_driver(trip.driver_id, "trip.passenger_left", payload)

    for passenger_id in remaining:
        notify_passenger(passenger_id, "trip.passenger_left", payload)

    if _joining_open(auction):
        _notify_joining_updated(auction, trip)

    return trip


@transaction.atomic
def cancel_empty_trip(trip_pk):
    """
    Trip PENDING که هیچ مسافر فعالی ندارد را لغو می‌کند
    (وقتی پنجره‌ی پیوستن بدون مسافر جدید بسته شد).
    """

    trip, auction = _lock_trip_and_auction(trip_pk)

    if trip.status != Trip.Status.PENDING or _active_passengers(trip).exists():
        return trip

    return _cancel_whole_trip(trip, auction, "system")

# ============================================================
# Navigation
# ============================================================

def build_navigation_url(provider, destination):
    """
    ساخت Deep Link برای باز کردن مسیریابی خارجی.

    provider:
        google
        neshan

    destination:
        {
            "latitude": ...,
            "longitude": ...
        }
    """

    provider = provider.lower().strip()

    latitude = destination["latitude"]
    longitude = destination["longitude"]

    if provider == "google":
        params = urlencode({
            "api": "1",
            "destination": f"{latitude},{longitude}",
        })

        return f"https://www.google.com/maps/dir/?{params}"

    if provider == "neshan":
        return (
            "neshan://"
            f"?destination={latitude},{longitude}"
        )

    raise ValueError(
        "Unsupported navigation provider."
    )

# ============================================================
# Admin Trip Report
# ============================================================

_DIGITS = str.maketrans(
    "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
    "01234567890123456789",
)

# نام فیلد مرتب‌سازی (فرانت) → مسیر واقعی در ORM
ADMIN_ORDERING_PATHS = {
    "created_at": "created_at",
    "updated_at": "updated_at",
    "started_at": "started_at",
    "ended_at": "ended_at",
    "status": "status",
    "final_fare": "final_fare",
    "discount_percent": "auction__discount_percent",
    "passenger_count": "passenger_count",
    "driver_phone": "driver__phone_number",
}


def _normalize_text(value):
    """ارقام فارسی/عربی → انگلیسی، ی/ک عربی → فارسی."""
    return (
        value.translate(_DIGITS)
        .replace("ي", "ی")
        .replace("ك", "ک")
        .strip()
    )


def _count_subquery(queryset, group_field):
    """شمارش بدون join و بدون GROUP BY روی Trip اصلی."""
    return Coalesce(
        Subquery(
            queryset.order_by()
            .values(group_field)
            .annotate(c=Count("pk"))
            .values("c")[:1],
            output_field=IntegerField(),
        ),
        Value(0),
    )


def _search_q(term):
    """
    یک term در این فیلدها جستجو می‌شود:
    شناسه سفر/حراج/Intent، شماره و نام راننده، پلاک راننده،
    شماره و نام و شناسه مسافران.
    """
    phone_term = term
    if term.isdigit():
        phone_term = term.lstrip("0") or term  # 0912... و +98912... هر دو پیدا شوند

    passenger_trip_ids = TripPassenger.objects.filter(
        Q(passenger__phone_number__icontains=phone_term)
        | Q(passenger__first_name__icontains=term)
        | Q(passenger__last_name__icontains=term)
        | Q(passenger__id__icontains=term)
    ).values("trip_id")

    return (
        Q(id__icontains=term)
        | Q(driver__phone_number__icontains=phone_term)
        | Q(driver__first_name__icontains=term)
        | Q(driver__last_name__icontains=term)
        | Q(driver__driver_profile__vehicle_plate__icontains=term)
        | Q(auction__id__icontains=term)
        | Q(auction__driver_intent__id__icontains=term)
        | Q(id__in=passenger_trip_ids)
    )


def _filtered_queryset(
    *,
    search=None,
    status=None,
    auction_status=None,
    driver_id=None,
    passenger_id=None,
    created_from=None,
    created_to=None,
    started_from=None,
    started_to=None,
    min_fare=None,
    max_fare=None,
    min_discount=None,
    max_discount=None,
    has_passengers=None,
    ordering="-created_at",
):
    """
    هستهٔ مشترک list و export: فیلتر + مرتب‌سازی.
    هیچ join چندرکوردی‌ای ندارد، پس distinct لازم نیست.
    """

    qs = Trip.objects.annotate(
        passenger_count=_count_subquery(
            TripPassenger.objects.filter(trip=OuterRef("pk")),
            "trip",
        )
    )

    # جستجو: هر کلمه باید جایی match شود (AND بین کلمات، OR بین فیلدها)
    if search:
        for term in _normalize_text(search).split():
            qs = qs.filter(_search_q(term))

    if status:
        qs = qs.filter(status__in=status)

    if auction_status:
        qs = qs.filter(auction__status=auction_status)

    if driver_id:
        qs = qs.filter(driver_id=driver_id)

    if passenger_id:
        qs = qs.filter(
            id__in=TripPassenger.objects.filter(
                passenger_id=passenger_id
            ).values("trip_id")
        )

    if created_from:
        qs = qs.filter(created_at__date__gte=created_from)
    if created_to:
        qs = qs.filter(created_at__date__lte=created_to)

    if started_from:
        qs = qs.filter(started_at__date__gte=started_from)
    if started_to:
        qs = qs.filter(started_at__date__lte=started_to)

    if min_fare is not None:
        qs = qs.filter(final_fare__gte=min_fare)
    if max_fare is not None:
        qs = qs.filter(final_fare__lte=max_fare)

    if min_discount is not None:
        qs = qs.filter(auction__discount_percent__gte=min_discount)
    if max_discount is not None:
        qs = qs.filter(auction__discount_percent__lte=max_discount)

    if has_passengers is True:
        qs = qs.filter(passenger_count__gt=0)
    elif has_passengers is False:
        qs = qs.filter(passenger_count=0)

    # مرتب‌سازی امن؛ null ها همیشه آخر؛ tie-breaker برای pagination پایدار
    ordering = ordering or "-created_at"
    desc = ordering.startswith("-")
    path = ADMIN_ORDERING_PATHS.get(
        ordering.lstrip("-"), "created_at"
    )
    expr = (
        F(path).desc(nulls_last=True)
        if desc
        else F(path).asc(nulls_last=True)
    )

    return qs.order_by(expr, "-created_at", "id")


def get_admin_trip_report(**filters):
    """queryset گزارش کامل برای JSON (با همهٔ روابط)."""

    return (
        _filtered_queryset(**filters)
        .select_related(
            "driver",
            "auction",
            "auction__driver_intent",
            "auction__driver_intent__driver",
            "auction__time_window",
            "auction__region_rule",
        )
        .prefetch_related(
            "trip_passengers__passenger",
            "trip_passengers__auction_offer",
            "auction__offers__passenger",
            "auction__offers__passenger_request__passenger",
        )
    )


def get_admin_trip_export_queryset(**filters):
    """queryset سبک‌تر برای CSV."""

    return (
        _filtered_queryset(**filters)
        .select_related(
            "driver",
            "driver__driver_profile",
            "auction",
        )
        .prefetch_related("trip_passengers__passenger")
        .annotate(
            offer_count=_count_subquery(
                AuctionOffer.objects.filter(
                    auction_id=OuterRef("auction_id")
                ),
                "auction_id",
            ),
            accepted_offer_count=_count_subquery(
                AuctionOffer.objects.filter(
                    auction_id=OuterRef("auction_id"),
                    status=AuctionOffer.Status.ACCEPTED,
                ),
                "auction_id",
            ),
        )
    )
