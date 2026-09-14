# intent/views.py

"""
Intent Views
============
Viewها فقط مسئول دریافت Request، صدا زدن Service مناسب،
و برگرداندن Response هستند. هیچ Business Logic اینجا نباید باشد.
"""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status as http_status
from rest_framework.permissions import IsAuthenticated

from apps.accounts.permissions import IsDriver
from core.exceptions import BusinessLogicError
from apps.accounts.permissions import IsAdmin
from .serializers import AdminDriverIntentSerializer

from . import services
from .models import DriverIntent
from .serializers import (
    DriverIntentCreateSerializer,
    DriverIntentSerializer,
)


class DriverIntentCreateView(APIView):
    """
    ثبت Intent جدید توسط راننده.

    POST /api/intent/create/
    Body:
    {
        "origin": {"latitude": ..., "longitude": ...},
        "destination": {"latitude": ..., "longitude": ...}
    }

    این View هر سه مرحله اول زنجیره را پشت سر هم انجام می‌دهد:
    ایجاد → قفل مقصد → بررسی Eligibility و فعال‌سازی.
    این کار باعث می‌شود Frontend مجبور به صدا زدن سه Endpoint جدا نباشد.
    """
    permission_classes = [IsAuthenticated, IsDriver]

    def post(self, request):
        input_serializer = DriverIntentCreateSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)

        origin_point = input_serializer.validated_data["origin"]
        destination_point = input_serializer.validated_data["destination"]

        # تبدیل دیکشنری اعتبارسنجی‌شده به Point واقعی
        origin_geo = PointInputToPoint(origin_point)
        destination_geo = PointInputToPoint(destination_point)

        try:
            intent = services.create_driver_intent(
                driver=request.user,
                origin_point=origin_geo,
                destination_point=destination_geo,
            )
            intent = services.lock_destination(intent)
            intent = services.activate_intent(intent)
        except BusinessLogicError as exc:
            # BusinessLogicError خودش از APIException ارث‌بری کرده
            # و DRF به‌صورت خودکار status_code مناسب را برمی‌گرداند
            raise exc

        output_serializer = DriverIntentSerializer(intent)
        return Response(output_serializer.data, status=http_status.HTTP_201_CREATED)


def PointInputToPoint(validated_dict):
    """
    تابع کمکی برای تبدیل دیکشنری {latitude, longitude} به Point.
    چون validated_data یک دیکشنری ساده برمی‌گرداند (نه نمونه سریالایزر)،
    این تبدیل به‌صورت مستقیم اینجا انجام می‌شود.
    """
    from django.contrib.gis.geos import Point
    return Point(validated_dict["longitude"], validated_dict["latitude"], srid=4326)


class MyActiveIntentView(APIView):
    """
    دریافت Intent فعال فعلی راننده (در صورت وجود).

    GET /api/intent/me/
    اگر Intent فعالی وجود نداشته باشد، 404 برمی‌گرداند.
    """
    permission_classes = [IsAuthenticated, IsDriver]

    def get(self, request):
        intent = services.get_active_intent_for_driver(request.user)

        if intent is None:
            return Response(
                {"detail": "Intent فعالی یافت نشد."},
                status=http_status.HTTP_404_NOT_FOUND,
            )

        serializer = DriverIntentSerializer(intent)
        return Response(serializer.data, status=http_status.HTTP_200_OK)


class DriverIntentCompleteView(APIView):
    """
    تکمیل یک Intent (معمولاً باید از سرویس trip صدا زده شود،
    اما این Endpoint هم برای تست دستی و هم برای موارد اضطراری نگه داشته شده).

    POST /api/intent/complete/
    Body: { "intent_id": "uuid" }
    """
    permission_classes = [IsAuthenticated, IsDriver]

    def post(self, request):
        intent_id = request.data.get("intent_id")
        if not intent_id:
            return Response(
                {"detail": "intent_id الزامی است."},
                status=http_status.HTTP_400_BAD_REQUEST,
            )

        try:
            intent = DriverIntent.objects.get(pk=intent_id, driver=request.user)
        except DriverIntent.DoesNotExist:
            return Response(
                {"detail": "Intent یافت نشد."},
                status=http_status.HTTP_404_NOT_FOUND,
            )

        intent = services.complete_intent(intent)
        serializer = DriverIntentSerializer(intent)
        return Response(serializer.data, status=http_status.HTTP_200_OK)


class AdminDriverIntentListView(APIView):
    """
    لیست تمام DriverIntentهای سیستم — فقط برای Admin.

    POST /api/intent/admin/list/
    Body:
    {
        "page": 1,
        "page_size": 20
    }

    طبق Convention پروژه (README)، Pagination برای APIهای Admin
    از طریق Body انجام می‌شود، نه Query Param.
    """
    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        page = int(request.data.get("page", 1))
        page_size = int(request.data.get("page_size", 20))

        queryset = DriverIntent.objects.all().order_by("-created_at")
        total_count = queryset.count()

        start = (page - 1) * page_size
        end = start + page_size
        results = queryset[start:end]

        serializer = AdminDriverIntentSerializer(results, many=True)

        return Response({
            "count": total_count,
            "page": page,
            "page_size": page_size,
            "results": serializer.data,
        })
