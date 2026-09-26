from django.db import transaction
from django.utils import timezone
from django.contrib.gis.geos import Point
from core.exceptions import BusinessLogicError
from apps.trip.models import Trip

from .models import SOSEvent
from realtime.services import notify_admins_safety, notify_driver, notify_passenger

@transaction.atomic
def activate_sos(
    *,
    trip: Trip,
    passenger,
    note: str = "",
    location=None,
) -> SOSEvent:
    """
    فعال‌سازی SOS توسط Passenger برای یک Trip.
    """

    trip = (
        Trip.objects
        .select_for_update()
        .prefetch_related("trip_passengers__passenger")
        .get(pk=trip.pk)
    )

    if trip.status not in (
        Trip.Status.PENDING,
        Trip.Status.ONGOING,
    ):
        raise BusinessLogicError(
            "برای این Trip امکان فعال‌سازی امنیت سفر وجود ندارد."
        )

    trip_passenger = trip.trip_passengers.filter(
        passenger=passenger,
        status__in=[
            "booked",
            "picked_up",
        ],
    ).first()

    if trip_passenger is None:
        raise BusinessLogicError(
            "این مسافر عضو این Trip نیست."
        )

    existing_sos = SOSEvent.objects.filter(
        trip=trip,
        triggered_by_user=passenger,
        status__in=[
            SOSEvent.Status.ACTIVE,
            SOSEvent.Status.ACKNOWLEDGED,
        ],
    ).first()

    if existing_sos is not None:
        return existing_sos

    point = None

    if location:
        if location.get("type") != "Point":
            raise BusinessLogicError(
                "location باید از نوع Point باشد."
            )

        coordinates = location.get("coordinates")

        if not coordinates or len(coordinates) != 2:
            raise BusinessLogicError(
                "coordinates باید شامل longitude و latitude باشد."
            )

        longitude, latitude = coordinates

        point = Point(
            float(longitude),
            float(latitude),
            srid=4326,
        )

    sos_event = SOSEvent.objects.create(
        trip=trip,
        triggered_by_user=passenger,
        triggered_by_role=SOSEvent.TriggeredBy.PASSENGER,
        location=point,
        note=note,
        status=SOSEvent.Status.ACTIVE,
    )

    # فقط Admin خبر می‌شود — عمداً به راننده اطلاع داده نمی‌شود
    # (اگر تهدید از طرف راننده باشد، اطلاع فوری به او خطرناک است).
    notify_admins_safety(
        "sos.activated",
        {
            "sos_id": str(sos_event.id),
            "trip_id": str(trip.id),
            "note": note,
        },
    )

    return sos_event


@transaction.atomic
def resolve_sos(sos: SOSEvent) -> SOSEvent:
    """
    بستن یک SOS.
    """

    sos = SOSEvent.objects.select_for_update().get(pk=sos.pk)

    if sos.status == SOSEvent.Status.RESOLVED:
        return sos

    sos.status = SOSEvent.Status.RESOLVED
    sos.resolved_at = timezone.now()

    sos.save(
        update_fields=[
            "status",
            "resolved_at",
        ]
    )

    notify_passenger(sos.triggered_by_user_id, "sos.resolved", {"sos_id": str(sos.id)})

    notify_admins_safety(
        "sos.resolved",
        {"sos_id": str(sos.id)},
    )

    return sos
