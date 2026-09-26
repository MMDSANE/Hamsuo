# matching/views.py

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status as http_status
from rest_framework.permissions import IsAuthenticated

from apps.accounts.permissions import IsPassenger, IsAdmin
from core.exceptions import BusinessLogicError

from . import services
from .models import PassengerRequest
from .serializers import (
    PassengerRequestCreateSerializer,
    PassengerRequestSerializer,
    AdminPassengerRequestSerializer,
)


class PassengerRequestCreateView(APIView):
    """
    ثبت درخواست جدید Passenger و اجرای فوری Matching.

    POST /api/matching/request/

    بعد از پیدا شدن تمام Auctionهای سازگار،
    نتیجه Matching روی PassengerRequest ذخیره می‌شود.

    Passenger در مرحله بعد می‌تواند هر AuctionOffer
    را از طریق Auction API قبول یا رد کند.
    """

    permission_classes = [IsAuthenticated, IsPassenger]

    def post(self, request):

        # اعتبارسنجی اطلاعات مبدأ و مقصد
        serializer = PassengerRequestCreateSerializer(
            data=request.data,
        )

        serializer.is_valid(
            raise_exception=True,
        )

        # تبدیل مختصات به Point
        origin_point, destination_point = serializer.to_points()

        try:
            # ایجاد PassengerRequest
            passenger_request = services.create_passenger_request(
                passenger=request.user,
                origin_point=origin_point,
                destination_point=destination_point,
            )

            # پیدا کردن تمام Auctionهای سازگار
            passenger_request = services.find_matches(
                passenger_request,
            )

        except BusinessLogicError as exc:
            raise exc

        # Serialize کردن نتیجه Matching
        output = PassengerRequestSerializer(
            passenger_request,
        )

        return Response(
            output.data,
            status=http_status.HTTP_201_CREATED,
        )


class PassengerRequestAcceptView(APIView):
    """
    پذیرش Match توسط Passenger.

    این Endpoint وضعیت PassengerRequest را به ACCEPTED تغییر می‌دهد.

    POST /api/matching/accept/

    Body:
    {
        "request_id": "uuid"
    }

    نکته:
    پذیرش خود Auction در Auction Service انجام می‌شود.
    """

    permission_classes = [IsAuthenticated, IsPassenger]

    def post(self, request):

        request_id = request.data.get("request_id")

        if not request_id:
            return Response(
                {"detail": "request_id الزامی است."},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        try:
            passenger_request = PassengerRequest.objects.get(
                pk=request_id,
                passenger=request.user,
            )
        except PassengerRequest.DoesNotExist:
            return Response(
                {"detail": "درخواست یافت نشد."},
                status=http_status.HTTP_404_NOT_FOUND,
            )

        passenger_request = services.accept_match(
            passenger_request,
        )

        output = PassengerRequestSerializer(
            passenger_request,
        )

        return Response(
            output.data,
            status=http_status.HTTP_200_OK,
        )


class PassengerRequestRejectView(APIView):
    """
    رد کردن Match توسط Passenger.

    POST /api/matching/reject/

    Body:
    {
        "request_id": "uuid"
    }

    Reject کردن PassengerRequest باعث بسته شدن Auction نمی‌شود.
    """

    permission_classes = [IsAuthenticated, IsPassenger]

    def post(self, request):

        request_id = request.data.get("request_id")

        if not request_id:
            return Response(
                {"detail": "request_id الزامی است."},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        try:
            passenger_request = PassengerRequest.objects.get(
                pk=request_id,
                passenger=request.user,
            )
        except PassengerRequest.DoesNotExist:
            return Response(
                {"detail": "درخواست یافت نشد."},
                status=http_status.HTTP_404_NOT_FOUND,
            )

        passenger_request = services.reject_match(
            passenger_request,
        )

        output = PassengerRequestSerializer(
            passenger_request,
        )

        return Response(
            output.data,
            status=http_status.HTTP_200_OK,
        )


class PassengerRequestCancelView(APIView):
    """
    لغو PassengerRequest توسط Passenger.

    POST /api/matching/cancel/

    Body:
    {
        "request_id": "uuid"
    }
    """

    permission_classes = [IsAuthenticated, IsPassenger]

    def post(self, request):

        request_id = request.data.get("request_id")

        if not request_id:
            return Response(
                {"detail": "request_id الزامی است."},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        try:
            passenger_request = PassengerRequest.objects.get(
                pk=request_id,
                passenger=request.user,
            )
        except PassengerRequest.DoesNotExist:
            return Response(
                {"detail": "درخواست یافت نشد."},
                status=http_status.HTTP_404_NOT_FOUND,
            )

        passenger_request = services.cancel_request(
            passenger_request,
        )

        output = PassengerRequestSerializer(
            passenger_request,
        )

        return Response(
            output.data,
            status=http_status.HTTP_200_OK,
        )


class AdminPassengerRequestListView(APIView):
    """
    لیست تمام PassengerRequestهای سیستم برای Admin.

    POST /api/matching/admin/list/

    Body:
    {
        "page": 1,
        "page_size": 20
    }
    """

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):

        page = int(
            request.data.get("page", 1),
        )

        page_size = int(
            request.data.get("page_size", 20),
        )

        queryset = PassengerRequest.objects.all().order_by(
            "-created_at",
        )

        total_count = queryset.count()

        start = (page - 1) * page_size
        end = start + page_size

        results = queryset[start:end]

        serializer = AdminPassengerRequestSerializer(
            results,
            many=True,
        )

        return Response(
            {
                "count": total_count,
                "page": page,
                "page_size": page_size,
                "results": serializer.data,
            }
        )


class AdminAcceptedRequestListView(APIView):
    """
    لیست PassengerRequestهای ACCEPTED برای Admin.

    این لیست فعلاً جایگزین موقت Trip است.
    بعد از پیاده‌سازی اپ trip، اطلاعات واقعی سفر باید
    از Trip خوانده شود.
    """

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):

        page = int(
            request.data.get("page", 1),
        )

        page_size = int(
            request.data.get("page_size", 20),
        )

        queryset = PassengerRequest.objects.filter(
            status=PassengerRequest.Status.ACCEPTED,
        ).order_by(
            "-updated_at",
        )

        total_count = queryset.count()

        start = (page - 1) * page_size
        end = start + page_size

        results = queryset[start:end]

        serializer = AdminPassengerRequestSerializer(
            results,
            many=True,
        )

        return Response(
            {
                "count": total_count,
                "page": page,
                "page_size": page_size,
                "results": serializer.data,
            }
        )