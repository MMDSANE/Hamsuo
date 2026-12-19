from django.db import migrations


def backfill(apps, schema_editor):
    TripPassenger = apps.get_model("trip", "TripPassenger")
    Payment = apps.get_model("settlement", "Payment")
    Settlement = apps.get_model("settlement", "Settlement")

    for model in (Payment, Settlement):
        for row in model.objects.filter(passenger__isnull=True).iterator():
            trip_passenger = (
                TripPassenger.objects
                .filter(trip_id=row.trip_id)
                .order_by("pk")
                .first()
            )

            if trip_passenger:
                row.passenger_id = trip_passenger.passenger_id
                row.save(update_fields=["passenger"])


class Migration(migrations.Migration):

    dependencies = [
        ("settlement", "0004_per_passenger_payment"),
        ("trip", "0002_trip_final_fare"),
    ]

    operations = [
        migrations.RunPython(
            backfill,
            migrations.RunPython.noop,
        ),
    ]