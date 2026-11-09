from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.contrib.gis.geos import Point
from django.test import TestCase
from django.utils import timezone

from apps.auction.models import Auction, AuctionOffer
from apps.auction.serializers import AuctionSerializer
from apps.auction.services import accept_auction
from apps.intent.models import DriverIntent
from apps.matching.models import PassengerRequest
from apps.policy import defaults
from apps.policy.models import DiscountCap, PolicySetting
from apps.trip.models import Trip, TripPassenger
from apps.trip.serializers import TripSerializer
from apps.trip.services import cancel_trip, start_trip


User = get_user_model()


class JoiningStateApiTests(TestCase):
    """سقف تخفیف 40، ظرفیت 3، پنجره 60 ثانیه."""

    def setUp(self):
        self.driver = User.objects.create_user(
            phone_number="09120000001", password="x", role="driver"
        )
        self.p1 = self._passenger("09120000002")
        self.p2 = self._passenger("09120000003")

        self._set(defaults.FARE_PER_KM, 50000)
        self._set(defaults.MAX_PASSENGERS_PER_TRIP, 3)
        self._set(defaults.ADDITIONAL_PASSENGER_WINDOW_SECONDS, 60)
        DiscountCap.objects.create(name="global", max_percent=Decimal("40"))

        self.intent = DriverIntent.objects.create(
            driver=self.driver,
            origin_point=Point(51.3890, 35.6892, srid=4326),
            destination_point=Point(51.4200, 35.7200, srid=4326),
            status=DriverIntent.Status.ACTIVE,
        )
        self.auction = Auction.objects.create(
            driver_intent=self.intent,
            discount_percent=Decimal("40.00"),
            status=Auction.Status.ACTIVE,
        )

        for passenger in (self.p1, self.p2):
            self._offer(passenger)

    # -- helpers ----------------------------------------------------------

    def _passenger(self, phone):
        return User.objects.create_user(
            phone_number=phone, password="x", role="passenger"
        )

    def _set(self, key, value):
        PolicySetting.objects.update_or_create(
            key=key,
            defaults={"value": Decimal(value), "is_active": True},
        )

    def _offer(self, passenger):
        request = PassengerRequest.objects.create(
            passenger=passenger,
            origin_point=Point(51.3900, 35.6900, srid=4326),
            destination_point=Point(51.4190, 35.7190, srid=4326),
            status=PassengerRequest.Status.MATCHED,
        )
        return AuctionOffer.objects.create(
            auction=self.auction,
            passenger=passenger,
            passenger_request=request,
            status=AuctionOffer.Status.PENDING,
        )

    def _accept(self, passenger):
        return accept_auction(auction=self.auction, passenger=passenger)

    def _auction_data(self):
        auction = Auction.objects.get(pk=self.auction.pk)
        return AuctionSerializer(auction).data

    def _trip_data(self, viewer):
        trip = Trip.objects.get(auction=self.auction)
        context = {"request": SimpleNamespace(user=viewer)}
        return TripSerializer(trip, context=context).data

    # -- Auction ----------------------------------------------------------

    def test_before_first_accept_no_timer(self):
        data = self._auction_data()

        self.assertEqual(data["passenger_count"], 0)
        self.assertFalse(data["can_join"])
        self.assertIsNone(data["joining_until"])
        self.assertIn("server_time", data)

    def test_after_first_accept_timer_and_count(self):
        self._accept(self.p1)
        data = self._auction_data()

        self.assertEqual(data["passenger_count"], 1)
        self.assertEqual(data["passenger_capacity"], 3)
        self.assertTrue(data["can_join"])
        self.assertIsNotNone(data["joining_until"])
        self.assertIn("server_time", data)

    def test_timer_stops_when_window_ends_before_task_runs(self):
        self._accept(self.p1)
        Auction.objects.filter(pk=self.auction.pk).update(
            additional_passengers_until=timezone.now() - timedelta(seconds=1)
        )

        data = self._auction_data()

        self.assertFalse(data["can_join"])
        self.assertIsNone(data["joining_until"])

    def test_timer_stops_when_capacity_full(self):
        self._set(defaults.MAX_PASSENGERS_PER_TRIP, 2)
        self._accept(self.p1)
        self._accept(self.p2)

        data = self._auction_data()

        self.assertEqual(data["passenger_count"], 2)
        self.assertFalse(data["can_join"])
        self.assertIsNone(data["joining_until"])

    def test_timer_stops_when_trip_starts(self):
        self._accept(self.p1)
        start_trip(Trip.objects.get(auction=self.auction))

        data = self._auction_data()

        self.assertFalse(data["can_join"])
        self.assertIsNone(data["joining_until"])

    def test_single_passenger_trip_has_no_misleading_timer(self):
        Auction.objects.filter(pk=self.auction.pk).update(
            discount_percent=Decimal("39.00")
        )
        self._accept(self.p1)

        data = self._auction_data()

        self.assertEqual(data["passenger_capacity"], 1)
        self.assertFalse(data["can_join"])
        self.assertIsNone(data["joining_until"])

    # -- Trip -------------------------------------------------------------

    def test_trip_passenger_sees_only_self_driver_sees_all(self):
        self._accept(self.p1)
        self._accept(self.p2)

        as_p1 = self._trip_data(self.p1)
        as_driver = self._trip_data(self.driver)

        self.assertEqual(len(as_p1["passengers"]), 1)
        self.assertEqual(
            as_p1["passengers"][0]["passenger_phone"],
            self.p1.phone_number,
        )
        self.assertEqual(len(as_driver["passengers"]), 2)
        self.assertEqual(as_driver["passenger_count"], 2)
        self.assertEqual(as_driver["passenger_capacity"], 3)
        self.assertTrue(as_driver["can_join"])

    def test_trip_hides_cancelled_passenger_and_updates_count(self):
        self._accept(self.p1)
        self._accept(self.p2)
        cancel_trip(Trip.objects.get(auction=self.auction), self.p1)

        data = self._trip_data(self.driver)

        self.assertEqual(data["passenger_count"], 1)
        self.assertEqual(len(data["passengers"]), 1)
        self.assertEqual(
            data["passengers"][0]["passenger_phone"],
            self.p2.phone_number,
        )