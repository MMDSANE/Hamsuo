"""
Intent Services
===============

این فایل تمام منطق Business Logic مربوط به DriverIntent را در بر می‌گیرد.
طبق اصل معماری Hamsuo، این منطق نباید در View یا Model قرار بگیرد؛
View فقط این توابع را صدا می‌زند.

زنجیره وضعیت (Status) یک Intent به این شکل است:

    PENDING → LOCKED → ACTIVE → COMPLETED

بعد از ACTIVE شدن Intent، یک Auction فعال نیز برای آن ساخته می‌شود:

    DriverIntent → Auction → Matching
"""

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.auction.models import AuctionOffer
from apps.auction.services import create_auction, expire_auction
from apps.matching.models import PassengerRequest
from apps.policy.services import (
    get_min_driver_rating,
    get_min_trip_distance_meters,
)
from core.exceptions import (
    EligibilityError,
    InvalidStateTransitionError,
)
from core.utils import haversine_meters

from .models import DriverIntent, LockedDestination


# ---------------------------------------------------------------------------
# قوانین Eligibility
# ---------------------------------------------------------------------------
# حداقل امتیاز راننده و حداقل فاصله مسیر از اپ policy خوانده می‌شوند:
#   get_min_driver_rating()
#   get_min_trip_distance_meters()
# ---------------------------------------------------------------------------


def _get_active_statuses():
    """
    وضعیت‌هایی که یعنی راننده در حال حاضر یک Intent «در جریان» دارد.
    """

    return [
        DriverIntent.Status.PENDING,
        DriverIntent.Status.LOCKED,
        DriverIntent.Status.ACTIVE,
    ]


def create_driver_intent(
    driver,
    origin_point,
    destination_point,
):
    """
    ایجاد Intent جدید برای راننده.

    در این مرحله Intent هنوز PENDING است و هنوز وارد Auction نشده است.
    """

    # فقط کاربران با نقش Driver می‌توانند Intent ایجاد کنند.
    if driver.role != User.Role.DRIVER:
        raise EligibilityError(
            "فقط کاربران با نقش راننده می‌توانند مسیر ثبت کنند."
        )

    # راننده باید حداقل امتیاز موردنیاز را داشته باشد.
    if driver.driver_profile.rating < get_min_driver_rating():
        raise EligibilityError(
            "امتیاز راننده برای ثبت این نوع سفر کافی نیست. "
            f"حداقل امتیاز موردنیاز "
            f"{get_min_driver_rating().normalize():f} از 5 است."
        )

    # شماره تلفن راننده باید تأیید شده باشد.
    if not driver.is_phone_verified:
        raise EligibilityError(
            "شماره تلفن راننده تایید نشده است و نمی‌تواند Intent ایجاد کند."
        )

    # محاسبه فاصله واقعی مبدأ تا مقصد.
    distance_meters = haversine_meters(
        origin_point,
        destination_point,
    )

    # جلوگیری از ثبت مسیرهای بسیار کوتاه.
    if distance_meters < get_min_trip_distance_meters():
        raise EligibilityError(
            "فاصله مبدأ تا مقصد بسیار کم است و قابل ثبت "
            "به‌عنوان Intent نیست."
        )

    # هر راننده در هر لحظه فقط می‌تواند یک Intent در جریان داشته باشد.
    has_active_intent = DriverIntent.objects.filter(
        driver=driver,
        status__in=_get_active_statuses(),
    ).exists()

    if has_active_intent:
        raise EligibilityError(
            "شما در حال حاضر یک Intent فعال دارید و "
            "نمی‌توانید Intent جدید ثبت کنید."
        )

    return DriverIntent.objects.create(
        driver=driver,
        origin_point=origin_point,
        destination_point=destination_point,
        status=DriverIntent.Status.PENDING,
    )


