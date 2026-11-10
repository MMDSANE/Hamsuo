from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsPassenger

from .services import submit_driver_rating


class RateDriverView(APIView):
    """
    POST /api/trust/rate/
    Body: {"trip_id": "<uuid>", "rating": 1..5, "comment": "اختیاری"}

    هر مسافر برای هر سفر فقط یک‌بار می‌تواند امتیاز بدهد (Backend بررسی می‌کند).
    """

    permission_classes = [IsAuthenticated, IsPassenger]

    def post(self, request):
        rating = submit_driver_rating(
            trip_id=request.data.get("trip_id"),
            passenger=request.user,
            rating=request.data.get("rating"),
            comment=request.data.get("comment", ""),
        )

        return Response(
            {
                "id": str(rating.id),
                "trip_id": str(rating.trip_id),
                "rating": rating.rating,
                "comment": rating.comment,
            },
            status=status.HTTP_201_CREATED,
        )
