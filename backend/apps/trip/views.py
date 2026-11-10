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

from django.core.exceptions import ValidationError as DjangoValidationError
from django.shortcuts import get_object_or_404
from django.core.paginator import Paginator
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.pagination import PageNumberPagination
from apps.accounts.permissions import IsAdmin, IsDriverOrPassenger
from .models import Trip, TripPassenger
from .serializers import (
    TripSerializer,
    AdminTripSerializer,
    AdminTripFilterSerializer,
    NavigationSerializer,
)
from .services import (
    complete_trip,
    pickup_passenger,
    start_trip,
    cancel_trip,
    build_navigation_url,
    get_admin_trip_report,
    get_admin_trip_export_queryset,
)
from .exports import MAX_EXPORT_ROWS, build_trips_csv_response

class CurrentTripView(APIView):
    """
    GET /api/trip/current/

    Trip فعلی کاربر را برمی‌گرداند.

    Driver:
        trips_as_driver

    Passenger:
        trips_as_passenger
    """

    permission_classes = [IsAuthenticated, IsDriverOrPassenger]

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
                    trip_passengers__status__in=[
                        TripPassenger.Status.BOOKED,
                        TripPassenger.Status.PICKED_UP,
                        TripPassenger.Status.DROPPED_OFF,
                    ],
                    status__in=[
                        Trip.Status.PENDING,
                        Trip.Status.ONGOING,
                    ],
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
            TripSerializer(trip, context={"request": request}).data,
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
            TripSerializer(trip, context={"request": request}).data,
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
            TripSerializer(trip, context={"request": request}).data,
            status=status.HTTP_200_OK,
        )

class PickupPassengerView(APIView):
    """
    POST /api/trip/pickup/    Body: {"passenger_id": "<uuid>"}

    راننده ثبت می‌کند که «مسافرِ (توقف بعدی) سوار شد». ترتیب، وضعیت سفر،
    مالکیت و بسته بودن پنجره‌ی انتظار همگی در Backend اعتبارسنجی می‌شوند.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        if request.user.role != "driver":
            return Response(
                {"detail": "فقط راننده می‌تواند سوار شدن مسافر را ثبت کند."},
                status=status.HTTP_403_FORBIDDEN,
            )

        passenger_id = request.data.get("passenger_id")

        if not passenger_id:
            return Response(
                {"detail": "passenger_id الزامی است."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        trip = (
            Trip.objects
            .filter(driver=request.user, status=Trip.Status.PENDING)
            .first()
        )

        if not trip:
            return Response(
                {"detail": "No pending trip found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            trip = pickup_passenger(trip, request.user, passenger_id)

        except PermissionError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_403_FORBIDDEN,
            )

        except (ValueError, DjangoValidationError) as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        trip = Trip.objects.prefetch_related("trip_passengers").get(pk=trip.pk)

        return Response(
            TripSerializer(trip, context={"request": request}).data,
            status=status.HTTP_200_OK,
        )


class LastTripView(APIView):
    """
    GET /api/trip/last/

    آخرین سفر «پایان‌یافته یا لغوشده»ی کاربر؛ منبع صفحه‌ی نهایی سفر.
    وضعیت پرداخت و امتیاز از Backend می‌آید، نه از حافظه‌ی مرورگر.
    """

    permission_classes = [IsAuthenticated, IsDriverOrPassenger]

    def get(self, request):
        finished = [Trip.Status.COMPLETED, Trip.Status.CANCELLED]

        if request.user.role == "driver":
            qs = Trip.objects.filter(driver=request.user, status__in=finished)
        else:
            qs = Trip.objects.filter(
                status__in=finished,
                id__in=(
                    TripPassenger.objects
                    .filter(passenger=request.user)
                    .exclude(status=TripPassenger.Status.CANCELLED)
                    .values("trip_id")
                ),
            )

        trip = (
            qs.order_by("-ended_at", "-updated_at")
            .prefetch_related("trip_passengers")
            .first()
        )

        if not trip:
            return Response(
                {"detail": "No finished trip found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            TripSerializer(trip, context={"request": request}).data,
            status=status.HTTP_200_OK,
        )


# برای مواقعی که یکی از دو طرف برای سفر پشیمان شدند
class CancelTripView(APIView):
    """
    POST /api/trip/cancel/

    راننده یا مسافر می‌تواند سفر فعلی را لغو کند.
    """

    permission_classes = [IsAuthenticated, IsDriverOrPassenger]

    def post(self, request):
        if request.user.role == "driver":
            trip = (
                Trip.objects
                .filter(
                    driver=request.user,
                    status__in=[
                        Trip.Status.PENDING,
                        Trip.Status.ONGOING,
                    ],
                )
                .first()
            )

        elif request.user.role == "passenger":
            trip = (
                Trip.objects
                .filter(
                    trip_passengers__passenger=request.user,
                    trip_passengers__status__in=[
                        TripPassenger.Status.BOOKED,
                        TripPassenger.Status.PICKED_UP,
                        TripPassenger.Status.DROPPED_OFF,
                    ],
                    status__in=[
                        Trip.Status.PENDING,
                        Trip.Status.ONGOING,
                    ],
                )
                .first()
            )

        else:
            return Response(
                {"detail": "This role cannot cancel a trip."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if not trip:
            return Response(
                {"detail": "No active trip found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            trip = cancel_trip(
                trip=trip,
                user=request.user,
            )

        except PermissionError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_403_FORBIDDEN,
            )

        except ValueError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if request.user.role == "passenger" and trip.status != Trip.Status.CANCELLED:
            return Response(
                {"detail": "از سفر خارج شدید.", "trip_id": str(trip.id), "left": True},
                status=status.HTTP_200_OK,
            )

        return Response(
            TripSerializer(trip, context={"request": request}).data,
            status=status.HTTP_200_OK,
        )

# ============================================================
# Navigation GoogleMap / Neshan
# ============================================================

class NavigationView(APIView):
    """
    ساخت لینک مسیریابی برای سرویس‌های خارجی.

    POST /api/trip/navigation/
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = NavigationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        data = serializer.validated_data

        url = build_navigation_url(
            provider=data["provider"],
            destination=data["destination"],
        )

        return Response(
            {
                "provider": data["provider"],
                "url": url,
            },
            status=status.HTTP_200_OK,
        )

