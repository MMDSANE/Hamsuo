from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.gis.geos import Point
from django.test import TestCase

from apps.policy import defaults
from apps.policy.models import PolicySetting
from apps.auction.models import Auction, AuctionOffer
from apps.intent.models import DriverIntent
from apps.trip.models import Trip, TripPassenger
from apps.trip.services import (
    complete_trip,
    create_trip_from_accepted_offer,
    start_trip,
)


User = get_user_model()


class TripServiceTests(TestCase):
    """
    تست‌های Service Layer مربوط به Trip.

    سناریوی اصلی:

        DriverIntent(ACTIVE)
                ↓
             Auction
                ↓
        AuctionOffer(ACCEPTED)
                ↓
              Trip
                ↓
         TripPassenger
                ↓
        start_trip()
                ↓
        complete_trip()
                ↓
        DriverIntent(COMPLETED)
    """

    def setUp(self):
        """
        داده‌های پایه‌ای موردنیاز تمام تست‌ها را ایجاد می‌کند.
        """

        # ساخت راننده تستی.
        self.driver = User.objects.create_user(
            phone_number="09120000001",
            password="testpass123",
            role="driver",
        )

        # ساخت مسافر تستی.
        self.passenger = User.objects.create_user(
            phone_number="09120000002",
            password="testpass123",
            role="passenger",
        )

        # مختصات ساده برای تست PostGIS.
        self.origin = Point(51.3890, 35.6892, srid=4326)
        self.destination = Point(51.4100, 35.7000, srid=4326)

        # Intent فعال؛ مستقیماً ساخته می‌شود چون هدف این تست‌ها
        # خود Trip Service است، نه Intent Service.
        self.intent = DriverIntent.objects.create(
            driver=self.driver,
            origin_point=self.origin,
            destination_point=self.destination,
            status=DriverIntent.Status.ACTIVE,
        )

        # Auction فعال مربوط به Intent.
        self.auction = Auction.objects.create(
            driver_intent=self.intent,
            discount_percent=10.00,
            status=Auction.Status.ACTIVE,
        )

        # Offer پذیرفته‌شده توسط Passenger.
        self.accepted_offer = AuctionOffer.objects.create(
            auction=self.auction,
            passenger=self.passenger,
            status=AuctionOffer.Status.ACCEPTED,
        )

        # نرخ هر کیلومتر دیگر Hardcode نیست و باید در Policy وجود داشته باشد.
        PolicySetting.objects.update_or_create(
            key=defaults.FARE_PER_KM,
            defaults={"value": Decimal("50000"), "is_active": True},
        )

    # ========================================================
    # create_trip_from_accepted_offer
    # ========================================================

    def test_create_trip_from_accepted_offer_creates_trip(self):
        """
        Offer پذیرفته‌شده باید یک Trip و یک TripPassenger بسازد.
        """

        trip = create_trip_from_accepted_offer(
            self.accepted_offer
        )

        # Trip باید ساخته شده باشد.
        self.assertIsNotNone(trip)

        # Trip باید به Auction مربوط باشد.
        self.assertEqual(trip.auction, self.auction)

        # راننده باید همان DriverIntent باشد.
        self.assertEqual(trip.driver, self.driver)

        # Trip جدید باید PENDING باشد.
        self.assertEqual(
            trip.status,
            Trip.Status.PENDING,
        )

        # باید دقیقاً یک TripPassenger ایجاد شده باشد.
        self.assertEqual(
            TripPassenger.objects.filter(trip=trip).count(),
            1,
        )

        trip_passenger = TripPassenger.objects.get(
            trip=trip
        )

        # Passenger باید همان مسافر Offer باشد.
        self.assertEqual(
            trip_passenger.passenger,
            self.passenger,
        )

        # Offer باید به TripPassenger متصل شده باشد.
        self.assertEqual(
            trip_passenger.auction_offer,
            self.accepted_offer,
        )

        # وضعیت Passenger باید BOOKED باشد.
        self.assertEqual(
            trip_passenger.status,
            TripPassenger.Status.BOOKED,
        )

    def test_create_trip_rejects_non_accepted_offer(self):
        """
        Offer غیر ACCEPTED نباید بتواند Trip ایجاد کند.
        """

        self.accepted_offer.status = AuctionOffer.Status.REJECTED
        self.accepted_offer.save(
            update_fields=["status", "updated_at"]
        )

        with self.assertRaises(ValueError):
            create_trip_from_accepted_offer(
                self.accepted_offer
            )

        # نباید هیچ Trip ساخته شده باشد.
        self.assertEqual(
            Trip.objects.count(),
            0,
        )

    def test_create_trip_is_idempotent(self):
        """
        اگر برای Auction قبلاً Trip ساخته شده باشد،
        اجرای دوباره Service نباید Trip تکراری بسازد.
        """

        first_trip = create_trip_from_accepted_offer(
            self.accepted_offer
        )

        second_trip = create_trip_from_accepted_offer(
            self.accepted_offer
        )

        # هر دو باید به همان Trip اشاره کنند.
        self.assertEqual(
            first_trip.id,
            second_trip.id,
        )

        # فقط یک Trip باید وجود داشته باشد.
        self.assertEqual(
            Trip.objects.count(),
            1,
        )

        # فقط یک TripPassenger باید وجود داشته باشد.
        self.assertEqual(
            TripPassenger.objects.count(),
            1,
        )

    # ========================================================
    # start_trip
    # ========================================================

    def test_start_trip_changes_pending_to_ongoing(self):
        """
        Trip در حالت PENDING باید با start_trip به ONGOING برود.
        """

        trip = create_trip_from_accepted_offer(
            self.accepted_offer
        )

        started_trip = start_trip(trip)

        # وضعیت باید ONGOING شده باشد.
        self.assertEqual(
            started_trip.status,
            Trip.Status.ONGOING,
        )

        # زمان شروع باید ثبت شده باشد.
        self.assertIsNotNone(
            started_trip.started_at
        )

    def test_start_trip_rejects_non_pending_trip(self):
        """
        Trip غیر PENDING نباید دوباره Start شود.
        """

        trip = create_trip_from_accepted_offer(
            self.accepted_offer
        )

        trip.status = Trip.Status.ONGOING
        trip.save(
            update_fields=["status", "updated_at"]
        )

        with self.assertRaises(ValueError):
            start_trip(trip)

    # ========================================================
    # complete_trip
    # ========================================================

    def test_complete_trip_completes_trip_and_intent(self):
        """
        Complete کردن Trip باید:

            Trip → COMPLETED
            Intent → COMPLETED
        """

        trip = create_trip_from_accepted_offer(
            self.accepted_offer
        )

        # ابتدا Trip را شروع می‌کنیم.
        trip = start_trip(trip)

        # سپس Trip را کامل می‌کنیم.
        completed_trip = complete_trip(trip)

        # Trip باید COMPLETED شده باشد.
        self.assertEqual(
            completed_trip.status,
            Trip.Status.COMPLETED,
        )

        # زمان پایان باید ثبت شده باشد.
        self.assertIsNotNone(
            completed_trip.ended_at
        )

        # Intent را مجدداً از دیتابیس می‌خوانیم.
        self.intent.refresh_from_db()

        # Intent نیز باید COMPLETED شده باشد.
        self.assertEqual(
            self.intent.status,
            DriverIntent.Status.COMPLETED,
        )

    def test_complete_trip_rejects_non_ongoing_trip(self):
        """
        Trip غیر ONGOING نباید Complete شود.
        """

        trip = create_trip_from_accepted_offer(
            self.accepted_offer
        )

        # Trip هنوز PENDING است.
        with self.assertRaises(ValueError):
            complete_trip(trip)

        # Intent نباید تغییر کرده باشد.
        self.intent.refresh_from_db()

        self.assertEqual(
            self.intent.status,
            DriverIntent.Status.ACTIVE,
        )
