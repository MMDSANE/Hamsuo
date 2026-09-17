from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from django.shortcuts import get_object_or_404

from apps.accounts.permissions import IsAdmin, IsPassenger

from .models import Auction
from .serializers import (
    AuctionSerializer,
    AdminAuctionSerializer,
    AuctionOfferSerializer,
)
from .services import (
    accept_auction,
    reject_auction,
    get_active_auctions,
)


# =============================================================================
# Accept Auction
# =============================================================================
# این Endpoint توسط Passenger استفاده می‌شود.
#
# Driver قبلاً درصد تخفیف را در Auction مشخص کرده است.
# Passenger فقط همان پیشنهاد را قبول می‌کند.
#
# در صورت موفقیت:
#   AuctionOffer → ACCEPTED
#   Auction      → CLOSED
# =============================================================================
class AuctionAcceptView(APIView):

    permission_classes = [IsAuthenticated, IsPassenger]

    def post(self, request):

        # شناسه Auction را از Body دریافت می‌کنیم.
        auction_id = request.data.get("auction_id")

        # Auction موردنظر را پیدا می‌کنیم.
        auction = get_object_or_404(
            Auction.objects.select_related(
                "driver_intent",
                "driver_intent__driver",
            ),
            pk=auction_id,
        )

        # Passenger فعلی از JWT گرفته می‌شود.
        passenger = request.user

        # Passenger Auction را با همان تخفیف تعیین‌شده توسط Driver قبول می‌کند.
        offer = accept_auction(
            auction=auction,
            passenger=passenger,
        )

        # نتیجه تصمیم Passenger را Serialize می‌کنیم.
        response_serializer = AuctionOfferSerializer(offer)

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED,
        )


# =============================================================================
# Reject Auction
# =============================================================================
# این Endpoint توسط Passenger استفاده می‌شود.
#
# Passenger Auction را رد می‌کند.
# رد کردن یک Auction باعث بسته شدن آن نمی‌شود؛
# چون Passengerهای دیگر همچنان می‌توانند آن را قبول کنند.
# =============================================================================
class AuctionRejectView(APIView):

    permission_classes = [IsAuthenticated, IsPassenger]

    def post(self, request):

        # شناسه Auction را از Body دریافت می‌کنیم.
        auction_id = request.data.get("auction_id")

        # Auction موردنظر را پیدا می‌کنیم.
        auction = get_object_or_404(
            Auction.objects.select_related(
                "driver_intent",
                "driver_intent__driver",
            ),
            pk=auction_id,
        )

        # Passenger فعلی از JWT گرفته می‌شود.
        passenger = request.user

        # Passenger Auction را Reject می‌کند.
        offer = reject_auction(
            auction=auction,
            passenger=passenger,
        )

        # نتیجه تصمیم Passenger را Serialize می‌کنیم.
        response_serializer = AuctionOfferSerializer(offer)

        return Response(
            response_serializer.data,
            status=status.HTTP_201_CREATED,
        )


# =============================================================================
# Active Auctions
# =============================================================================
# این Endpoint لیست Auctionهای ACTIVE را برای Passenger برمی‌گرداند.
#
# Passenger فقط Auctionهای فعال را مشاهده می‌کند.
# =============================================================================
class ActiveAuctionListView(APIView):

    permission_classes = [IsAuthenticated, IsPassenger]

    def get(self, request):

        # فقط Auctionهای ACTIVE را از Service می‌گیریم.
        auctions = get_active_auctions()

        # QuerySet را Serialize می‌کنیم.
        serializer = AuctionSerializer(
            auctions,
            many=True,
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )


# =============================================================================
# Admin Auction List
# =============================================================================
# Admin با POST و pagination در Body لیست Auctionها را دریافت می‌کند.
#
# Body:
#
# {
#     "page": 1,
#     "page_size": 20
# }
#
# خروجی:
#
# {
#     "count": ...,
#     "page": ...,
#     "page_size": ...,
#     "results": [...]
# }
# =============================================================================
class AdminAuctionListView(APIView):

    permission_classes = [IsAuthenticated, IsAdmin]

    def post(self, request):

        # شماره صفحه را از Body می‌گیریم.
        page = request.data.get("page", 1)

        # تعداد آیتم در هر صفحه را از Body می‌گیریم.
        page_size = request.data.get("page_size", 20)

        # مقدارهای pagination باید عدد باشند.
        try:
            page = int(page)
            page_size = int(page_size)
        except (TypeError, ValueError):
            return Response(
                {"detail": "page و page_size باید عدد باشند."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # جلوگیری از page و page_size نامعتبر.
        if page < 1 or page_size < 1:
            return Response(
                {"detail": "page و page_size باید بزرگ‌تر از صفر باشند."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # محدود کردن page_size برای جلوگیری از Query بسیار بزرگ.
        page_size = min(page_size, 100)

        # Auctionها را جدیدترین به قدیمی‌ترین می‌گیریم.
        queryset = Auction.objects.all().order_by("-created_at")

        # تعداد کل رکوردها.
        count = queryset.count()

        # محاسبه شروع و پایان صفحه.
        start = (page - 1) * page_size
        end = start + page_size

        # گرفتن رکوردهای صفحه فعلی.
        auctions = queryset[start:end]

        # Serialize کردن خروجی Admin.
        serializer = AdminAuctionSerializer(
            auctions,
            many=True,
        )

        return Response(
            {
                "count": count,
                "page": page,
                "page_size": page_size,
                "results": serializer.data,
            },
            status=status.HTTP_200_OK,
        )