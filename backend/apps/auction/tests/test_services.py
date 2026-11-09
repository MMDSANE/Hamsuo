from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.gis.geos import Point
from django.test import TestCase

from apps.auction.models import Auction, AuctionOffer
from apps.auction.services import accept_auction
from apps.intent.models import DriverIntent
from apps.trip.models import Trip, TripPassenger
from apps.matching.models import PassengerRequest
from apps.policy import defaults
from apps.policy.models import PolicySetting

User = get_user_model()


class AcceptAuctionTripTests(TestCase):

    def setUp(self):
        # ساخت Driver تستی
        self.driver = User.objects.create_user(
            phone_number="09120000001",
            password="testpass123",
            role="driver",
        )

        # ساخت Passenger تستی
        self.passenger = User.objects.create_user(
            phone_number="09120000002",
            password="testpass123",
            role="passenger",
        )

        # ساخت Intent فعال برای Driver
        self.intent = DriverIntent.objects.create(
            driver=self.driver,
            origin_point=Point(51.3890, 35.6892),
            destination_point=Point(51.4200, 35.7200),
            status=DriverIntent.Status.ACTIVE,
        )

        # ساخت Auction فعال
        self.auction = Auction.objects.create(
            driver_intent=self.intent,
            discount_percent=Decimal("20.00"),
            status=Auction.Status.ACTIVE,
        )

        PolicySetting.objects.update_or_create(
            key=defaults.FARE_PER_KM,
            defaults={"value": Decimal("50000"), "is_active": True},
        )

        # accept_auction فقط Offerی را قبول می‌کند که PassengerRequest آن
        # MATCHED باشد؛ این همان وضعیتی است که Matching واقعی می‌سازد.
        self.passenger_request = PassengerRequest.objects.create(
            passenger=self.passenger,
            origin_point=Point(51.3900, 35.6900),
            destination_point=Point(51.4190, 35.7190),
            status=PassengerRequest.Status.MATCHED,
        )

        self.offer = AuctionOffer.objects.create(
            auction=self.auction,
            passenger=self.passenger,
            passenger_request=self.passenger_request,
            status=AuctionOffer.Status.PENDING,
        )

    def test_accept_auction_creates_trip(self):
        """
        با Accept کردن Auction باید Trip ساخته شود.
        """

        offer = accept_auction(
            auction=self.auction,
            passenger=self.passenger,
            compatibility_score=Decimal("0.85"),
        )

        self.assertEqual(
            offer.status,
            AuctionOffer.Status.ACCEPTED,
        )

        trip = Trip.objects.get(
            auction=self.auction,
        )

        self.assertEqual(
            trip.driver,
            self.driver,
        )

        self.assertEqual(
            trip.status,
            Trip.Status.PENDING,
        )

    def test_accept_auction_creates_trip_passenger(self):
        """
        Trip باید همراه با TripPassenger ساخته شود.
        """

        offer = accept_auction(
            auction=self.auction,
            passenger=self.passenger,
        )

        trip = Trip.objects.get(
            auction=self.auction,
        )

        trip_passenger = TripPassenger.objects.get(
            trip=trip,
        )

        self.assertEqual(
            trip_passenger.passenger,
            self.passenger,
        )

        self.assertEqual(
            trip_passenger.auction_offer,
            offer,
        )

        self.assertEqual(
            trip_passenger.status,
            TripPassenger.Status.BOOKED,
        )

    def test_accept_auction_closes_auction(self):
        """
        بعد از Accept شدن، Auction باید CLOSED شود.
        """

        accept_auction(
            auction=self.auction,
            passenger=self.passenger,
        )

        self.auction.refresh_from_db()

        self.assertEqual(
            self.auction.status,
            Auction.Status.CLOSED,
        )

    def test_accept_auction_creates_trip_for_correct_driver(self):
        """
        Trip باید فقط برای Driver مربوط به همان Auction ساخته شود.
        """

        accept_auction(
            auction=self.auction,
            passenger=self.passenger,
        )

        trip = Trip.objects.get(
            auction=self.auction,
        )

        self.assertEqual(
            trip.driver_id,
            self.driver.id,
        )

    def test_accept_auction_creates_only_one_trip(self):
        """
        برای یک Auction فقط یک Trip باید وجود داشته باشد.
        """

        accept_auction(
            auction=self.auction,
            passenger=self.passenger,
        )

        self.assertEqual(
            Trip.objects.filter(
                auction=self.auction,
            ).count(),
            1,
        )