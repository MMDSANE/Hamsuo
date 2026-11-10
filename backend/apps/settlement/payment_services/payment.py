from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from core.exceptions import BusinessLogicError

from apps.trip.models import Trip, TripPassenger
from apps.settlement.models import Payment
from apps.settlement.services import (
    TOMAN_TO_RIAL,  # noqa: F401  (برای سازگاری با importهای قدیمی)
    ensure_settlement,
    passenger_fare_of,
    toman_to_rial,
)

from .zarinpal import ZarinPalService

# Authority درگاه عمر محدود دارد؛ تراکنش باز قدیمی دوباره استفاده نمی‌شود.
AUTHORITY_REUSE_WINDOW = timedelta(minutes=10)


@transaction.atomic
def create_zarinpal_payment(*, trip, passenger, callback_url) -> dict:
    """
    شروع پرداخت آنلاین «همین مسافر» برای «همین سفر».

    مبلغ فقط از Backend (TripPassenger.fare) خوانده می‌شود؛ هیچ مبلغی از
    Frontend پذیرفته نمی‌شود. پرداخت در طول سفر (ONGOING) و بعد از پایان
    (COMPLETED) مجاز است و قواعد هر دو یکسان است.
    """

    trip = (
        Trip.objects
        .select_for_update()
        .get(pk=trip.pk)
    )

    trip_passenger = trip.trip_passengers.filter(
        passenger=passenger,
    ).first()

    if trip_passenger is None:
        raise BusinessLogicError(
            "این مسافر عضو این Trip نیست."
        )

    if trip_passenger.status == TripPassenger.Status.CANCELLED:
        raise BusinessLogicError(
            "این مسافر سفر را لغو کرده است."
        )

    if Payment.objects.filter(
        trip=trip,
        passenger=passenger,
        status=Payment.Status.PAID
    ).exists():
        raise BusinessLogicError(
            "شما قبلاً این سفر را پرداخت کرده‌اید."
        )

    if trip.status not in (
        Trip.Status.ONGOING,
        Trip.Status.COMPLETED,
    ):
        raise BusinessLogicError(
            "پرداخت از زمان شروع سفر امکان‌پذیر است."
        )

    amount_toman = passenger_fare_of(trip_passenger, trip)

    if amount_toman is None or amount_toman <= 0:
        raise BusinessLogicError(
            "مبلغ نهایی Trip مشخص نشده است."
        )

    # تسویه‌ی مستقل همین مسافر (اگر هنوز ساخته نشده)
    ensure_settlement(trip, passenger.id, amount_toman)

    existing_payment = (
        Payment.objects
        .filter(
            trip=trip,
            passenger=passenger,
            method=Payment.Method.CARD,
            status=Payment.Status.PENDING,
        )
        .order_by("-created_at")
        .first()
    )

    # تراکنش باز و تازه: دوباره تراکنش نساز
    if (
        existing_payment
        and existing_payment.authority
        and existing_payment.amount == amount_toman
        and timezone.now() - existing_payment.created_at < AUTHORITY_REUSE_WINDOW
    ):
        return {
            "success": True,
            "payment_id": str(existing_payment.id),
            "authority": existing_payment.authority,
            "payment_url": (
                f"{ZarinPalService.get_start_pay_url()}"
                f"{existing_payment.authority}"
            ),
        }

    # تراکنش‌های باز قدیمی منسوخ می‌شوند
    Payment.objects.filter(
        trip=trip,
        passenger=passenger,
        status=Payment.Status.PENDING,
    ).update(status=Payment.Status.FAILED)

    amount_rial = toman_to_rial(amount_toman)

    payment = Payment.objects.create(
        trip=trip,
        passenger=passenger,
        amount=amount_toman,
        method=Payment.Method.CARD,
        status=Payment.Status.PENDING,
    )

    result = ZarinPalService.request_payment(
        amount=amount_rial,
        description=f"HAMSUO Trip {trip.id}",
        callback_url=callback_url,
        mobile=passenger.phone_number,
        order_id=str(payment.id),
    )

    if not result["success"]:
        payment.status = Payment.Status.FAILED
        payment.save(update_fields=["status"])

        return result

    payment.authority = result["authority"]
    payment.save(update_fields=["authority"])

    return {
        "success": True,
        "payment_id": str(payment.id),
        "authority": result["authority"],
        "payment_url": result["payment_url"],
    }