@transaction.atomic
def lock_destination(intent: DriverIntent):
    """
    مرحله ۲: قفل کردن مقصد.

    این عملیات Atomic است تا ایجاد LockedDestination و تغییر وضعیت
    Intent همیشه با هم انجام شوند.

    select_for_update نیز از Race Condition در درخواست‌های همزمان
    جلوگیری می‌کند.
    """

    intent = DriverIntent.objects.select_for_update().get(
        pk=intent.pk,
    )

    # فقط Intentهای PENDING قابلیت Lock شدن دارند.
    if intent.status != DriverIntent.Status.PENDING:
        raise InvalidStateTransitionError(
            f"Intent در وضعیت «{intent.status}» قابل Lock شدن نیست. "
            "فقط Intentهای PENDING قابل Lock هستند."
        )

    # جلوگیری از ایجاد Lock تکراری.
    if hasattr(intent, "locked_destination"):
        raise InvalidStateTransitionError(
            "این Intent قبلاً Lock شده است."
        )

    # ایجاد رکورد رسمی LockedDestination.
    LockedDestination.objects.create(
        driver_intent=intent,
        locked_point=intent.destination_point,
    )

    # تغییر وضعیت Intent به LOCKED.
    intent.status = DriverIntent.Status.LOCKED
    intent.locked_at = timezone.now()

    intent.save(
        update_fields=[
            "status",
            "locked_at",
            "updated_at",
        ]
    )

    return intent


def check_eligibility(intent: DriverIntent) -> bool:
    """
    مرحله ۳: بررسی واجد شرایط بودن Intent برای فعال شدن.

    در صورت رد شدن هر شرط، Exception مناسب پرتاب می‌شود.
    """

    # Intent باید در وضعیت LOCKED باشد.
    if intent.status != DriverIntent.Status.LOCKED:
        raise InvalidStateTransitionError(
            f"Intent در وضعیت «{intent.status}» قابل بررسی "
            "Eligibility نیست. فقط Intentهای LOCKED قابل بررسی هستند."
        )

    # راننده باید شماره تلفن تأییدشده داشته باشد.
    if not intent.driver.is_phone_verified:
        raise EligibilityError(
            "شماره تلفن راننده تایید نشده است و "
            "Intent نمی‌تواند فعال شود."
        )

    # راننده باید حداقل امتیاز موردنیاز را داشته باشد.
    if intent.driver.driver_profile.rating < get_min_driver_rating():
        raise EligibilityError(
            "امتیاز راننده برای ثبت این نوع سفر کافی نیست. "
            f"حداقل امتیاز موردنیاز "
            f"{get_min_driver_rating().normalize():f} از 5 است."
        )

    return True


@transaction.atomic
def activate_intent(
    intent: DriverIntent,
    discount_percent: float,
    duration_minutes: int | None = None,
    max_passengers: int | None = None,
):
    """
    مرحله ۴: فعال‌سازی Intent و ایجاد Auction.

    این مرحله عمداً به‌صورت یک Transaction انجام می‌شود:

        LOCKED Intent
            ↓
        Eligibility
            ↓
        Intent = ACTIVE
            ↓
        Auction = ACTIVE

    اگر ساخت Auction به هر دلیلی شکست بخورد، تغییر وضعیت Intent نیز
    Rollback می‌شود و Intent در وضعیت LOCKED باقی می‌ماند.
    """

    # قفل کردن Intent برای جلوگیری از فعال‌سازی همزمان.
    intent = DriverIntent.objects.select_for_update().get(
        pk=intent.pk,
    )

    # بررسی Eligibility قبل از فعال‌سازی.
    check_eligibility(intent)

    # تغییر وضعیت Intent به ACTIVE.
    intent.status = DriverIntent.Status.ACTIVE

    intent.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    # بعد از فعال شدن Intent، Auction مربوط به آن ساخته می‌شود.
    create_auction(
        driver_intent=intent,
        discount_percent=discount_percent,
        duration_minutes=duration_minutes,
        max_passengers=max_passengers,
    )

    return intent


@transaction.atomic
def complete_intent(intent: DriverIntent):
    """
    مرحله پایانی: علامت‌گذاری Intent به‌عنوان تکمیل‌شده.

    این تابع معمولاً باید از اپ trip صدا زده شود،
    زمانی که سفر مرتبط با Intent به پایان رسیده است.
    """

    # قفل کردن Intent برای جلوگیری از تغییر همزمان.
    intent = DriverIntent.objects.select_for_update().get(
        pk=intent.pk,
    )

    # فقط Intentهای ACTIVE قابلیت تکمیل شدن دارند.
    if intent.status != DriverIntent.Status.ACTIVE:
        raise InvalidStateTransitionError(
            f"Intent در وضعیت «{intent.status}» قابل تکمیل شدن نیست. "
            "فقط Intentهای ACTIVE قابل تکمیل هستند."
        )

    # تغییر وضعیت به COMPLETED.
    intent.status = DriverIntent.Status.COMPLETED

    intent.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    return intent


