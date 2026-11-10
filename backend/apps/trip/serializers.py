"""
Trip API Serializers

این فایل فقط وظیفهٔ تبدیل و اعتبارسنجی داده‌های API را دارد.

Business Logic مربوط به Trip داخل services.py قرار دارد
و Serializer مستقیماً وضعیت Trip را تغییر نمی‌دهد.
"""

from rest_framework import serializers
from django.utils import timezone
from apps.auction.services import get_joining_state
from apps.policy.services import get_dropoff_radius_meters
from apps.settlement.services import (
    passenger_fare_of,
    passenger_payment_state,
    trip_finance,
)
from .models import Trip, TripPassenger


def _point(p):
    """PointField → {"latitude": ..., "longitude": ...} یا None"""
    if p is None:
        return None
    return {"latitude": p.y, "longitude": p.x}


class TripPassengerSerializer(serializers.ModelSerializer):
    """
    اطلاعات یک مسافر داخل Trip.

    pickup / dropoff: اگر pickup_point و dropoff_point روی TripPassenger
    خالی باشند، از PassengerRequest مربوط به Offer پذیرفته‌شده خوانده می‌شوند.
    """

    passenger_id = serializers.UUIDField(
        source="passenger.id",
        read_only=True,
    )

    pickup = serializers.SerializerMethodField()
    dropoff = serializers.SerializerMethodField()

    passenger_phone = serializers.CharField(
        source="passenger.phone_number",
        read_only=True,
    )

    passenger_name = serializers.SerializerMethodField()
    fare = serializers.SerializerMethodField()

    class Meta:
        model = TripPassenger
        fields = [
            "passenger_id",
            "passenger_phone",
            "passenger_name",
            "pickup_point",
            "dropoff_point",
            "pickup",
            "dropoff",
            "fare",
            "pickup_order",
            "picked_up_at",
            "status",
            "created_at",
        ]
        read_only_fields = fields

    def get_passenger_name(self, obj):
        return obj.passenger.full_name or obj.passenger.phone_number

    def get_fare(self, obj):
        return passenger_fare_of(obj, obj.trip)

    def _request(self, obj):
        offer = obj.auction_offer
        return offer.passenger_request if offer else None

    def get_pickup(self, obj):
        point = obj.pickup_point
        if point is None:
            req = self._request(obj)
            point = req.origin_point if req else None
        return _point(point)

    def get_dropoff(self, obj):
        point = obj.dropoff_point
        if point is None:
            req = self._request(obj)
            point = req.destination_point if req else None
        return _point(point)


