from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.gis.geos import Point
from django.test import TestCase
from django.utils import timezone

from apps.auction.models import Auction, AuctionOffer
from apps.auction.services import (
    accept_auction,
    close_due_additional_windows,
    get_active_auctions,
)
from apps.intent.models import DriverIntent
from apps.matching.models import PassengerRequest
from apps.policy import defaults
from apps.policy.models import DiscountCap, PolicySetting
from apps.trip.models import Trip, TripPassenger
from apps.trip.services import start_trip
from core.exceptions import InvalidStateTransitionError


User = get_user_model()


class MultiPassengerAcceptTests(TestCase):
    """
    قوانین پذیرش چندمسافره:
    سقف تخفیف = 40، ظرفیت = 3، پنجره = 60 ثانیه.
    """

    def setUp(self):
        self.driver = User.objects.create_user(
            phone_number="09120000001", password="x", role="driver"
        )
        self.p1 = self._passenger("09120000002")
        self.p2 = self._passenger("09120000003")
        self.p3 = self._passenger("09120000004")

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

        for passenger in (self.p1, self.p2, self.p3):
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

    def _expire_window(self):
        Auction.objects.filter(pk=self.auction.pk).update(
            additional_passengers_until=timezone.now() - timedelta(seconds=1)
        )

    # -- فعال‌سازی --------------------------------------------------------

    def test_discount_equal_to_cap_enables_multi_passenger(self):
        self._accept(self.p1)
        self.auction.refresh_from_db()

        self.assertEqual(self.auction.status, Auction.Status.ACTIVE)
        self.assertEqual(self.auction.passenger_capacity, 3)
        self.assertIsNotNone(self.auction.additional_passengers_until)

    def test_discount_below_cap_stays_single_passenger(self):
        Auction.objects.filter(pk=self.auction.pk).update(
            discount_percent=Decimal("39.00")
        )
        self.auction.refresh_from_db()

        self._accept(self.p1)
        self.auction.refresh_from_db()

        self.assertEqual(self.auction.status, Auction.Status.CLOSED)
        self.assertIsNone(self.auction.additional_passengers_until)
        self.assertEqual(self.auction.passenger_capacity, 1)

    # -- پیوستن -----------------------------------------------------------

    def test_second_passenger_joins_same_trip_with_same_fare(self):
        self._accept(self.p1)
        self._accept(self.p2)

        self.assertEqual(Trip.objects.filter(auction=self.auction).count(), 1)

        trip = Trip.objects.get(auction=self.auction)
        self.assertEqual(trip.trip_passengers.count(), 2)
        self.assertEqual(trip.status, Trip.Status.PENDING)

        # مبلغ هر مسافر یکسان و مستقل است؛ مبلغ کل سفر مجموع آن‌هاست.
        rows = list(trip.trip_passengers.all())
        self.assertEqual(rows[0].fare, rows[1].fare)
        self.assertEqual(trip.final_fare, rows[0].fare * 2)

    def test_same_passenger_cannot_accept_twice(self):
        self._accept(self.p1)

        with self.assertRaises(InvalidStateTransitionError):
            self._accept(self.p1)

        self.assertEqual(TripPassenger.objects.count(), 1)

    # -- پنجره ------------------------------------------------------------

    def test_join_rejected_after_window_ends(self):
        self._accept(self.p1)
        self._expire_window()

        with self.assertRaises(InvalidStateTransitionError):
            self._accept(self.p2)

        self.assertEqual(TripPassenger.objects.count(), 1)

    def test_window_end_does_not_start_trip(self):
        self._accept(self.p1)
        self._expire_window()

        closed = close_due_additional_windows()

        self.assertEqual(closed, 1)

        self.auction.refresh_from_db()
        trip = Trip.objects.get(auction=self.auction)

        self.assertEqual(self.auction.status, Auction.Status.CLOSED)
        self.assertEqual(trip.status, Trip.Status.PENDING)
        self.assertIsNone(trip.started_at)
        self.assertEqual(trip.trip_passengers.count(), 1)

    def test_open_window_is_not_closed_by_task(self):
        self._accept(self.p1)

        self.assertEqual(close_due_additional_windows(), 0)

        self.auction.refresh_from_db()
        self.assertEqual(self.auction.status, Auction.Status.ACTIVE)

    def test_expired_window_hidden_from_active_list_before_task_runs(self):
        self._accept(self.p1)
        self.assertIn(self.auction, list(get_active_auctions()))

        self._expire_window()

        self.assertNotIn(self.auction, list(get_active_auctions()))

    # -- ظرفیت ------------------------------------------------------------

    def test_capacity_full_closes_auction_and_blocks_next(self):
        self._set(defaults.MAX_PASSENGERS_PER_TRIP, 2)

        self._accept(self.p1)
        self._accept(self.p2)

        self.auction.refresh_from_db()
        self.assertEqual(self.auction.status, Auction.Status.CLOSED)

        with self.assertRaises(InvalidStateTransitionError):
            self._accept(self.p3)

        self.assertEqual(TripPassenger.objects.count(), 2)

    def test_cancelled_passenger_does_not_occupy_capacity(self):
        self._set(defaults.MAX_PASSENGERS_PER_TRIP, 2)

        self._accept(self.p1)
        TripPassenger.objects.filter(passenger=self.p1).update(
            status=TripPassenger.Status.CANCELLED
        )

        self._accept(self.p2)
        self._accept(self.p3)

        active = TripPassenger.objects.exclude(
            status=TripPassenger.Status.CANCELLED
        )
        self.assertEqual(active.count(), 2)

    # -- شروع سفر ---------------------------------------------------------

    def test_join_rejected_after_driver_starts_trip(self):
        self._accept(self.p1)
        trip = Trip.objects.get(auction=self.auction)
        start_trip(trip)

        # start_trip خودش پنجره را بسته است
        self.auction.refresh_from_db()
        self.assertEqual(self.auction.status, Auction.Status.CLOSED)

        with self.assertRaises(InvalidStateTransitionError):
            self._accept(self.p2)

        self.assertEqual(close_due_additional_windows(), 0)