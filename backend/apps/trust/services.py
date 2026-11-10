"""
Trust Services
==============

امتیازدهی مسافر به راننده بعد از پایان سفر (ساختار موجود DriverRating).

نکته: این سرویس فقط «ثبت امتیاز» را انجام می‌دهد و DriverProfile.rating
را تغییر نمی‌دهد؛ چون آن مقدار شرط Eligibility راننده است و فرمول
محاسبه‌ی آن (میانگین، وزن، حداقل تعداد رأی) هنوز تصمیم کسب‌وکاری
نشده است (README بخش ۴۸).
"""

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction

from apps.trip.models import Trip, TripPassenger
from core.exceptions import BusinessLogicError

from .models import DriverRating


@transaction.atomic
def submit_driver_rating(*, trip_id, passenger, rating, comment="") -> DriverRating:
    try:
        rating = int(rating)
    except (TypeError, ValueError):
        raise BusinessLogicError("امتیاز باید عددی بین ۱ تا ۵ باشد.")

    if not 1 <= rating <= 5:
        raise BusinessLogicError("امتیاز باید عددی بین ۱ تا ۵ باشد.")

    try:
        trip = (
            Trip.objects
            .select_for_update()
            .filter(pk=trip_id)
            .first()
        )
    except (ValueError, TypeError, DjangoValidationError):
        trip = None

    if trip is None:
        raise BusinessLogicError("سفر یافت نشد.")

    is_member = (
        TripPassenger.objects
        .filter(trip=trip, passenger=passenger)
        .exclude(status=TripPassenger.Status.CANCELLED)
        .exists()
    )

    if not is_member:
        raise BusinessLogicError("شما در این سفر حضور نداشتید.")

    if trip.status != Trip.Status.COMPLETED:
        raise BusinessLogicError("امتیاز فقط بعد از پایان سفر ثبت می‌شود.")

    if DriverRating.objects.filter(trip=trip, passenger=passenger).exists():
        raise BusinessLogicError("شما قبلاً برای این سفر امتیاز داده‌اید.")

    try:
        with transaction.atomic():
            return DriverRating.objects.create(
                trip=trip,
                driver=trip.driver,
                passenger=passenger,
                rating=rating,
                comment=(comment or "").strip()[:1000],
            )
    except IntegrityError:
        raise BusinessLogicError("شما قبلاً برای این سفر امتیاز داده‌اید.")
