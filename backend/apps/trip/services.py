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

from django.db import transaction
from django.utils import timezone
from django.db.models import Q
from urllib.parse import urlencode
from apps.auction.models import AuctionOffer
from apps.intent.services import complete_intent
from apps.settlement.services import create_settlement_for_trip
from apps.matching.models import PassengerRequest
from .models import Trip, TripPassenger
from apps.settlement.services import (
    calculate_fare,
    create_settlement_for_trip,
)
from realtime.services import notify_driver, notify_passenger
from apps.auction.services import expire_auction
from apps.intent.models import DriverIntent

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
    existing_trip = (
        Trip.objects
        .filter(auction=auction)
        .first()
    )

    if existing_trip:
        return existing_trip

    # راننده از DriverIntent مربوط به Auction استخراج می‌شود.
    driver = auction.driver_intent.driver

    # Trip اصلی را ایجاد می‌کنیم.
    final_fare = calculate_fare(
        driver_intent=auction.driver_intent,
        discount_percent=auction.discount_percent,
    )

    trip = Trip.objects.create(
        auction=auction,
        driver=driver,
        status=Trip.Status.PENDING,
        final_fare=final_fare,
    )

    # مسافر پذیرفته‌شده را به Trip متصل می‌کنیم.
    TripPassenger.objects.create(
        trip=trip,
        passenger=offer.passenger,
        auction_offer=offer,
        status=TripPassenger.Status.BOOKED,
    )

    return trip


# ============================================================
# Trip Start
# ============================================================


