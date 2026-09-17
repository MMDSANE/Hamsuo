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

from apps.auction.models import AuctionOffer
from apps.intent.services import complete_intent

from .models import Trip, TripPassenger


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
    trip = Trip.objects.create(
        auction=auction,
        driver=driver,
        status=Trip.Status.PENDING,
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

    Flow:

        PENDING
           ↓
        ONGOING

    فقط Tripهای PENDING می‌توانند شروع شوند.
    """

    # Trip را قفل می‌کنیم تا دو درخواست همزمان نتوانند
    # آن را همزمان Start کنند.
    trip = (
        Trip.objects
        .select_for_update()
        .get(pk=trip.pk)
    )

    # Trip فقط از حالت PENDING می‌تواند شروع شود.
    if trip.status != Trip.Status.PENDING:
        raise ValueError(
            "Only a pending trip can be started."
        )

    # زمان شروع واقعی سفر را ثبت می‌کنیم.
    trip.started_at = timezone.now()

    # وضعیت Trip را به ONGOING تغییر می‌دهیم.
    trip.status = Trip.Status.ONGOING

    # فقط فیلدهای تغییرکرده را ذخیره می‌کنیم.
    trip.save(
        update_fields=[
            "status",
            "started_at",
            "updated_at",
        ]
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

    Flow:

        ONGOING
           ↓
       COMPLETED
           ↓
    complete_intent()

    نکته:
    Trip.auction می‌تواند NULL باشد.
    بنابراین Trip را جداگانه با select_for_update قفل می‌کنیم
    تا PostgreSQL روی nullable JOIN خطا ندهد.
    """

    # فقط خود Trip را قفل می‌کنیم.
    # چون auction می‌تواند NULL باشد، نباید آن را همراه با
    # select_related در همین Query قفل کنیم.
    trip = (
        Trip.objects
        .select_for_update()
        .get(pk=trip.pk)
    )

    # فقط Trip در حال انجام می‌تواند Complete شود.
    if trip.status != Trip.Status.ONGOING:
        raise ValueError(
            "Only an ongoing trip can be completed."
        )

    # زمان پایان واقعی سفر را ثبت می‌کنیم.
    trip.ended_at = timezone.now()

    # وضعیت Trip را به COMPLETED تغییر می‌دهیم.
    trip.status = Trip.Status.COMPLETED

    # تغییرات Trip را ذخیره می‌کنیم.
    trip.save(
        update_fields=[
            "status",
            "ended_at",
            "updated_at",
        ]
    )

    # اگر Trip از مسیر HAMSUO و یک Auction ساخته شده باشد،
    # DriverIntent مربوط به آن را نیز کامل می‌کنیم.
    if trip.auction_id:
        # Auction را جداگانه دریافت می‌کنیم.
        auction = (
            trip.auction
        )

        # Intent مربوط به Auction را دریافت می‌کنیم.
        intent = auction.driver_intent

        # وضعیت Intent را نیز به COMPLETED منتقل می‌کنیم.
        complete_intent(intent)

    return trip

