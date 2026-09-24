"""
Trip API Serializers

این فایل فقط وظیفهٔ تبدیل و اعتبارسنجی داده‌های API را دارد.

Business Logic مربوط به Trip داخل services.py قرار دارد
و Serializer مستقیماً وضعیت Trip را تغییر نمی‌دهد.
"""

from rest_framework import serializers

from .models import Trip, TripPassenger


class TripPassengerSerializer(serializers.ModelSerializer):
    """
    اطلاعات یک مسافر داخل Trip را برمی‌گرداند.
    """

    passenger_id = serializers.UUIDField(
        source="passenger.id",
        read_only=True,
    )

    class Meta:
        model = TripPassenger
        fields = [
            "passenger_id",
            "pickup_point",
            "dropoff_point",
            "status",
            "created_at",
        ]
        read_only_fields = fields


class TripSerializer(serializers.ModelSerializer):
    """
    اطلاعات کامل Trip برای Frontend.

    هیچ IDای برای عملیات داخل URL استفاده نمی‌شود.
    trip_id فقط در Response وجود دارد تا Frontend بتواند
    رکورد را در State خودش شناسایی کند.
    """

    passengers = TripPassengerSerializer(
        source="trip_passengers",
        many=True,
        read_only=True,
    )

    final_fare = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = Trip

        fields = [
            "id",
            "status",
            "route_polyline",
            "final_fare",
            "started_at",
            "ended_at",
            "created_at",
            "updated_at",
            "passengers",
        ]

        read_only_fields = fields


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

    passenger_requests = AdminPassengerRequestSerializer(
        source="auction.matched_passenger_requests",
        many=True,
        read_only=True,
    )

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
