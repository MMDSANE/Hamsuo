"""
Intent Serializers
===================
تبدیل داده بین فرمت API (JSON) و مدل‌های DriverIntent / LockedDestination.
"""

from decimal import Decimal

from django.contrib.gis.geos import Point
from rest_framework import serializers

from apps.settlement.services import calculate_fare

from .models import DriverIntent, LockedDestination


class PointInputSerializer(serializers.Serializer):
    """
    ساختار ورودی یک نقطه جغرافیایی از سمت Frontend.
    Frontend مختصات را به‌صورت latitude/longitude ساده می‌فرستد
    و این سریالایزر آن را به Point تبدیل می‌کند.
    """

    latitude = serializers.FloatField(min_value=-90, max_value=90)
    longitude = serializers.FloatField(min_value=-180, max_value=180)

    def to_point(self):
        """تبدیل داده اعتبارسنجی‌شده به شیء Point جغرافیایی."""
        data = self.validated_data

        return Point(
            data["longitude"],
            data["latitude"],
            srid=4326,
        )


class DriverIntentCreateSerializer(serializers.Serializer):
    """
    ورودی ثبت Intent جدید.

    علاوه بر مبدأ و مقصد، اطلاعات اولیه Auction نیز از همین درخواست
    دریافت می‌شود تا بعد از فعال شدن Intent، Auction به‌صورت خودکار ساخته شود.

    discount_percent:
        درصد تخفیفی که راننده برای سفر پیشنهاد می‌دهد.

    duration_minutes:
        مدت فعال بودن Auction.
        اختیاری است و اگر ارسال نشود، مقدار پیش‌فرض سرویس Auction استفاده می‌شود.
    """

    origin = PointInputSerializer()
    destination = PointInputSerializer()

    # میزان تخفیف پیشنهادی راننده برای Auction
    # نکته: سقف واقعی تخفیف پویا و از Policy است (فعلاً حداکثر پیش‌فرض ۳۰٪)
    # و ممکن است بسته به منطقه/ساعت کمتر باشد؛ رد آن در create_auction اتفاق می‌افتد.
    discount_percent = serializers.FloatField(
        min_value=0.01,
    )

    # مدت Auction؛ در صورت عدم ارسال، create_auction مقدار پیش‌فرض خودش را استفاده می‌کند.
    duration_minutes = serializers.IntegerField(
        min_value=1,
        required=False,
        allow_null=True,
    )

    # تعداد مسافری که راننده می‌خواهد (فقط با حداکثر تخفیف؛ ۱ = همسفر نمی‌خواهم).
    # سقف و شرایط را create_auction در Backend اعتبارسنجی می‌کند.
    max_passengers = serializers.IntegerField(
        min_value=1,
        required=False,
        allow_null=True,
    )

    def validate(self, attrs):
        """
        بررسی اینکه مبدأ و مقصد کاملاً یکسان نباشند.

        بررسی دقیق فاصله مبدأ و مقصد در Service انجام می‌شود.
        """

        origin = attrs["origin"]
        destination = attrs["destination"]

        if (
            origin["latitude"] == destination["latitude"]
            and origin["longitude"] == destination["longitude"]
        ):
            raise serializers.ValidationError(
                "مبدأ و مقصد نمی‌توانند یکسان باشند."
            )

        return attrs


class LockedDestinationSerializer(serializers.ModelSerializer):
    """نمایش اطلاعات مقصد قفل‌شده در خروجی API."""

    class Meta:
        model = LockedDestination
        fields = ["locked_point", "locked_at"]


