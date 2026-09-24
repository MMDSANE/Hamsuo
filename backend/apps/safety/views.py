from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.trip.models import Trip

from .models import SOSEvent
from .serializers import SOSEventSerializer
from .services import activate_sos, resolve_sos


class ActivateSOSView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        trip_id = request.data.get("trip_id")

        if not trip_id:
            return Response(
                {"detail": "trip_id الزامی است."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            trip = Trip.objects.get(pk=trip_id)
        except Trip.DoesNotExist:
            return Response(
                {"detail": "Trip پیدا نشد."},
                status=status.HTTP_404_NOT_FOUND,
            )

        sos = activate_sos(
            trip=trip,
            passenger=request.user,
            note=request.data.get("note", ""),
            location=request.data.get("location"),
        )

        return Response(
            SOSEventSerializer(sos).data,
            status=status.HTTP_201_CREATED,
        )


class AdminSOSListView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if request.user.role != "admin":
            return Response(
                {"detail": "دسترسی غیرمجاز."},
                status=status.HTTP_403_FORBIDDEN,
            )

        page = request.data.get("page", 1)
        page_size = request.data.get("page_size", 20)

        try:
            page = int(page)
            page_size = int(page_size)
        except (TypeError, ValueError):
            return Response(
                {"detail": "page و page_size باید عدد باشند."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if page < 1 or page_size < 1:
            return Response(
                {"detail": "page و page_size باید بزرگ‌تر از صفر باشند."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        queryset = (
            SOSEvent.objects
            .select_related(
                "trip",
                "trip__driver",
                "triggered_by_user",
            )
            .prefetch_related(
                "trip__trip_passengers__passenger",
            )
            .order_by("-created_at")
        )

        total = queryset.count()

        start = (page - 1) * page_size
        end = start + page_size

        events = queryset[start:end]

        serializer = SOSEventSerializer(events, many=True)

        return Response({
            "page": page,
            "page_size": page_size,
            "total": total,
            "results": serializer.data,
        })


class AdminResolveSOSView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if request.user.role != "admin":
            return Response(
                {"detail": "دسترسی غیرمجاز."},
                status=status.HTTP_403_FORBIDDEN,
            )

        sos_id = request.data.get("sos_id")

        if not sos_id:
            return Response(
                {"detail": "sos_id الزامی است."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            sos = SOSEvent.objects.get(pk=sos_id)
        except SOSEvent.DoesNotExist:
            return Response(
                {"detail": "SOS پیدا نشد."},
                status=status.HTTP_404_NOT_FOUND,
            )

        sos = resolve_sos(sos)

        return Response(
            SOSEventSerializer(sos).data,
            status=status.HTTP_200_OK,
        )