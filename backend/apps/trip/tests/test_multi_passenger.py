from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.gis.geos import Point
from django.test import TestCase
from django.utils import timezone

from apps.auction.models import Auction, AuctionOffer
from apps.auction.services import accept_auction, close_due_additional_windows
from apps.intent.models import DriverIntent
from apps.matching.models import PassengerRequest
from apps.policy import defaults
from apps.policy.models import DiscountCap, PolicySetting
from apps.settlement.models import Settlement
from apps.trip.models import Trip, TripPassenger
from apps.trip.services import cancel_trip, complete_trip, start_trip


User = get_user_model()


class PassengerCancelTests(TestCase):
    """سقف تخفیف 40، ظرفیت 3، پنجره 60 ثانیه، تخفیف Auction = 40."""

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

        self.requests = {}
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
        self.requests[passenger.id] = request
        return AuctionOffer.objects.create(
            auction=self.auction,
            passenger=passenger,
            passenger_request=request,
            status=AuctionOffer.Status.PENDING,
        )

    def _accept(self, passenger):
        return accept_auction(auction=self.auction, passenger=passenger)

    def _trip(self):
        return Trip.objects.get(auction=self.auction)

    def _status(self, passenger):
        return TripPassenger.objects.get(
            trip=self._trip(), passenger=passenger
        ).status

    def _request_status(self, passenger):
        request = self.requests[passenger.id]
        request.refresh_from_db()
        return request.status

    def _expire_window(self):
        Auction.objects.filter(pk=self.auction.pk).update(
            additional_passengers_until=timezone.now() - timedelta(seconds=1)
        )

    # -- لغو مسافر --------------------------------------------------------

    def test_passenger_cancel_removes_only_that_passenger(self):
        self._accept(self.p1)
        self._accept(self.p2)

        cancel_trip(self._trip(), self.p1)

        trip = self._trip()
        self.assertEqual(trip.status, Trip.Status.PENDING)
        self.assertEqual(self._status(self.p1), TripPassenger.Status.CANCELLED)
        self.assertEqual(self._status(self.p2), TripPassenger.Status.BOOKED)
        self.assertEqual(
            self._request_status(self.p1), PassengerRequest.Status.CANCELLED
        )
        self.assertEqual(
            self._request_status(self.p2), PassengerRequest.Status.ACCEPTED
        )

        self.auction.refresh_from_db()
        self.assertEqual(self.auction.status, Auction.Status.ACTIVE)

    def test_cancelled_passenger_frees_capacity(self):
        self._accept(self.p1)
        self._accept(self.p2)
        cancel_trip(self._trip(), self.p1)

        self._accept(self.p3)

        active = TripPassenger.objects.exclude(
            status=TripPassenger.Status.CANCELLED
        )
        self.assertEqual(active.count(), 2)

    def test_passenger_cancel_is_idempotent(self):
        self._accept(self.p1)
        self._accept(self.p2)

        cancel_trip(self._trip(), self.p1)
        cancel_trip(self._trip(), self.p1)

        self.assertEqual(
            TripPassenger.objects.filter(
                status=TripPassenger.Status.CANCELLED
            ).count(),
            1,
        )

    def test_non_member_cannot_cancel(self):
        self._accept(self.p1)

        with self.assertRaises(PermissionError):
            cancel_trip(self._trip(), self.p3)

    def test_cancelled_passenger_can_rejoin(self):
        self._accept(self.p1)
        self._accept(self.p2)
        cancel_trip(self._trip(), self.p1)

        self._offer(self.p1)
        self._accept(self.p1)

        self.assertEqual(
            TripPassenger.objects.filter(
                trip=self._trip(), passenger=self.p1
            ).count(),
            1,
        )
        self.assertEqual(self._status(self.p1), TripPassenger.Status.BOOKED)

    # -- آخرین مسافر ------------------------------------------------------

    def test_last_passenger_cancel_with_open_window_keeps_trip(self):
        self._accept(self.p1)
        cancel_trip(self._trip(), self.p1)

        trip = self._trip()
        self.assertEqual(trip.status, Trip.Status.PENDING)

        with self.assertRaises(ValueError):
            start_trip(trip)

    def test_last_passenger_cancel_after_window_closed_cancels_trip(self):
        self._accept(self.p1)
        self._expire_window()
        close_due_additional_windows()

        cancel_trip(self._trip(), self.p1)

        self.assertEqual(self._trip().status, Trip.Status.CANCELLED)
        self.intent.refresh_from_db()
        self.assertEqual(self.intent.status, DriverIntent.Status.CANCELLED)

    def test_empty_trip_is_cancelled_when_window_closes(self):
        self._accept(self.p1)
        cancel_trip(self._trip(), self.p1)
        self._expire_window()

        self.assertEqual(close_due_additional_windows(), 1)

        self.assertEqual(self._trip().status, Trip.Status.CANCELLED)
        self.auction.refresh_from_db()
        self.assertEqual(self.auction.status, Auction.Status.CLOSED)

    # -- لغو راننده -------------------------------------------------------

    def test_driver_cancel_cancels_whole_trip(self):
        self._accept(self.p1)
        self._accept(self.p2)

        cancel_trip(self._trip(), self.driver)

        self.assertEqual(self._trip().status, Trip.Status.CANCELLED)
        self.assertEqual(
            self._request_status(self.p1), PassengerRequest.Status.CANCELLED
        )
        self.assertEqual(
            self._request_status(self.p2), PassengerRequest.Status.CANCELLED
        )
        self.auction.refresh_from_db()
        self.assertEqual(self.auction.status, Auction.Status.EXPIRED)

    # -- شروع و تکمیل -----------------------------------------------------

    def test_start_trip_blocked_while_waiting_for_more_passengers(self):
        self._accept(self.p1)

        with self.assertRaises(ValueError):
            start_trip(self._trip())

        self.assertEqual(self._trip().status, Trip.Status.PENDING)

    def test_start_trip_closes_joining(self):
        self._accept(self.p1)
        self._expire_window()  # پنجره تمام شده؛ Task بستن هنوز اجرا نشده
        start_trip(self._trip())

        self.auction.refresh_from_db()
        self.assertEqual(self.auction.status, Auction.Status.CLOSED)

    def test_complete_trip_affects_only_active_passengers(self):
        self._accept(self.p1)
        self._accept(self.p2)
        cancel_trip(self._trip(), self.p2)

        new_request = PassengerRequest.objects.create(
            passenger=self.p2,
            origin_point=Point(51.3900, 35.6900, srid=4326),
            destination_point=Point(51.4190, 35.7190, srid=4326),
            status=PassengerRequest.Status.PENDING,
        )

        self._expire_window()
        trip = start_trip(self._trip())
        complete_trip(trip)

        settlements = Settlement.objects.filter(trip=trip)
        self.assertEqual(settlements.count(), 1)
        self.assertEqual(settlements.get().passenger, self.p1)

        self.assertEqual(
            self._request_status(self.p1), PassengerRequest.Status.COMPLETED
        )
        new_request.refresh_from_db()
        self.assertEqual(new_request.status, PassengerRequest.Status.PENDING)