@transaction.atomic
def cancel_intent(intent: DriverIntent):
    """
    لغو کردن مسیر توسط راننده.

    مسیرهای PENDING / LOCKED / ACTIVE در صورت نداشتن
    سفر پذیرفته‌شده قابل لغو هستند.

    اگر مسافر پیشنهاد را پذیرفته باشد، مسیر دیگر قابل لغو نیست؛
    چون برای آن یک Trip ایجاد شده و لغو مسیر به‌تنهایی باعث
    بلاتکلیف شدن مسافر می‌شود.
    """

    # قفل کردن Intent برای جلوگیری از تغییر همزمان.
    intent = DriverIntent.objects.select_for_update().get(
        pk=intent.pk,
    )

    # فقط مسیرهای در جریان قابلیت لغو شدن دارند.
    if intent.status not in _get_active_statuses():
        raise InvalidStateTransitionError(
            f"مسیر در وضعیت «{intent.status}» قابل لغو شدن نیست. "
            "فقط مسیرهای در جریان قابل لغو هستند."
        )

    # اگر مسافر پیشنهاد را پذیرفته باشد، راننده دیگر نمی‌تواند
    # مسیر را به‌تنهایی لغو کند.
    has_accepted_offer = AuctionOffer.objects.filter(
        auction__driver_intent=intent,
        status=AuctionOffer.Status.ACCEPTED,
    ).exists()

    if has_accepted_offer:
        raise InvalidStateTransitionError(
            "این مسیر دارای سفر پذیرفته‌شده است و دیگر قابل لغو نیست."
        )

    # تغییر وضعیت مسیر به CANCELLED.
    intent.status = DriverIntent.Status.CANCELLED

    intent.save(
        update_fields=[
            "status",
            "updated_at",
        ]
    )

    # اگر مسیر یک Auction فعال دارد، آن هم باید Expire شود؛
    # وگرنه با اینکه مسیر لغو شده، Auction همچنان فعال می‌ماند.
    auction = getattr(intent, "auction", None)

    if auction is not None and auction.status == auction.Status.ACTIVE:

        # درخواست‌هایی که برای این Auction پیشنهاد دریافت کرده‌اند.
        affected_request_ids = list(
            AuctionOffer.objects.filter(
                auction=auction,
            ).values_list(
                "passenger_request_id",
                flat=True,
            ).distinct()
        )

        expire_auction(auction)

        # اگر PassengerRequest دیگر هیچ پیشنهاد فعالی نداشته باشد،
        # دوباره به NO_MATCH برمی‌گردد.
        for request_id in affected_request_ids:

            if request_id is None:
                continue

            passenger_request = PassengerRequest.objects.filter(
                pk=request_id,
                status=PassengerRequest.Status.MATCHED,
            ).first()

            if passenger_request is None:
                continue

            has_other_active_offer = AuctionOffer.objects.filter(
                passenger_request=passenger_request,
                status=AuctionOffer.Status.PENDING,
            ).exclude(
                auction=auction,
            ).exists()

            if not has_other_active_offer:
                passenger_request.status = PassengerRequest.Status.NO_MATCH

                passenger_request.save(
                    update_fields=[
                        "status",
                        "updated_at",
                    ]
                )

    return intent


def get_active_intent_for_driver(driver):
    """
    برگرداندن Intent فعال فعلی یک راننده.

    اگر Intent فعالی وجود نداشته باشد، None برمی‌گرداند.
    """

    return DriverIntent.objects.filter(
        driver=driver,
        status__in=_get_active_statuses(),
    ).first()


@transaction.atomic
def create_and_activate_intent(
    driver,
    origin_point,
    destination_point,
    discount_percent,
    duration_minutes=None,
    max_passengers=None,
):
    """
    ایجاد، Lock و فعال‌سازی Intent در یک جریان کامل.
    """

    intent = create_driver_intent(
        driver=driver,
        origin_point=origin_point,
        destination_point=destination_point,
    )

    intent = lock_destination(intent)

    intent = activate_intent(
        intent=intent,
        discount_percent=discount_percent,
        duration_minutes=duration_minutes,
        max_passengers=max_passengers,
    )

    return intent
