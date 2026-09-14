# matching/views.py

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status as http_status
from rest_framework.permissions import IsAuthenticated

from apps.accounts.permissions import IsPassenger
from core.exceptions import BusinessLogicError
from apps.accounts.permissions import IsAdmin
from . import services
from .models import PassengerRequest
from .serializers import (
    PassengerRequestCreateSerializer,
    PassengerRequestSerializer,
    AdminPassengerRequestSerializer,
)


class PassengerRequestCreateView(APIView):
    """
    ثبت درخواست جدید مسافر و اجرای فوری Matching.

    POST /api/matching/request/
    Body:
    {
        "origin": {"latitude": ..., "longitude": ...},
        "destination": {"latitude": ..., "longitude": ...}
    }

    این View هم ثبت درخواست و هم جست‌وجوی بهترین Match را
    پشت سر هم انجام می‌دهد تا Frontend مجبور به دو درخواست جدا نباشد.
    """
    permission_classes = [IsAuthenticated, IsPassenger]

    def post(self, request):
        serializer = PassengerRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        origin_point, destination_point = serializer.to_points()

        try:
            passenger_request = services.create_passenger_request(
                passenger=request.user,
                origin_point=origin_point,
                destination_point=destination_point,
            )
            passenger_request = services.find_best_match(passenger_request)
        except BusinessLogicError as exc:
            raise exc

        output = PassengerRequestSerializer(passenger_request)
        return Response(output.data, status=http_status.HTTP_201_CREATED)


class PassengerRequestAcceptView(APIView):
    """
    مسافر پیشنهاد Match را قبول می‌کند.

    POST /api/matching/accept/
    Body: { "request_id": "uuid" }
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
                pk=request_id, passenger=request.user
            )
        except PassengerRequest.DoesNotExist:
            return Response(
                {"detail": "درخواست یافت نشد."}, status=http_status.HTTP_404_NOT_FOUND
            )

        passenger_request = services.accept_match(passenger_request)
        output = PassengerRequestSerializer(passenger_request)
        return Response(output.data, status=http_status.HTTP_200_OK)


class PassengerRequestRejectView(APIView):
    """
    POST /api/matching/reject/
    Body: { "request_id": "uuid" }
    """
    permission_classes = [IsAuthenticated, IsPassenger]

    def post(self, request):
        request_id = request.data.get("request_id")
        try:
            passenger_request = PassengerRequest.objects.get(
                pk=request_id, passenger=request.user
            )
        except PassengerRequest.DoesNotExist:
            return Response(
                {"detail": "درخواست یافت نشد."}, status=http_status.HTTP_404_NOT_FOUND
            )

        passenger_request = services.reject_match(passenger_request)
        output = PassengerRequestSerializer(passenger_request)
        return Response(output.data, status=http_status.HTTP_200_OK)


class PassengerRequestCancelView(APIView):
    """
    POST /api/matching/cancel/
    Body: { "request_id": "uuid" }
    """
    permission_classes = [IsAuthenticated, IsPassenger]

    def post(self, request):
        request_id = request.data.get("request_id")
        try:
            passenger_request = PassengerRequest.objects.get(
                pk=request_id, passenger=request.user
            )
        except PassengerRequest.DoesNotExist:
            return Response(
                {"detail": "درخواست یافت نشد."}, status=http_status.HTTP_404_NOT_FOUND
            )

        passenger_request = services.cancel_request(passenger_request)
        output = PassengerRequestSerializer(passenger_request)
        return Response(output.data, status=http_status.HTTP_200_OK)


class AdminPassengerRequestListView(APIView):
    """
    لیست تمام PassengerRequestهای سیستم — فقط برای Admin.

    POST /api/matching/admin/list/
    Body:
    {
        "page": 1,
        "page_size": 20
    }
    """
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        page = int(request.data.get("page", 1))
        page_size = int(request.data.get("page_size", 20))

        queryset = PassengerRequest.objects.all().order_by("-created_at")
        total_count = queryset.count()

        start = (page - 1) * page_size
        end = start + page_size
        results = queryset[start:end]

        serializer = AdminPassengerRequestSerializer(results, many=True)

        return Response({
            "count": total_count,
            "page": page,
            "page_size": page_size,
            "results": serializer.data,
        })


class AdminAcceptedRequestListView(APIView):
    """
    لیست درخواست‌های مسافری که Accept شده‌اند (شبیه "سفرهای در حال انجام")
    فقط برای Admin.

    توجه: چون اپ trip هنوز نوشته نشده، این لیست معادل واقعی "سفر"
    نیست؛ فقط PassengerRequestهایی را نشان می‌دهد که مسافر پیشنهاد
    راننده را قبول کرده است. وقتی trip نوشته شود، این Endpoint باید
    به لیست Trip واقعی منتقل شود.

    POST /api/matching/admin/accepted/
    Body:
    {
        "page": 1,
        "page_size": 20
    }
    """
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        page = int(request.data.get("page", 1))
        page_size = int(request.data.get("page_size", 20))

        queryset = PassengerRequest.objects.filter(
            status=PassengerRequest.Status.ACCEPTED
        ).order_by("-updated_at")
        total_count = queryset.count()

        start = (page - 1) * page_size
        end = start + page_size
        results = queryset[start:end]

        serializer = AdminPassengerRequestSerializer(results, many=True)

        return Response({
            "count": total_count,
            "page": page,
            "page_size": page_size,
            "results": serializer.data,
        })
