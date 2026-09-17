"""
Trip API Views

قانون API:

    هیچ IDای داخل URL قرار نمی‌گیرد.

Trip موردنظر از روی request.user و وضعیت فعلی Trip
پیدا می‌شود.

Business Logic داخل trip.services قرار دارد.
View فقط:
    1. کاربر را احراز هویت می‌کند.
    2. Trip مناسب را پیدا می‌کند.
    3. Service مربوطه را اجرا می‌کند.
    4. Response را برمی‌گرداند.
"""

from django.shortcuts import get_object_or_404

from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Trip
from .serializers import TripSerializer
from .services import (
    complete_trip,
    start_trip,
)


class CurrentTripView(APIView):
    """
    GET /api/trip/current/

    Trip فعلی کاربر را برمی‌گرداند.

    Driver:
        trips_as_driver

    Passenger:
        trips_as_passenger
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        """
        Trip فعال کاربر را پیدا کرده و برمی‌گرداند.
        """

        # Tripهای فعال را محدود می‌کنیم.
        active_statuses = [
            Trip.Status.PENDING,
            Trip.Status.ONGOING,
        ]

        # اگر کاربر Driver باشد، Trip را از رابطه Driver پیدا می‌کنیم.
        if request.user.role == "driver":
            trip = (
                Trip.objects
                .filter(
                    driver=request.user,
                    status__in=active_statuses,
                )
                .prefetch_related("trip_passengers")
                .first()
            )

        # اگر کاربر Passenger باشد، Trip را از TripPassenger پیدا می‌کنیم.
        elif request.user.role == "passenger":
            trip = (
                Trip.objects
                .filter(
                    trip_passengers__passenger=request.user,
                    status__in=active_statuses,
                )
                .prefetch_related("trip_passengers")
                .first()
            )

        else:
            return Response(
                {
                    "detail": "This role cannot access trip data."
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        # اگر Trip فعالی وجود نداشته باشد.
        if not trip:
            return Response(
                {
                    "detail": "No active trip found."
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        # Trip را با Serializer برمی‌گردانیم.
        return Response(
            TripSerializer(trip).data,
            status=status.HTTP_200_OK,
        )


class StartTripView(APIView):
    """
    POST /api/trip/start/

    Trip فعلی Driver را شروع می‌کند.

    هیچ IDای از Frontend دریافت نمی‌شود.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        """
        Trip مربوط به Driver احراز هویت‌شده را پیدا می‌کند
        و آن را Start می‌کند.
        """

        # فقط Driver می‌تواند Trip را Start کند.
        if request.user.role != "driver":
            return Response(
                {
                    "detail": "Only drivers can start a trip."
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        # Trip فعلی Driver را پیدا می‌کنیم.
        trip = (
            Trip.objects
            .filter(
                driver=request.user,
                status=Trip.Status.PENDING,
            )
            .first()
        )

        # اگر Trip قابل شروع وجود نداشته باشد.
        if not trip:
            return Response(
                {
                    "detail": "No pending trip found."
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            # تغییر وضعیت را به Service می‌سپاریم.
            trip = start_trip(trip)

        except ValueError as exc:
            return Response(
                {
                    "detail": str(exc)
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            TripSerializer(trip).data,
            status=status.HTTP_200_OK,
        )


class CompleteTripView(APIView):
    """
    POST /api/trip/complete/

    Trip فعلی Driver را Complete می‌کند.

    هیچ IDای از Frontend دریافت نمی‌شود.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        """
        Trip جاری Driver را پیدا کرده و Complete می‌کند.
        """

        # فقط Driver می‌تواند Trip را Complete کند.
        if request.user.role != "driver":
            return Response(
                {
                    "detail": "Only drivers can complete a trip."
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        # Trip در حال انجام Driver را پیدا می‌کنیم.
        trip = (
            Trip.objects
            .filter(
                driver=request.user,
                status=Trip.Status.ONGOING,
            )
            .first()
        )

        # اگر Trip در حال انجامی وجود نداشته باشد.
        if not trip:
            return Response(
                {
                    "detail": "No ongoing trip found."
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            # Complete کردن را به Service می‌سپاریم.
            trip = complete_trip(trip)

        except ValueError as exc:
            return Response(
                {
                    "detail": str(exc)
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            TripSerializer(trip).data,
            status=status.HTTP_200_OK,
        )