class TripSerializer(serializers.ModelSerializer):
    """
    اطلاعات کامل Trip برای Frontend.

    origin / destination: مسیر قفل‌شده‌ی راننده (از Intent مربوط به Auction)
    discount_percent: تخفیف Auction
    """

    passengers = serializers.SerializerMethodField()
    passenger_count = serializers.SerializerMethodField()
    passenger_capacity = serializers.SerializerMethodField()
    joining_until = serializers.SerializerMethodField()
    server_time = serializers.SerializerMethodField()
    can_join = serializers.SerializerMethodField()

    # final_fare برای مسافر = مبلغ خودش؛ برای راننده/ادمین = مبلغ کل سفر.
    # (مسافر نباید مجموع پرداخت سایر مسافران را ببیند.)
    final_fare = serializers.SerializerMethodField()
    total_fare = serializers.SerializerMethodField()
    payment = serializers.SerializerMethodField()
    finance = serializers.SerializerMethodField()
    stops = serializers.SerializerMethodField()
    dropoff_zone = serializers.SerializerMethodField()
    rated = serializers.SerializerMethodField()

    driver_phone = serializers.CharField(
        source="driver.phone_number",
        read_only=True,
    )

    origin = serializers.SerializerMethodField()
    destination = serializers.SerializerMethodField()
    discount_percent = serializers.SerializerMethodField()

    class Meta:
        model = Trip

        fields = [
            "id",
            "status",
            "route_polyline",
            "final_fare",
            "total_fare",
            "payment",
            "finance",
            "stops",
            "dropoff_zone",
            "rated",
            "discount_percent",
            "origin",
            "destination",
            "passenger_count",
            "passenger_capacity",
            "joining_until",
            "server_time",
            "can_join",
            "started_at",
            "ended_at",
            "created_at",
            "updated_at",

            "driver_phone",
            "passengers",
        ]

        read_only_fields = fields

    def _intent(self, obj):
        return obj.auction.driver_intent if obj.auction_id else None

    def get_origin(self, obj):
        intent = self._intent(obj)
        return _point(intent.origin_point) if intent else None

    def get_destination(self, obj):
        intent = self._intent(obj)
        return _point(intent.destination_point) if intent else None

    def get_discount_percent(self, obj):
        return obj.auction.discount_percent if obj.auction_id else None

    def _active_rows(self, obj):
        # از prefetch استفاده می‌کند؛ مسافر لغوشده هرگز نمایش داده نمی‌شود.
        return [
            tp for tp in obj.trip_passengers.all()
            if tp.status != TripPassenger.Status.CANCELLED
        ]

    def get_passengers(self, obj):
        rows = self._active_rows(obj)

        request = self.context.get("request")
        user = getattr(request, "user", None)

        # مسافر فقط خودش را می‌بیند (شماره‌ی بقیه‌ی مسافران محرمانه است).
        if user is not None and getattr(user, "role", None) == "passenger":
            rows = [tp for tp in rows if tp.passenger_id == user.id]

        return TripPassengerSerializer(
            rows, many=True, context=self.context
        ).data

    def _joining(self, obj):
        cache = self.__dict__.setdefault("_joining_cache", {})

        if obj.pk in cache:
            return cache[obj.pk]

        active = len(self._active_rows(obj))

        if obj.auction_id:
            state = get_joining_state(
                obj.auction, trip=obj, active_count=active
            )
        else:
            state = {
                "passenger_count": active,
                "passenger_capacity": 1,
                "joining_until": None,
                "server_time": timezone.now().isoformat(),
                "can_join": False,
            }

        cache[obj.pk] = state
        return state

    # -- نقش و مالکیت درخواست --------------------------------------------

    def _user(self):
        request = self.context.get("request")
        return getattr(request, "user", None)

    def _is_passenger_view(self):
        return getattr(self._user(), "role", None) == "passenger"

    def _is_driver_view(self, obj):
        user = self._user()
        return (
            getattr(user, "role", None) == "driver"
            and getattr(user, "id", None) == obj.driver_id
        )

    def _my_row(self, obj):
        user = self._user()

        return next(
            (
                tp for tp in self._active_rows(obj)
                if tp.passenger_id == getattr(user, "id", None)
            ),
            None,
        )

    def get_final_fare(self, obj):
        if self._is_passenger_view():
            row = self._my_row(obj)
            return passenger_fare_of(row, obj) if row else None

        return obj.final_fare

    def get_total_fare(self, obj):
        return obj.final_fare if self._is_driver_view(obj) else None

    def get_payment(self, obj):
        """وضعیت پرداخت «همین مسافر»؛ برای راننده null."""

        if not self._is_passenger_view():
            return None

        row = self._my_row(obj)
        return passenger_payment_state(obj, row) if row else None

    def get_finance(self, obj):
        """خلاصه و جدول مالی همه‌ی مسافران؛ فقط برای راننده‌ی همین سفر."""

        if not self._is_driver_view(obj):
            return None

        return trip_finance(obj, self._active_rows(obj))

    def get_stops(self, obj):
        """
        ترتیب سوار کردن مسافران (فقط راننده). این‌جا مقصد هیچ مسافری
        نیست؛ فقط نقطه‌ی سوار شدن هر مسافر برای مسیریابی مرحله‌ای.
        """

        if not self._is_driver_view(obj):
            return None

        from .services import get_pickup_stops

        return [
            {
                "passenger_id": str(stop["passenger_id"]),
                "status": stop["status"],
                "order": stop["order"],
                "is_next": stop["is_next"],
                "pickup": _point(stop["pickup"]),
                "distance_m": stop["distance_m"],
            }
            for stop in get_pickup_stops(obj)
        ]

    def get_dropoff_zone(self, obj):
        """
        محدوده‌ی پیاده شدن «خودِ مسافر» (مرکز = مقصد شخصی او، شعاع از Policy).
        برای راننده و ادمین null است؛ مقصد دیگران هرگز ارسال نمی‌شود.
        """

        if not self._is_passenger_view():
            return None

        row = self._my_row(obj)

        if row is None:
            return None

        from .services import dropoff_point_of

        center = _point(dropoff_point_of(row))

        if center is None:
            return None

        return {
            "center": center,
            "radius_meters": get_dropoff_radius_meters(),
        }

    def get_rated(self, obj):
        """آیا این مسافر قبلاً به راننده‌ی همین سفر امتیاز داده است؟"""

        if not self._is_passenger_view():
            return None

        from apps.trust.models import DriverRating

        return DriverRating.objects.filter(
            trip=obj, passenger=self._user()
        ).exists()

    def get_passenger_count(self, obj):
        return self._joining(obj)["passenger_count"]

    def get_passenger_capacity(self, obj):
        return self._joining(obj)["passenger_capacity"]

    def get_joining_until(self, obj):
        return self._joining(obj)["joining_until"]

    def get_server_time(self, obj):
        return self._joining(obj)["server_time"]

    def get_can_join(self, obj):
        return self._joining(obj)["can_join"]