class DriverIntentSerializer(serializers.ModelSerializer):
    """
    خروجی کامل یک DriverIntent برای نمایش به کلاینت.
    شامل اطلاعات Lock (در صورت وجود) به‌صورت nested.
    """

    locked_destination = LockedDestinationSerializer(read_only=True)
    driver_id = serializers.UUIDField(
        source="driver.id",
        read_only=True,
    )

    # اطلاعات Auction (در صورت ساخته شدن) — تخفیف نهایی و قیمتی
    # که راننده بعد از ثبت باید ببیند.
    discount_percent = serializers.SerializerMethodField()
    final_price = serializers.SerializerMethodField()
    expires_at = serializers.SerializerMethodField()
    server_time = serializers.SerializerMethodField()
    passenger_count = serializers.SerializerMethodField()
    passenger_capacity = serializers.SerializerMethodField()
    multi_eligible = serializers.SerializerMethodField()

    class Meta:
        model = DriverIntent

        fields = [
            "id",
            "driver_id",
            "origin_point",
            "destination_point",
            "status",
            "locked_at",
            "locked_destination",
            "discount_percent",
            "final_price",
            "expires_at",
            "server_time",
            "passenger_count",
            "passenger_capacity",
            "multi_eligible",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields

    def get_discount_percent(self, obj) -> Decimal | None:
        auction = getattr(obj, "auction", None)
        return auction.discount_percent if auction else None

    def get_final_price(self, obj) -> Decimal | None:
        auction = getattr(obj, "auction", None)

        if auction is None:
            return None

        return calculate_fare(obj, auction.discount_percent)

    def get_expires_at(self, obj):
        auction = getattr(obj, "auction", None)
        return auction.expires_at if auction else None

    def _joining(self, obj):
        """وضعیت همسفرها از منبع واحد Backend (فقط وقتی Auction وجود دارد)."""

        cache = self.__dict__.setdefault("_joining_cache", {})

        if obj.pk not in cache:
            from apps.auction.services import get_joining_state

            auction = getattr(obj, "auction", None)
            cache[obj.pk] = get_joining_state(auction) if auction else None

        return cache[obj.pk]

    def get_server_time(self, obj):
        from django.utils import timezone

        return timezone.now().isoformat()

    def get_passenger_count(self, obj):
        state = self._joining(obj)
        return state["passenger_count"] if state else 0

    def get_passenger_capacity(self, obj):
        state = self._joining(obj)
        return state["passenger_capacity"] if state else 1

    def get_multi_eligible(self, obj):
        state = self._joining(obj)
        return state["multi_eligible"] if state else False


class AdminDriverIntentSerializer(serializers.ModelSerializer):
    """
    خروجی مخصوص پنل Admin — شامل اطلاعات خوانا از راننده
    و مختصات به فرمت ساده lat/lng.
    """

    driver_id = serializers.UUIDField(
        source="driver.id",
        read_only=True,
    )

    driver_phone_number = serializers.CharField(
        source="driver.phone_number",
        read_only=True,
    )

    driver_full_name = serializers.SerializerMethodField()

    origin = serializers.SerializerMethodField()
    destination = serializers.SerializerMethodField()

    discount_percent = serializers.SerializerMethodField()
    final_price = serializers.SerializerMethodField()

    class Meta:
        model = DriverIntent

        fields = [
            "id",
            "driver_id",
            "driver_phone_number",
            "driver_full_name",
            "origin",
            "destination",
            "status",
            "locked_at",
            "discount_percent",
            "final_price",
            "created_at",
            "updated_at",
        ]

        read_only_fields = fields

    def get_driver_full_name(self, obj):
        first = getattr(obj.driver, "first_name", "") or ""
        last = getattr(obj.driver, "last_name", "") or ""

        full_name = f"{first} {last}".strip()

        return full_name or None

    def get_origin(self, obj):
        return {
            "latitude": obj.origin_point.y,
            "longitude": obj.origin_point.x,
        }

    def get_destination(self, obj):
        return {
            "latitude": obj.destination_point.y,
            "longitude": obj.destination_point.x,
        }

    def get_discount_percent(self, obj) -> Decimal | None:
        auction = getattr(obj, "auction", None)
        return auction.discount_percent if auction else None

    def get_final_price(self, obj) -> Decimal | None:
        auction = getattr(obj, "auction", None)

        if auction is None:
            return None

        return calculate_fare(obj, auction.discount_percent)