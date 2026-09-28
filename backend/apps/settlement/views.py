"""
Settlement Views (Admin Only، به‌جز FarePreviewView که مخصوص Driver است)
=========================================================================

طبق Rule 2 پروژه، هیچ ID‌ای در URL Path نیست. ویرایش RefundPolicy با
"id" در Body انجام می‌شود (همان الگوی apps/policy).

Payment و Settlement فقط لیست/جزئیات (خواندنی) دارند — این رکوردها از
Flow واقعی پرداخت و تکمیل Trip ساخته می‌شوند، نه از این API.
"""

from types import SimpleNamespace
from django.db import transaction
from django.urls import reverse
from django.utils import timezone

from django.contrib.gis.geos import Point
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdmin, IsDriver, IsDriverOrPassenger
from core.exceptions import EligibilityError
from apps.settlement.payment_services.payment import create_zarinpal_payment
from apps.settlement.payment_services.zarinpal import ZarinPalService
from core.exceptions import BusinessLogicError
from apps.settlement.payment_services.payment import TOMAN_TO_RIAL
from . import services
from .models import Payment, RefundPolicy, Settlement
from .serializers import (
    FarePreviewSerializer,
    PaymentSerializer,
    RefundPolicySerializer,
    RefundPolicyUpdateSerializer,
    SettlementSerializer,
)



class SettlementAdminMixin:
    permission_classes = [IsAuthenticated, IsAdmin]


# ---------------------------------------------------------------------------
# RefundPolicy
#
# GET  /api/settlement/refund-policies/
# POST /api/settlement/refund-policies/           ساخت
# POST /api/settlement/refund-policies/update/    ویرایش — Body: {id, ...}
# ---------------------------------------------------------------------------

class RefundPolicyListCreateView(SettlementAdminMixin, generics.ListCreateAPIView):
    queryset = RefundPolicy.objects.all().order_by("-created_at")
    serializer_class = RefundPolicySerializer