# ============================================================
# Admin Trip Report Serializers
# ============================================================


class AdminTripPassengerSerializer(serializers.ModelSerializer):
    """
    اطلاعات کامل یک Passenger داخل Trip برای Admin.
    """

    passenger_id = serializers.UUIDField(
        source="passenger.id",
        read_only=True,
    )

    passenger_phone = serializers.CharField(
        source="passenger.phone_number",
        read_only=True,
    )

    offer_id = serializers.UUIDField(
        source="auction_offer.id",
        read_only=True,
        allow_null=True,
    )

    offer_status = serializers.CharField(
        source="auction_offer.status",
        read_only=True,
        allow_null=True,
    )

    offer_compatibility_score = serializers.DecimalField(
        source="auction_offer.compatibility_score",
        max_digits=5,
        decimal_places=2,
        read_only=True,
        allow_null=True,
    )


    class Meta:
        model = TripPassenger

        fields = [
            "passenger_id",
            "passenger_phone",
            "offer_id",
            "offer_status",
            "offer_compatibility_score",
            "pickup_point",
            "dropoff_point",
            "fare",
            "pickup_order",
            "picked_up_at",
            "status",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields


class AdminPassengerRequestSerializer(serializers.Serializer):
    """
    اطلاعات Matching مربوط به Auction.

    چون PassengerRequest مستقیماً به TripPassenger
    متصل نیست، آن را به‌عنوان اطلاعات Matching در سطح Auction
    نمایش می‌دهیم.
    """

    id = serializers.UUIDField(
        read_only=True,
    )

    passenger_id = serializers.UUIDField(
        source="passenger.id",
        read_only=True,
    )

    passenger_phone = serializers.CharField(
        source="passenger.phone_number",
        read_only=True,
    )

    status = serializers.CharField(
        read_only=True,
    )

    compatibility_score = serializers.FloatField(
        read_only=True,
    )

    created_at = serializers.DateTimeField(
        read_only=True,
    )


class AdminTripSerializer(serializers.ModelSerializer):
    """
    Serializer کامل گزارش Trip برای Admin.

    شامل:

        Trip
        Driver
        Intent
        Auction
        Auction Offers
        Matching Requests
        Trip Passengers
    """

    # --------------------------------------------------------
    # Driver
    # --------------------------------------------------------

    driver_id = serializers.UUIDField(
        source="driver.id",
        read_only=True,
    )

    driver_phone = serializers.CharField(
        source="driver.phone_number",
        read_only=True,
    )

    driver_role = serializers.CharField(
        source="driver.role",
        read_only=True,
    )

    # --------------------------------------------------------
    # Intent
    # --------------------------------------------------------

    intent_id = serializers.UUIDField(
        source="auction.driver_intent.id",
        read_only=True,
        allow_null=True,
    )

    intent_status = serializers.CharField(
        source="auction.driver_intent.status",
        read_only=True,
        allow_null=True,
    )

    intent_origin = serializers.SerializerMethodField()

    intent_destination = serializers.SerializerMethodField()

    intent_locked_at = serializers.DateTimeField(
        source="auction.driver_intent.locked_at",
        read_only=True,
        allow_null=True,
    )

    # --------------------------------------------------------
    # Auction
    # --------------------------------------------------------

    auction_id = serializers.UUIDField(
        source="auction.id",
        read_only=True,
        allow_null=True,
    )

    auction_status = serializers.CharField(
        source="auction.status",
        read_only=True,
        allow_null=True,
    )

    discount_percent = serializers.DecimalField(
        source="auction.discount_percent",
        max_digits=5,
        decimal_places=2,
        read_only=True,
        allow_null=True,
    )

    auction_activated_at = serializers.DateTimeField(
        source="auction.activated_at",
        read_only=True,
        allow_null=True,
    )

    auction_expires_at = serializers.DateTimeField(
        source="auction.expires_at",
        read_only=True,
        allow_null=True,
    )

    auction_created_at = serializers.DateTimeField(
        source="auction.created_at",
        read_only=True,
        allow_null=True,
    )

    # --------------------------------------------------------
    # Policy references
    # --------------------------------------------------------

    time_window_id = serializers.PrimaryKeyRelatedField(
        source="auction.time_window",
        read_only=True,
        allow_null=True,
    )

    region_rule_id = serializers.PrimaryKeyRelatedField(
        source="auction.region_rule",
        read_only=True,
        allow_null=True,
    )

    # --------------------------------------------------------
    # Related data
    # --------------------------------------------------------

    passengers = AdminTripPassengerSerializer(
        source="trip_passengers",
        many=True,
        read_only=True,
    )

    passenger_requests = serializers.SerializerMethodField()

    # --------------------------------------------------------
    # Summary fields
    # --------------------------------------------------------

    passenger_count = serializers.SerializerMethodField()

    offer_count = serializers.SerializerMethodField()

    accepted_offer_count = serializers.SerializerMethodField()

    rejected_offer_count = serializers.SerializerMethodField()

    # --------------------------------------------------------
    # Meta
    # --------------------------------------------------------

    class Meta:
        model = Trip

        fields = [
            # Trip
            "id",
            "status",
            "route_polyline",
            "final_fare",
            "started_at",
            "ended_at",
            "created_at",
            "updated_at",

            # Driver
            "driver_id",
            "driver_phone",
            "driver_role",

            # Intent
            "intent_id",
            "intent_status",
            "intent_origin",
            "intent_destination",
            "intent_locked_at",

            # Auction
            "auction_id",
            "auction_status",
            "discount_percent",
            "auction_activated_at",
            "auction_expires_at",
            "auction_created_at",

            # Policy
            "time_window_id",
            "region_rule_id",

            # Statistics
            "passenger_count",
            "offer_count",
            "accepted_offer_count",
            "rejected_offer_count",

            # Related data
            "passengers",
            "passenger_requests",
        ]

        read_only_fields = fields

    # --------------------------------------------------------
    # Serializer Methods
    # --------------------------------------------------------

    def get_intent_origin(self, obj):
        """
        مختصات مبدأ Intent را به شکل GeoJSON برمی‌گرداند.
        """

        if not obj.auction_id:
            return None

        intent = obj.auction.driver_intent

        if not intent or not intent.origin_point:
            return None

        return {
            "type": "Point",
            "coordinates": [
                intent.origin_point.x,
                intent.origin_point.y,
            ],
        }

    def get_intent_destination(self, obj):
        """
        مختصات مقصد Intent را به شکل GeoJSON برمی‌گرداند.
        """

        if not obj.auction_id:
            return None

        intent = obj.auction.driver_intent

        if not intent or not intent.destination_point:
            return None

        return {
            "type": "Point",
            "coordinates": [
                intent.destination_point.x,
                intent.destination_point.y,
            ],
        }

    def get_passenger_count(self, obj):
        """
        تعداد Passengerهای واقعی Trip.
        """

        return len(obj.trip_passengers.all())

    def get_offer_count(self, obj):
        """
        تعداد کل Offerهای Auction.
        """

        if not obj.auction_id:
            return 0

        return len(obj.auction.offers.all())

    def get_accepted_offer_count(self, obj):
        """
        تعداد Offerهای پذیرفته‌شده.
        """

        if not obj.auction_id:
            return 0

        return sum(
            offer.status == "accepted"
            for offer in obj.auction.offers.all()
        )

    def get_rejected_offer_count(self, obj):
        """
        تعداد Offerهای ردشده.
        """

        if not obj.auction_id:
            return 0

        return sum(
            offer.status == "rejected"
            for offer in obj.auction.offers.all()
        )

    def get_passenger_requests(self, obj):
        if not obj.auction_id:
            return []

        result = []
        for offer in obj.auction.offers.all():
            req = offer.passenger_request
            if req is None:
                continue

            result.append({
                "id": str(req.id),
                "passenger_id": str(req.passenger_id),
                "passenger_phone": req.passenger.phone_number,
                "status": req.status,
                "offer_id": str(offer.id),
                "offer_status": offer.status,
                "compatibility_score": (
                    float(offer.compatibility_score)
                    if offer.compatibility_score is not None
                    else None
                ),
                "created_at": req.created_at.isoformat(),
            })

        return result


class NavigationSerializer(serializers.Serializer):
    provider = serializers.ChoiceField(
        choices=["google", "neshan"]
    )

    destination = serializers.DictField()

    def validate_destination(self, value):
        if not isinstance(value, dict):
            raise serializers.ValidationError(
                "Destination must be an object."
            )

        latitude = value.get("latitude")
        longitude = value.get("longitude")

        if latitude is None or longitude is None:
            raise serializers.ValidationError(
                "Latitude and longitude are required."
            )

        try:
            latitude = float(latitude)
            longitude = float(longitude)
        except (TypeError, ValueError):
            raise serializers.ValidationError(
                "Latitude and longitude must be numbers."
            )

        if not -90 <= latitude <= 90:
            raise serializers.ValidationError(
                "Latitude must be between -90 and 90."
            )

        if not -180 <= longitude <= 180:
            raise serializers.ValidationError(
                "Longitude must be between -180 and 180."
            )

        return {
            "latitude": latitude,
            "longitude": longitude,
        }


# ============================================================
# Admin Trip Filters (مشترک بین list و export)
# ============================================================

ADMIN_TRIP_ORDERING_FIELDS = [
    "created_at",
    "updated_at",
    "started_at",
    "ended_at",
    "status",
    "final_fare",
    "discount_percent",
    "passenger_count",
    "driver_phone",
]

ADMIN_TRIP_ORDERING_CHOICES = (
    ADMIN_TRIP_ORDERING_FIELDS
    + [f"-{f}" for f in ADMIN_TRIP_ORDERING_FIELDS]
)


class AdminTripFilterSerializer(serializers.Serializer):
    """
    اعتبارسنجی بدنه‌ی درخواست list و export.
    هر دو endpoint دقیقاً همین فیلترها را می‌گیرند.
    """

    # pagination (در export نادیده گرفته می‌شود)
    page = serializers.IntegerField(required=False, min_value=1, default=1)
    page_size = serializers.IntegerField(
        required=False, min_value=1, max_value=100, default=20
    )

    # جستجو
    search = serializers.CharField(
        required=False, allow_blank=True, max_length=100
    )

    # فیلترها
    status = serializers.ListField(
        child=serializers.ChoiceField(choices=Trip.Status.choices),
        required=False,
    )
    auction_status = serializers.CharField(
        required=False, allow_blank=True, max_length=30
    )
    driver_id = serializers.UUIDField(required=False)
    passenger_id = serializers.UUIDField(required=False)

    created_from = serializers.DateField(required=False)
    created_to = serializers.DateField(required=False)
    started_from = serializers.DateField(required=False)
    started_to = serializers.DateField(required=False)

    min_fare = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, min_value=0
    )
    max_fare = serializers.DecimalField(
        max_digits=12, decimal_places=2, required=False, min_value=0
    )
    min_discount = serializers.DecimalField(
        max_digits=5, decimal_places=2, required=False, min_value=0
    )
    max_discount = serializers.DecimalField(
        max_digits=5, decimal_places=2, required=False, min_value=0
    )

    has_passengers = serializers.BooleanField(required=False, allow_null=True)

    ordering = serializers.ChoiceField(
        choices=ADMIN_TRIP_ORDERING_CHOICES,
        required=False,
        default="-created_at",
    )

    def validate(self, attrs):
        pairs = [
            ("created_from", "created_to"),
            ("started_from", "started_to"),
            ("min_fare", "max_fare"),
            ("min_discount", "max_discount"),
        ]
        for lo, hi in pairs:
            if lo in attrs and hi in attrs and attrs[lo] > attrs[hi]:
                raise serializers.ValidationError(
                    {hi: f"{hi} نباید کوچکتر از {lo} باشد."}
                )
        return attrs