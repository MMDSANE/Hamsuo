from decimal import Decimal, ROUND_HALF_UP

from django.db import transaction

from core.exceptions import BusinessLogicError

from apps.trip.models import Trip, TripPassenger
from apps.settlement.models import Payment

from .zarinpal import ZarinPalService


TOMAN_TO_RIAL = Decimal("10")


@transaction.atomic
def create_zarinpal_payment(*, trip, passenger, callback_url) -> dict:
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
        Trip.Status.PENDING,
        Trip.Status.ONGOING,
        Trip.Status.COMPLETED,
    ):
        raise BusinessLogicError(
            "برای این Trip امکان پرداخت وجود ندارد."
        )

    if trip.final_fare is None:
        raise BusinessLogicError(
            "مبلغ نهایی Trip مشخص نشده است."
        )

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

    # اگر قبلاً Authority گرفته‌ایم، دوباره تراکنش نساز
    if existing_payment and existing_payment.authority:
        return {
            "success": True,
            "payment_id": str(existing_payment.id),
            "authority": existing_payment.authority,
            "payment_url": (
                f"{ZarinPalService.get_start_pay_url()}"
                f"{existing_payment.authority}"
            ),
        }

    amount_toman = trip.final_fare

    amount_rial = int(
        (
            amount_toman * TOMAN_TO_RIAL
        ).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP,
        )
    )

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