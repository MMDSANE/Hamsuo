"""
Intent Views
============

Viewها فقط مسئول دریافت Request، صدا زدن Service مناسب،
و برگرداندن Response هستند.

هیچ Business Logic مربوط به Intent یا Auction نباید در View قرار بگیرد.
"""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status as http_status
from rest_framework.permissions import IsAuthenticated

from apps.accounts.permissions import IsDriver
from apps.accounts.permissions import IsAdmin
from core.exceptions import BusinessLogicError

from . import services
from .models import DriverIntent
from .serializers import (
    DriverIntentCreateSerializer,
    DriverIntentSerializer,
    AdminDriverIntentSerializer,
)


class DriverIntentCreateView(APIView):
    """
    ثبت Intent جدید توسط راننده.

    POST /api/intent/create/

    Body:
    {
        "origin": {
            "latitude": ...,
            "longitude": ...
        },
        "destination": {
            "latitude": ...,
            "longitude": ...
        },
        "discount_percent": 10,
        "duration_minutes": 10
    }

    این View کل زنجیره Intent را پشت سر هم اجرا می‌کند:

        Create
          ↓
        Lock Destination
          ↓
        Eligibility
          ↓
        Activate Intent
          ↓
        Create Auction

    بنابراین Frontend نیازی به صدا زدن چند Endpoint جدا ندارد.
    """

    permission_classes = [IsAuthenticated, IsDriver]

    def post(self, request):
        # اعتبارسنجی تمام ورودی‌های Intent و Auction.
        input_serializer = DriverIntentCreateSerializer(
            data=request.data
        )

        input_serializer.is_valid(
            raise_exception=True
        )

        # گرفتن داده‌های اعتبارسنجی‌شده.
        origin_point = input_serializer.validated_data["origin"]
        destination_point = input_serializer.validated_data["destination"]

        # تبدیل دیکشنری مختصات به Point واقعی PostGIS.
        origin_geo = PointInputToPoint(origin_point)
        destination_geo = PointInputToPoint(destination_point)

        # گرفتن تنظیمات Auction از ورودی Frontend.
        discount_percent = input_serializer.validated_data[
            "discount_percent"
        ]

        duration_minutes = input_serializer.validated_data.get(
            "duration_minutes"
        )

        try:
            # مرحله ۱: ایجاد Intent در وضعیت PENDING.
            intent = services.create_driver_intent(
                driver=request.user,
                origin_point=origin_geo,
                destination_point=destination_geo,
            )

            # مرحله ۲: قفل کردن مقصد.
            intent = services.lock_destination(intent)

            # مرحله ۳ و ۴:
            # بررسی Eligibility + فعال کردن Intent + ساخت Auction.
            intent = services.activate_intent(
                intent=intent,
                discount_percent=discount_percent,
                duration_minutes=duration_minutes,
            )

        except BusinessLogicError as exc:
            # BusinessLogicError از APIException ارث‌بری می‌کند
            # و DRF پاسخ HTTP مناسب را تولید می‌کند.
            raise exc

        # برگرداندن Intent نهایی به Frontend.
        output_serializer = DriverIntentSerializer(intent)

        return Response(
            output_serializer.data,
            status=http_status.HTTP_201_CREATED,
        )


def PointInputToPoint(validated_dict):
    """
    تبدیل دیکشنری {latitude, longitude} به Point.

    این تابع صرفاً وظیفه تبدیل مختصات API به Point جغرافیایی
    موردنیاز GeoDjango را دارد.
    """

    from django.contrib.gis.geos import Point

    return Point(
        validated_dict["longitude"],
        validated_dict["latitude"],
        srid=4326,
    )


class MyActiveIntentView(APIView):
    """
    دریافت Intent فعال فعلی راننده.

    GET /api/intent/me/

    اگر Intent فعالی وجود نداشته باشد، 404 برمی‌گرداند.
    """

    permission_classes = [IsAuthenticated, IsDriver]

    def get(self, request):
        # دریافت Intent فعال راننده.
        intent = services.get_active_intent_for_driver(
            request.user
        )

        if intent is None:
            return Response(
                {"detail": "Intent فعالی یافت نشد."},
                status=http_status.HTTP_404_NOT_FOUND,
            )

        serializer = DriverIntentSerializer(intent)

        return Response(
            serializer.data,
            status=http_status.HTTP_200_OK,
        )


class DriverIntentCompleteView(APIView):
    """
    تکمیل یک Intent.

    POST /api/intent/complete/

    Body:
    {
        "intent_id": "uuid"
    }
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
            # فقط Intent متعلق به خود راننده قابل تکمیل است.
            intent = DriverIntent.objects.get(
                pk=intent_id,
                driver=request.user,
            )

        except DriverIntent.DoesNotExist:
            return Response(
                {"detail": "Intent یافت نشد."},
                status=http_status.HTTP_404_NOT_FOUND,
            )

        # اجرای Business Logic در Service.
        intent = services.complete_intent(intent)

        serializer = DriverIntentSerializer(intent)

        return Response(
            serializer.data,
            status=http_status.HTTP_200_OK,
        )


class DriverIntentCancelView(APIView):
    """
    لغو Intent فعلی توسط راننده.

    POST /api/intent/cancel/

    نیازی به ارسال intent_id نیست.
    Intent از روی کاربر لاگین‌شده پیدا می‌شود.
    """

    permission_classes = [IsAuthenticated, IsDriver]

    def post(self, request):
        # پیدا کردن Intent در جریان متعلق به همین راننده.
        intent = services.get_active_intent_for_driver(
            request.user
        )

        if intent is None:
            return Response(
                {"detail": "Intent فعالی برای لغو کردن یافت نشد."},
                status=http_status.HTTP_404_NOT_FOUND,
            )

        try:
            # اجرای Business Logic در Service.
            intent = services.cancel_intent(intent)

        except BusinessLogicError as exc:
            raise exc

        # برگرداندن Intent لغوشده به Frontend.
        serializer = DriverIntentSerializer(intent)

        return Response(
            serializer.data,
            status=http_status.HTTP_200_OK,
        )


class AdminDriverIntentListView(APIView):
    """
    لیست تمام DriverIntentهای سیستم — فقط برای Admin.

    POST /api/intent/admin/list/

    Body:
    {
        "page": 1,
        "page_size": 20
    }
    """

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):
        # دریافت تنظیمات Pagination از Body.
        page = int(request.data.get("page", 1))
        page_size = int(request.data.get("page_size", 20))

        # دریافت Intentها از جدیدترین به قدیمی‌ترین.
        queryset = DriverIntent.objects.all().order_by("-created_at")

        total_count = queryset.count()

        # محاسبه محدوده Pagination.
        start = (page - 1) * page_size
        end = start + page_size

        results = queryset[start:end]

        serializer = AdminDriverIntentSerializer(
            results,
            many=True,
        )

        return Response({
            "count": total_count,
            "page": page,
            "page_size": page_size,
            "results": serializer.data,
        })
