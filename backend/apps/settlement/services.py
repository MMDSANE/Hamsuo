"""
Settlement Services
===================

مسئولیت‌ها:
    1. محاسبه کرایه بر اساس فاصله مسیر و fare_per_km (از Policy) + تخفیف Auction
    2. ثبت Payment و علامت‌گذاری پرداخت
    3. اعمال Refund بر اساس RefundPolicy فعال

طبق قانون Policy پروژه، نرخ کرایه (fare_per_km) Hardcode نیست و از
apps.policy.services خوانده می‌شود؛ مدیر سیستم آن را از همان API
تنظیمات Policy موجود (PolicySetting) تغییر می‌دهد — endpoint جدیدی
برای این کار لازم نبود.

این فایل عمداً به‌جای خواندن مستقیم از Trip/DriverIntent/Auction،
ورودی‌های لازم (driver_intent، discount_percent، زمان تکمیل Trip) را
به‌صورت پارامتر می‌گیرد، چون فیلدهای دقیق مدل Trip در این مرحله در
دسترس نبود. نقطه‌ی اتصال واقعی (صدا زدن create_settlement_for_trip از
داخل trip.services.complete_trip) باید در قدم بعد، با دیدن فایل واقعی
apps/trip/services.py انجام شود.
"""

from decimal import ROUND_HALF_UP, Decimal

from django.db import transaction
from django.utils import timezone

from apps.policy.services import get_fare_per_km
from core.exceptions import BusinessLogicError, EligibilityError
from core.utils import haversine_meters

from .models import Payment, RefundPolicy, Settlement

TWO_PLACES = Decimal("0.01")


def calculate_distance_km(driver_intent) -> Decimal:
    meters = haversine_meters(
        driver_intent.origin_point,
        driver_intent.destination_point,
    )

    return (Decimal(meters) / Decimal("1000")).quantize(
        TWO_PLACES, rounding=ROUND_HALF_UP
    )


def calculate_fare(driver_intent, discount_percent) -> Decimal:
    """
    کرایه نهایی = فاصله (کیلومتر) × نرخ هر کیلومتر (Policy) × (۱ − تخفیف).

    discount_percent همان مقداری است که روی Auction ثبت شده (۰ تا ۱۰۰).
    """

    distance_km = calculate_distance_km(driver_intent)
    base_fare = distance_km * get_fare_per_km()

    discount_ratio = Decimal(discount_percent) / Decimal("100")
    final_fare = base_fare * (Decimal("1") - discount_ratio)

    return final_fare.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def preview_fare(origin_point, destination_point):
    """
    پیش‌نمایش کرایه قبل از ساخت Intent/Auction — برای نشان دادن قیمت پایه
    به راننده، پیش از اینکه خودش تخفیف را انتخاب کند (مثل اسنپ).

    origin_point/destination_point فقط باید ویژگی‌های x/y داشته باشند
    (همان GeoDjango Point)؛ هیچ رکوردی در دیتابیس لازم/ساخته نمی‌شود.

    خروجی: (base_fare, max_discount_percent)
        base_fare            → کرایه بدون تخفیف
        max_discount_percent → سقفی که راننده اجازه دارد تا آن تخفیف بزند
                               (طبق Policy: سراسری + منطقه‌ای در همان لحظه)

    اگر به‌خاطر ساعت/منطقه اصلاً حراج مجاز نباشد، همان EligibilityError
    از check_auction_allowed بالا می‌آید (caller باید مدیریت کند).
    """

    from types import SimpleNamespace

    from apps.policy.services import check_auction_allowed

    intent_like = SimpleNamespace(
        origin_point=origin_point,
        destination_point=destination_point,
    )

    base_fare = calculate_fare(intent_like, discount_percent=0)
    decision = check_auction_allowed(intent_like)

    return base_fare, decision.max_discount_percent