@transaction.atomic
def start_trip(trip):
    """
    Trip را از حالت PENDING به ONGOING منتقل می‌کند.
    """

    trip = (
        Trip.objects
        .select_for_update()
        .get(pk=trip.pk)
    )

    if trip.status != Trip.Status.PENDING:
        raise ValueError(
            "Only a pending trip can be started."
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

    for passenger_id in trip.trip_passengers.values_list("passenger_id", flat=True):
        notify_passenger(
            passenger_id,
            "trip.started",
            {"trip_id": str(trip.id)},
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

        create_settlement_for_trip(
            trip=trip,
            driver_intent=intent,
            discount_percent=auction.discount_percent,
        )

        passenger_ids = list(
            trip.trip_passengers.values_list(
                "passenger_id",
                flat=True,
            )
        )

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

    for passenger_id in trip.trip_passengers.values_list("passenger_id", flat=True):
        notify_passenger(
            passenger_id,
            "trip.completed",
            {
                "trip_id": str(trip.id),
                "final_fare": str(trip.final_fare),
            },
        )

    return trip

# برای مواقعی که یکی از دو طرف برای سفر پشیمان شدند
@transaction.atomic
def cancel_trip(trip, user):
    """
    لغو Trip توسط Driver یا Passenger.

    هرکدام از طرفین که Trip را لغو کند،
    طرف مقابل از طریق Realtime مطلع می‌شود.
    """

    trip = (
        Trip.objects
        .select_for_update()
        .get(pk=trip.pk)
    )

    if trip.status != Trip.Status.PENDING:
        raise ValueError(
            "فقط سفرهای در انتظار شروع قابل لغو هستند، سفر شروع شده لغو نمی‌گردد."
        )

    # مشخص کردن نقش درخواست‌کننده
    if trip.driver_id == user.id:
        cancelled_by = "driver"

    elif trip.trip_passengers.filter(
        passenger_id=user.id
    ).exists():
        cancelled_by = "passenger"

    else:
        raise PermissionError(
            "شما در این سفر حضور ندارید."
        )

    # لغو Trip
    trip.status = Trip.Status.CANCELLED
    trip.ended_at = timezone.now()

    trip.save(
        update_fields=[
            "status",
            "ended_at",
            "updated_at",
        ]
    )

    # لغو PassengerRequestهای مربوط به این سفر
    passenger_ids = list(
        trip.trip_passengers.values_list(
            "passenger_id",
            flat=True,
        )
    )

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

    # لغو Intent و Auction مربوط به سفر
    if trip.auction_id:
        auction = trip.auction
        intent = auction.driver_intent

        if intent.status in (
            DriverIntent.Status.PENDING,
            DriverIntent.Status.LOCKED,
            DriverIntent.Status.ACTIVE,
        ):
            intent.status = DriverIntent.Status.CANCELLED
            intent.save(
                update_fields=[
                    "status",
                    "updated_at",
                ]
            )

        if auction.status == auction.Status.ACTIVE:
            expire_auction(auction)

    # اطلاع به طرف مقابل
    if cancelled_by == "driver":
        for passenger_id in passenger_ids:
            notify_passenger(
                passenger_id,
                "trip.cancelled",
                {
                    "trip_id": str(trip.id),
                    "cancelled_by": "driver",
                },
            )

    else:
        notify_driver(
            trip.driver_id,
            "trip.cancelled",
            {
                "trip_id": str(trip.id),
                "cancelled_by": "passenger",
            },
        )

    return trip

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

def get_admin_trip_report(
        *,
        search=None,
        status=None,
        driver_id=None,
        passenger_id=None,
        created_from=None,
        created_to=None,
        started_from=None,
        started_to=None,
        ordering="-created_at",
):
    """
    گزارش کامل Trip برای Admin.

    این سرویس فقط وظیفه Query و آماده‌سازی داده‌های گزارش را دارد
    و هیچ تغییری در وضعیت یا Business Logic مربوط به Trip ایجاد نمی‌کند.

    قابلیت‌ها:
        - Search
        - Filter by Trip status
        - Filter by Driver
        - Filter by Passenger
        - Filter by creation date
        - Filter by start date
        - Ordering
        - Query Optimization

    اطلاعات مرتبطی که همراه Trip بارگذاری می‌شوند:

        Trip
          ├── Driver
          └── Auction
                └── DriverIntent
                      └── Driver
          └── TripPassengers
                ├── Passenger
                └── AuctionOffer
          └── PassengerRequests مربوط به Auction
    """

    queryset = (
        Trip.objects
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
            "auction__matched_passenger_requests__passenger",
        )
        .distinct()
    )

    # --------------------------------------------------------
    # Search
    # --------------------------------------------------------

    if search:
        search = search.strip()

        queryset = queryset.filter(
            Q(id__icontains=search)
            | Q(driver__phone_number__icontains=search)
            | Q(driver__id__icontains=search)
            | Q(auction__id__icontains=search)
            | Q(auction__driver_intent__id__icontains=search)
            | Q(
                trip_passengers__passenger__phone_number__icontains=search
            )
            | Q(
                trip_passengers__passenger__id__icontains=search
            )
        )

    # --------------------------------------------------------
    # Status Filter
    # --------------------------------------------------------

    if status:
        queryset = queryset.filter(status=status)

    # --------------------------------------------------------
    # Driver Filter
    # --------------------------------------------------------

    if driver_id:
        queryset = queryset.filter(driver_id=driver_id)

    # --------------------------------------------------------
    # Passenger Filter
    # --------------------------------------------------------

    if passenger_id:
        queryset = queryset.filter(
            trip_passengers__passenger_id=passenger_id
        )

    # --------------------------------------------------------
    # Trip Created Date
    # --------------------------------------------------------

    if created_from:
        queryset = queryset.filter(
            created_at__date__gte=created_from
        )

    if created_to:
        queryset = queryset.filter(
            created_at__date__lte=created_to
        )

    # --------------------------------------------------------
    # Trip Started Date
    # --------------------------------------------------------

    if started_from:
        queryset = queryset.filter(
            started_at__date__gte=started_from
        )

    if started_to:
        queryset = queryset.filter(
            started_at__date__lte=started_to
        )

    # --------------------------------------------------------
    # Safe Ordering
    # --------------------------------------------------------

    allowed_ordering_fields = {
        "created_at",
        "updated_at",
        "started_at",
        "ended_at",
        "status",
    }

    if ordering:
        requested_ordering = ordering.strip()

        descending = requested_ordering.startswith("-")
        field_name = (
            requested_ordering[1:]
            if descending
            else requested_ordering
        )

        if field_name in allowed_ordering_fields:
            ordering = (
                f"-{field_name}"
                if descending
                else field_name
            )
        else:
            ordering = "-created_at"
    else:
        ordering = "-created_at"

    return queryset.order_by(ordering)
