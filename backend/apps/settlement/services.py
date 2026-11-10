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

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from django.db import IntegrityError, transaction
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


def passenger_fare_of(trip_passenger, trip=None):
    """
    مبلغ قابل پرداخت یک مسافر (تومان).

    منبع اصلی TripPassenger.fare است (Snapshot لحظه‌ی پیوستن). برای
    سفرهای قدیمی که این فیلد را ندارند، فقط وقتی سفر تک‌مسافره است
    مبلغ کل سفر همان مبلغ مسافر است.
    """

    if trip_passenger.fare is not None:
        return trip_passenger.fare

    trip = trip or trip_passenger.trip

    return trip.final_fare


def ensure_settlement(trip, passenger_id, amount) -> Settlement:
    """
    Settlement مستقل یک مسافر را می‌سازد (Idempotent).

    تسویه‌ی PENDING اگر مبلغش با مبلغ فعلی مسافر فرق داشت اصلاح می‌شود؛
    تسویه‌ی SETTLED/REFUNDED هرگز دست نمی‌خورد.
    """

    settlement, created = Settlement.objects.get_or_create(
        trip=trip,
        passenger_id=passenger_id,
        defaults={
            "amount": amount,
            "status": Settlement.Status.PENDING,
        },
    )

    if (
        not created
        and settlement.status == Settlement.Status.PENDING
        and settlement.amount != amount
    ):
        settlement.amount = amount
        settlement.save(update_fields=["amount", "updated_at"])

    return settlement


def remove_pending_settlement(trip, passenger_id) -> None:
    """مسافری که از سفر خارج می‌شود، تسویه‌ی پرداخت‌نشده‌اش حذف می‌شود."""

    Settlement.objects.filter(
        trip=trip,
        passenger_id=passenger_id,
        status=Settlement.Status.PENDING,
    ).delete()


@transaction.atomic
def create_settlements_for_trip(
    trip,
    driver_intent=None,
    discount_percent=None,
) -> list:
    """
    برای هر مسافر فعال Trip (لغوشده‌ها نه) یک Settlement مستقل می‌سازد.

    مبلغ هر تسویه همان مبلغ خود مسافر است (نه کل سفر). تکرار صدا زدن،
    Settlement تکراری نمی‌سازد. اگر مسافر در طول سفر پرداخت کرده باشد،
    تسویه‌اش به همان پرداخت وصل و SETTLED می‌ماند.
    """

    from apps.trip.models import TripPassenger

    settlements = []

    rows = (
        trip.trip_passengers
        .exclude(status=TripPassenger.Status.CANCELLED)
        .select_related("passenger")
    )

    for tp in rows:
        amount = passenger_fare_of(tp, trip)

        if amount is None:
            if driver_intent is None or discount_percent is None:
                raise BusinessLogicError("قیمت نهایی Trip مشخص نشده است.")

            amount = calculate_fare(driver_intent, discount_percent)
            tp.fare = amount
            tp.save(update_fields=["fare", "updated_at"])

        settlement = ensure_settlement(trip, tp.passenger_id, amount)

        if settlement.status == Settlement.Status.PENDING:
            paid = Payment.objects.filter(
                trip=trip,
                passenger_id=tp.passenger_id,
                status=Payment.Status.PAID,
            ).first()

            if paid is not None:
                settlement.payment = paid
                settlement.status = Settlement.Status.SETTLED
                settlement.save(update_fields=["payment", "status", "updated_at"])

        settlements.append(settlement)

    # مجموع سفر همیشه برابر مجموع مبالغ مسافران است.
    from apps.trip.services import recalculate_trip_total

    recalculate_trip_total(trip)

    return settlements


# ---------------------------------------------------------------------------
# وضعیت مالی (منبع واحد برای مسافر و راننده)
# ---------------------------------------------------------------------------

def _latest_paid(trip, passenger_id):
    return (
        Payment.objects
        .filter(trip=trip, passenger_id=passenger_id, status=Payment.Status.PAID)
        .order_by("-paid_at")
        .first()
    )