class RefundPolicyUpdateView(SettlementAdminMixin, APIView):

    def post(self, request):
        record_id = request.data.get("id")

        if not record_id:
            return Response(
                {"detail": "id الزامی است."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            instance = RefundPolicy.objects.get(pk=record_id)
        except (RefundPolicy.DoesNotExist, ValueError, TypeError):
            return Response(
                {"detail": "رکورد یافت نشد."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = RefundPolicyUpdateSerializer(
            instance, data=request.data, partial=True
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data, status=status.HTTP_200_OK)


# ---------------------------------------------------------------------------
# Payment / Settlement — فقط خواندنی
#
# GET /api/settlement/payments/
# GET /api/settlement/settlements/
# ---------------------------------------------------------------------------

class PaymentListView(SettlementAdminMixin, generics.ListAPIView):
    queryset = Payment.objects.all().order_by("-created_at")
    serializer_class = PaymentSerializer


class SettlementListView(SettlementAdminMixin, generics.ListAPIView):
    queryset = Settlement.objects.all().order_by("-created_at")
    serializer_class = SettlementSerializer


# ---------------------------------------------------------------------------
# Fare Preview — برای Driver، قبل از ساخت Intent/Auction
#
# POST /api/settlement/fare-preview/
#   Body: {"origin": {"latitude","longitude"}, "destination": {"latitude","longitude"}}
#   Response: {"distance_km", "fare_per_km", "base_fare", "max_discount_percent"}
#
# راننده با این عدد می‌فهمد قیمت پایه چقدر است و تا چه سقفی
# (طبق Policy، سراسری + منطقه‌ای همان لحظه) اجازه دارد تخفیف بزند —
# دقیقاً مثل نمایش قیمت قبل از تخفیف در اسنپ.
# ---------------------------------------------------------------------------

class FarePreviewView(APIView):
    permission_classes = [IsAuthenticated, IsDriverOrPassenger]

    def post(self, request):
        input_serializer = FarePreviewSerializer(data=request.data)
        input_serializer.is_valid(raise_exception=True)

        origin = input_serializer.validated_data["origin"]
        destination = input_serializer.validated_data["destination"]

        origin_point = Point(origin["longitude"], origin["latitude"], srid=4326)
        destination_point = Point(
            destination["longitude"], destination["latitude"], srid=4326
        )
        intent_like = SimpleNamespace(
            origin_point=origin_point, destination_point=destination_point
        )

        try:
            base_fare, max_discount_percent = services.preview_fare(
                origin_point, destination_point
            )
        except EligibilityError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(
            {
                "distance_km": services.calculate_distance_km(intent_like),
                "fare_per_km": services.get_fare_per_km(),
                "base_fare": base_fare,
                "max_discount_percent": max_discount_percent,
            },
            status=status.HTTP_200_OK,
        )

class CreateZarinPalPaymentView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, trip_id):
        from apps.trip.models import Trip

        try:
            trip = Trip.objects.get(pk=trip_id)

            callback_url = request.build_absolute_uri(
                reverse("settlement:payment-callback")
            )

            result = create_zarinpal_payment(
                trip=trip,
                passenger=request.user,
                callback_url=callback_url,
            )

            if not result["success"]:
                return Response(
                    {
                        "detail": result.get(
                            "message",
                            "ایجاد پرداخت ناموفق بود.",
                        )
                    },
                    status=400,
                )

            return Response(
                {
                    "payment_id": result["payment_id"],
                    "authority": result["authority"],
                    "payment_url": result["payment_url"],
                }
            )

        except BusinessLogicError as exc:
            return Response(
                {"detail": str(exc)},
                status=400,
            )

        except Trip.DoesNotExist:
            return Response(
                {"detail": "Trip یافت نشد."},
                status=404,
            )


class ZarinPalCallbackView(APIView):
    permission_classes = []

    def get(self, request):
        authority = request.query_params.get("Authority")
        status = request.query_params.get("Status")

        if not authority:
            return Response(
                {
                    "detail": (
                        "Authority از زرین‌پال دریافت نشد."
                    )
                },
                status=400,
            )

        payment = (
            Payment.objects
            .select_related("trip")
            .filter(authority=authority)
            .first()
        )

        if payment is None:
            return Response(
                {
                    "detail": (
                        "تراکنش مرتبط با این Authority یافت نشد."
                    )
                },
                status=404,
            )

        if payment.status == Payment.Status.PAID:
            return Response(
                {
                    "success": True,
                    "message": "این تراکنش قبلاً تایید شده است.",
                    "ref_id": payment.ref_id,
                }
            )

        if status != "OK":
            payment.status = Payment.Status.FAILED
            payment.save(
                update_fields=["status"]
            )

            return Response(
                {
                    "success": False,
                    "message": "پرداخت توسط کاربر لغو شد.",
                }
            )

        amount_rial = int(
            payment.amount * TOMAN_TO_RIAL
        )

        result = ZarinPalService.verify_payment(
            amount=amount_rial,
            authority=authority,
        )

        if not result["success"]:
            payment.status = Payment.Status.FAILED
            payment.save(
                update_fields=["status"]
            )

            return Response(
                {
                    "success": False,
                    "message": result.get(
                        "message",
                        "تایید پرداخت ناموفق بود.",
                    ),
                },
                status=400,
            )

        with transaction.atomic():
            locked_payment = (
                Payment.objects
                .select_for_update()
                .select_related("trip")
                .get(pk=payment.pk)
            )

            if locked_payment.status == Payment.Status.PAID:
                return Response(
                    {
                        "success": True,
                        "message": (
                            "این تراکنش قبلاً تایید شده است."
                        ),
                        "ref_id": locked_payment.ref_id,
                    }
                )

            locked_payment.status = Payment.Status.PAID
            locked_payment.ref_id = result.get("ref_id")
            locked_payment.paid_at = timezone.now()

            locked_payment.save(
                update_fields=[
                    "status",
                    "ref_id",
                    "paid_at",
                ]
            )

            settlement = getattr(
                locked_payment.trip,
                "settlement",
                None,
            )

            if settlement is not None:
                settlement.payment = locked_payment
                settlement.status = Settlement.Status.SETTLED
                settlement.save(
                    update_fields=[
                        "payment",
                        "status",
                        "updated_at",
                    ]
                )

        return Response(
            {
                "success": True,
                "message": "پرداخت با موفقیت تایید شد.",
                "ref_id": result.get("ref_id"),
            }
        )