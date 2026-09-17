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

from .models import Auction, AuctionOffer, DailyQuota

# ---------------------------------------------------------------------------
# ثابت‌های موقت Auction
# ---------------------------------------------------------------------------

MAX_DISCOUNT_PERCENT = 30.00
DEFAULT_AUCTION_DURATION_MINUTES = 10
DEFAULT_DAILY_QUOTA = 3


def _get_or_create_daily_quota(driver) -> DailyQuota:
    """
    گرفتن یا ساخت سهمیه روز جاری راننده.
    """

    today = timezone.localdate()

    quota, _created = DailyQuota.objects.get_or_create(
        driver=driver,
        date=today,
        defaults={
            "max_auctions": DEFAULT_DAILY_QUOTA,
            "used_auctions": 0,
        },
    )

    return quota


def check_and_consume_daily_quota(driver) -> DailyQuota:
    """
    بررسی و مصرف یک واحد از سهمیه روزانه Auction راننده.
    """

    with transaction.atomic():

        # قفل کردن سهمیه برای جلوگیری از Race Condition.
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
            # ساخت سهمیه در صورت نبود رکورد امروز.
            quota = _get_or_create_daily_quota(driver)

            # واکشی مجدد با قفل دیتابیس.
            quota = (
                DailyQuota.objects
                .select_for_update()
                .get(pk=quota.pk)
            )

        # بررسی باقی‌مانده سهمیه.
        if quota.remaining <= 0:
            raise EligibilityError(
                "سهمیه روزانه Auction این راننده به پایان رسیده است."
            )

        # مصرف یک واحد سهمیه.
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

    # بررسی سقف تخفیف.
    if discount_percent > MAX_DISCOUNT_PERCENT:
        raise EligibilityError(
            f"تخفیف نمی‌تواند بیشتر از "
            f"{MAX_DISCOUNT_PERCENT}٪ باشد."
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
            or DEFAULT_AUCTION_DURATION_MINUTES
    )

    now = timezone.now()

    # ساخت Auction فعال.
    auction = Auction.objects.create(
        driver_intent=driver_intent,
        discount_percent=discount_percent,
        status=Auction.Status.ACTIVE,
        activated_at=now,
        expires_at=now + timedelta(minutes=duration),
    )

    return auction


@transaction.atomic
def expire_auction(auction: Auction) -> Auction:
    """
    منقضی کردن یک Auction فعال.
    """

    # قفل کردن Auction برای جلوگیری از تغییر همزمان.
    auction = (
        Auction.objects
        .select_for_update()
        .get(pk=auction.pk)
    )

    # فقط Auction فعال قابل انقضا است.
    if auction.status != Auction.Status.ACTIVE:
        raise InvalidStateTransitionError(
            f"Auction در وضعیت «{auction.status}» "
            "قابل انقضا نیست."
        )

    # تغییر وضعیت به EXPIRED.
    auction.status = Auction.Status.EXPIRED

    auction.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    return auction


def expire_due_auctions() -> int:
    """
    منقضی کردن تمام Auctionهایی که زمانشان تمام شده است.
    """

    now = timezone.now()

    due_auctions = Auction.objects.filter(
        status=Auction.Status.ACTIVE,
        expires_at__lte=now,
    )

    count = due_auctions.update(
        status=Auction.Status.EXPIRED,
        updated_at=now,
    )

    return count


@transaction.atomic
def accept_auction(
        auction: Auction,
        passenger,
        compatibility_score=None,
) -> AuctionOffer:
    """
    قبول کردن یک Auction توسط Passenger.

    Passenger قیمت جدیدی پیشنهاد نمی‌دهد.

    Passenger فقط می‌گوید:
        «این سفر با همین تخفیفی که Driver تعیین کرده را قبول دارم.»

    در صورت موفقیت:
        AuctionOffer → ACCEPTED
        Auction → CLOSED
    """

    # قفل کردن Auction برای جلوگیری از Accept همزمان.
    auction = (
        Auction.objects
        .select_for_update()
        .get(pk=auction.pk)
    )

    # فقط Auction فعال قابل قبول است.
    if auction.status != Auction.Status.ACTIVE:
        raise InvalidStateTransitionError(
            f"Auction در وضعیت «{auction.status}» "
            "قابل قبول نیست."
        )

    # بررسی اینکه Passenger قبلاً این Auction را قبول نکرده باشد.
    existing_offer = AuctionOffer.objects.filter(
        auction=auction,
        passenger=passenger,
    ).first()

    if existing_offer is not None:
        raise InvalidStateTransitionError(
            "شما قبلاً برای این Auction تصمیم ثبت کرده‌اید."
        )

    # ثبت قبول Passenger.
    offer = AuctionOffer.objects.create(
        auction=auction,
        passenger=passenger,
        compatibility_score=compatibility_score,
        status=AuctionOffer.Status.ACCEPTED,
    )

    # بعد از قبول Passenger، Trip واقعی ساخته می‌شود.
    from apps.trip.services import create_trip_from_accepted_offer

    create_trip_from_accepted_offer(offer)

    # چون Passenger پیشنهاد را قبول کرده، Auction بسته می‌شود.
    auction.status = Auction.Status.CLOSED

    auction.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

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