@transaction.atomic
def create_settlements_for_trip(
    trip,
    driver_intent=None,
    discount_percent=None,
) -> list:
    """
    برای هر مسافر فعال Trip (لغوشده‌ها نه) یک Settlement می‌سازد.
    هر مسافر کل کرایه‌ی تخفیف‌خورده‌ی Trip را جداگانه می‌پردازد.
    تکرار صدا زدن، Settlement تکراری نمی‌سازد.
    """

    from apps.trip.models import TripPassenger

    if trip.final_fare is None:
        if driver_intent is None or discount_percent is None:
            raise BusinessLogicError("قیمت نهایی Trip مشخص نشده است.")

        trip.final_fare = calculate_fare(driver_intent, discount_percent)
        trip.save(update_fields=["final_fare", "updated_at"])

    passenger_ids = (
        trip.trip_passengers
        .exclude(status=TripPassenger.Status.CANCELLED)
        .values_list("passenger_id", flat=True)
    )

    settlements = []

    for passenger_id in passenger_ids:
        settlement, _ = Settlement.objects.get_or_create(
            trip=trip,
            passenger_id=passenger_id,
            defaults={
                "amount": trip.final_fare,
                "status": Settlement.Status.PENDING,
            },
        )
        settlements.append(settlement)

    return settlements


@transaction.atomic
def record_payment(settlement: Settlement, method: str, amount=None) -> Payment:
    """
    ثبت یک Payment برای Settlement (در وضعیت PENDING).

    amount پیش‌فرض همان settlement.amount است؛ فقط برای موارد خاص
    (مثلاً پرداخت جزئی) می‌توان مقدار متفاوت داد.
    """

    payment = Payment.objects.create(
        trip=settlement.trip,
        passenger=settlement.passenger,
        amount=amount if amount is not None else settlement.amount,
        method=method,
        status=Payment.Status.PENDING,
    )

    return payment


@transaction.atomic
def mark_payment_paid(payment: Payment, paid_at=None) -> Payment:
    """
    علامت‌گذاری Payment به‌عنوان پرداخت‌شده و SETTLED کردن Settlement مرتبط.
    """

    payment.status = Payment.Status.PAID
    payment.paid_at = paid_at or timezone.now()
    payment.full_clean()
    payment.save(update_fields=["status", "paid_at"])

    settlement = Settlement.objects.filter(
        trip=payment.trip,
        passenger=payment.passenger,
        status=Settlement.Status.PENDING,
    ).first()

    if settlement is not None:
        settlement.payment = payment
        settlement.status = Settlement.Status.SETTLED
        settlement.save(update_fields=["payment", "status", "updated_at"])

    return payment


def mark_payment_failed(payment: Payment) -> Payment:
    payment.status = Payment.Status.FAILED
    payment.save(update_fields=["status"])
    return payment


def get_applicable_refund_policy(elapsed_hours) -> RefundPolicy | None:
    """
    از بین RefundPolicyهای فعالی که هنوز منقضی نشده‌اند
    (elapsed_hours <= valid_hours_after_trip)، سخاوتمندترین
    (بیشترین max_refund_percent) انتخاب می‌شود.

    اگر هیچ‌کدام معتبر نباشند، None برمی‌گردد.
    """

    candidates = RefundPolicy.objects.filter(
        is_active=True,
        valid_hours_after_trip__gte=elapsed_hours,
    ).order_by("-max_refund_percent")

    return candidates.first()


@transaction.atomic
def request_refund(settlement: Settlement, trip_completed_at, at=None) -> Settlement:
    """
    درخواست Refund برای یک Settlement که قبلاً SETTLED شده است.

    اگر هیچ RefundPolicy فعالی در بازه‌ی زمانی معتبر نباشد، EligibilityError.
    """

    if settlement.status not in (
        Settlement.Status.SETTLED,
        Settlement.Status.PARTIALLY_REFUNDED,
    ):
        raise BusinessLogicError(
            f"Settlement در وضعیت «{settlement.status}» قابل Refund نیست."
        )

    now = at or timezone.now()
    elapsed_hours = (now - trip_completed_at).total_seconds() / 3600

    policy = get_applicable_refund_policy(elapsed_hours)

    if policy is None:
        raise EligibilityError(
            "هیچ قانون Refund فعالی برای این بازه زمانی وجود ندارد."
        )

    refund_amount = (
        settlement.amount * policy.max_refund_percent / Decimal("100")
    ).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)

    refund_amount = min(refund_amount, settlement.amount)

    settlement.refund_policy = policy
    settlement.refund_amount = refund_amount
    settlement.status = (
        Settlement.Status.REFUNDED
        if refund_amount == settlement.amount
        else Settlement.Status.PARTIALLY_REFUNDED
    )

    settlement.full_clean()
    settlement.save(
        update_fields=["refund_policy", "refund_amount", "status", "updated_at"]
    )

    return settlement