def passenger_payment_state(trip, trip_passenger) -> dict:
    """
    وضعیت مالی «یک» مسافر؛ فقط از Backend و فقط برای همان مسافر.

    amount/paid_amount/remaining همگی تومان هستند.
    status: paid | unpaid | pending (تراکنشی در درگاه باز است).
    """

    amount = passenger_fare_of(trip_passenger, trip) or Decimal("0")
    paid = _latest_paid(trip, trip_passenger.passenger_id)

    if paid is not None:
        paid_amount = paid.amount
        status = "paid"
        method = paid.method
        paid_at = paid.paid_at
    else:
        paid_amount = Decimal("0")
        method = None
        paid_at = None
        has_open = Payment.objects.filter(
            trip=trip,
            passenger_id=trip_passenger.passenger_id,
            status=Payment.Status.PENDING,
            authority__isnull=False,
        ).exists()
        status = "pending" if has_open else "unpaid"

    remaining = max(amount - paid_amount, Decimal("0"))

    return {
        "passenger_id": str(trip_passenger.passenger_id),
        "amount": amount,
        "status": status,
        "is_paid": status == "paid",
        "paid_amount": paid_amount,
        "remaining": remaining,
        "method": method,
        "paid_at": paid_at,
        "ref_id": paid.ref_id if paid is not None else None,
    }


def trip_finance(trip, trip_passengers=None) -> dict:
    """
    خلاصه و جزئیات مالی کل سفر (فقط برای راننده/ادمین).

    total = مجموع مبالغ مسافران فعال؛ هیچ مبلغی بین مسافران تقسیم نمی‌شود.
    """

    from apps.trip.models import TripPassenger

    if trip_passengers is None:
        trip_passengers = list(
            trip.trip_passengers
            .exclude(status=TripPassenger.Status.CANCELLED)
            .select_related("passenger")
        )

    rows = []

    for tp in trip_passengers:
        state = passenger_payment_state(trip, tp)
        state["name"] = tp.passenger.full_name or tp.passenger.phone_number
        rows.append(state)

    total = sum((r["amount"] for r in rows), Decimal("0"))
    paid_total = sum((r["paid_amount"] for r in rows), Decimal("0"))
    unpaid_total = sum((r["remaining"] for r in rows), Decimal("0"))

    paid_count = sum(1 for r in rows if r["is_paid"])

    return {
        "total": total,
        "paid_total": paid_total,
        "unpaid_total": unpaid_total,
        "paid_count": paid_count,
        "unpaid_count": len(rows) - paid_count,
        "passengers": rows,
    }


# ---------------------------------------------------------------------------
# تبدیل واحد پول (تنها نقطه‌ی تبدیل تومان ↔ ریال در کل پروژه)
# ---------------------------------------------------------------------------

TOMAN_TO_RIAL = Decimal("10")


def toman_to_rial(amount_toman) -> int:
    """
    داخل Hamsuo همه‌چیز تومان است؛ فقط هنگام ارتباط با درگاه ×۱۰ می‌شود
    و فقط از همین تابع. هیچ جای دیگر نباید ضرب/تقسیم در ۱۰ انجام شود.
    """

    return int(
        (Decimal(amount_toman) * TOMAN_TO_RIAL).quantize(
            Decimal("1"), rounding=ROUND_HALF_UP
        )
    )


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


# ---------------------------------------------------------------------------
# تأیید نهایی پرداخت (Callback درگاه) — Idempotent
# ---------------------------------------------------------------------------

@dataclass
class PaymentCallbackResult:
    success: bool
    message: str
    ref_id: str | None = None
    payment: Payment | None = None


def _payment_paid_message(passenger_name: str) -> str:
    return (
        f"{passenger_name} مبلغ سفر خود را به‌صورت آنلاین پرداخت کرده است. "
        "لطفاً مبلغی از ایشان دریافت نکنید."
    )


def _notify_payment_paid(payment_id) -> None:
    """
    اعلان پرداخت موفق: فقط بعد از Commit و فقط یک‌بار برای هر پرداخت
    (فراخوانی از مسیر «PENDING → PAID» داخل قفل انجام می‌شود).
    """

    from realtime.services import notify_driver, notify_passenger

    payment = (
        Payment.objects
        .select_related("trip", "passenger")
        .get(pk=payment_id)
    )

    passenger_name = payment.passenger.full_name or payment.passenger.phone_number
    message = _payment_paid_message(passenger_name)

    notify_driver(
        payment.trip.driver_id,
        "payment.paid",
        {
            "trip_id": str(payment.trip_id),
            "passenger_id": str(payment.passenger_id),
            "passenger_name": passenger_name,
            "amount": str(payment.amount),
            "paid_at": payment.paid_at.isoformat() if payment.paid_at else None,
            "message": message,
        },
    )

    notify_passenger(
        payment.passenger_id,
        "payment.paid",
        {
            "trip_id": str(payment.trip_id),
            "amount": str(payment.amount),
            "paid_at": payment.paid_at.isoformat() if payment.paid_at else None,
        },
    )