# ============================================================
# Admin Trip Report
# ============================================================


class AdminTripReportView(APIView):
    """
    POST /api/trip/admin/list/

    بدنه: page, page_size, search, status[], auction_status, driver_id,
    passenger_id, created_from/to, started_from/to, min/max_fare,
    min/max_discount, has_passengers, ordering
    """

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        params = AdminTripFilterSerializer(data=request.data)
        params.is_valid(raise_exception=True)

        filters = dict(params.validated_data)
        page = filters.pop("page")
        page_size = filters.pop("page_size")

        queryset = get_admin_trip_report(**filters)

        paginator = Paginator(queryset, page_size)
        page_object = paginator.get_page(page)  # صفحهٔ خارج از محدوده → آخرین صفحه

        data = AdminTripSerializer(
            page_object.object_list, many=True
        ).data

        return Response(
            {
                "count": paginator.count,
                "page": page_object.number,
                "page_size": page_size,
                "total_pages": paginator.num_pages,
                "has_next": page_object.has_next(),
                "has_previous": page_object.has_previous(),
                "results": data,
            },
            status=status.HTTP_200_OK,
        )


class AdminTripExportView(APIView):
    """
    POST /api/trip/admin/export/

    همان بدنه‌ی list (page و page_size نادیده گرفته می‌شوند)،
    پس CSV دقیقاً همان فیلتر و مرتب‌سازی جدول را دارد.
    """

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        params = AdminTripFilterSerializer(data=request.data)
        params.is_valid(raise_exception=True)

        filters = dict(params.validated_data)
        filters.pop("page", None)
        filters.pop("page_size", None)

        queryset = get_admin_trip_export_queryset(**filters)
        total = queryset.count()

        if total == 0:
            return Response(
                {"detail": "نتیجه‌ای برای خروجی گرفتن وجود ندارد."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if total > MAX_EXPORT_ROWS:
            return Response(
                {
                    "detail": (
                        f"تعداد نتایج ({total}) بیشتر از سقف خروجی "
                        f"({MAX_EXPORT_ROWS}) است. فیلتر را محدودتر کنید."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return build_trips_csv_response(queryset, total)