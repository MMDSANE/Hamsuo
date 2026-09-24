from rest_framework import serializers

from .models import SOSEvent


class SOSEventSerializer(serializers.ModelSerializer):
    passenger_name = serializers.SerializerMethodField()
    passenger_phone = serializers.SerializerMethodField()
    driver_name = serializers.SerializerMethodField()
    driver_phone = serializers.SerializerMethodField()

    class Meta:
        model = SOSEvent
        fields = [
            "id",
            "trip",
            "triggered_by_user",
            "triggered_by_role",
            "location",
            "status",
            "note",
            "passenger_name",
            "passenger_phone",
            "driver_name",
            "driver_phone",
            "resolved_at",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "trip",
            "triggered_by_user",
            "triggered_by_role",
            "status",
            "resolved_at",
            "created_at",
            "passenger_name",
            "passenger_phone",
            "driver_name",
            "driver_phone",
        ]

    def get_passenger_name(self, obj):
        passenger = next(
            (
                item.passenger
                for item in obj.trip.trip_passengers.all()
                if item.passenger.role == "passenger"
            ),
            None,
        )
        return passenger.full_name if passenger else None

    def get_passenger_phone(self, obj):
        passenger = next(
            (
                item.passenger
                for item in obj.trip.trip_passengers.all()
                if item.passenger.role == "passenger"
            ),
            None,
        )
        return passenger.phone_number if passenger else None

    def get_driver_name(self, obj):
        return obj.trip.driver.full_name

    def get_driver_phone(self, obj):
        return obj.trip.driver.phone_number