def _fail_if_pending(payment_id) -> None:
    Payment.objects.filter(
        pk=payment_id,
        status=Payment.Status.PENDING,
    ).update(status=Payment.Status.FAILED)


def process_gateway_callback(authority, gateway_status) -> PaymentCallbackResult:
    """
    نتیجه‌ی برگشت از درگاه را پردازش می‌کند.

    - هرگز بر اساس پارامتر Frontend پرداخت را موفق نمی‌کند؛ فقط Verify
      واقعی درگاه با مبلغ ثبت‌شده در دیتابیس معتبر است.
    - Callback تکراری: بدون تغییر وضعیت، بدون اعلان تکراری.
    - لغو/ناموفق: وضعیت FAILED، بدون هیچ اعلان موفقیتی.
    - اثر فقط روی همین Payment/Settlement (همان مسافر و همان سفر) است.
    """

    from apps.settlement.payment_services.zarinpal import ZarinPalService

    if not authority:
        return PaymentCallbackResult(False, "Authority از زرین‌پال دریافت نشد.")

    payment = (
        Payment.objects
        .select_related("trip")
        .filter(authority=authority)
        .first()
    )

    if payment is None:
        return PaymentCallbackResult(
            False, "تراکنش مرتبط با این Authority یافت نشد."
        )

    if payment.status == Payment.Status.PAID:
        return PaymentCallbackResult(
            True, "این تراکنش قبلاً تایید شده است.", payment.ref_id, payment
        )

    if gateway_status != "OK":
        _fail_if_pending(payment.pk)
        return PaymentCallbackResult(
            False, "پرداخت توسط کاربر لغو شد.", payment=payment
        )

    # مبلغ از دیتابیس خوانده می‌شود، نه از درخواست.
    result = ZarinPalService.verify_payment(
        amount=toman_to_rial(payment.amount),
        authority=authority,
    )

    if not result["success"]:
        _fail_if_pending(payment.pk)
        return PaymentCallbackResult(
            False,
            result.get("message", "تایید پرداخت ناموفق بود."),
            payment=payment,
        )

    try:
        with transaction.atomic():
            locked = (
                Payment.objects
                .select_for_update()
                .select_related("trip")
                .get(pk=payment.pk)
            )

            # Callback هم‌زمان/تکراری دیگری زودتر تأیید کرده است.
            if locked.status == Payment.Status.PAID:
                return PaymentCallbackResult(
                    True,
                    "این تراکنش قبلاً تایید شده است.",
                    locked.ref_id,
                    locked,
                )

            locked.status = Payment.Status.PAID
            locked.ref_id = result.get("ref_id")
            locked.paid_at = timezone.now()
            locked.save(update_fields=["status", "ref_id", "paid_at"])

            settlement = (
                Settlement.objects
                .select_for_update()
                .filter(trip=locked.trip, passenger=locked.passenger)
                .first()
            )

            if settlement is None:
                settlement = Settlement(
                    trip=locked.trip,
                    passenger=locked.passenger,
                    amount=locked.amount,
                )

            settlement.payment = locked
            settlement.status = Settlement.Status.SETTLED
            settlement.save()

            payment_id = locked.pk

            transaction.on_commit(lambda: _notify_payment_paid(payment_id))

    except IntegrityError:
        # قید یکتایی «یک پرداخت PAID برای هر سفر و مسافر» فعال شد؛
        # یعنی مسافر قبلاً با تراکنش دیگری پرداخت کرده است.
        _fail_if_pending(payment.pk)
        return PaymentCallbackResult(
            False,
            "این سفر قبلاً پرداخت شده است.",
            payment=payment,
        )

    return PaymentCallbackResult(
        True,
        "پرداخت با موفقیت تایید شد.",
        result.get("ref_id"),
        locked,
    )
