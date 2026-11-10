"""
تست‌های جریان کامل سفر چندمسافره:
تایمر انتظار، مبلغ مستقل مسافران، سوار کردن مرحله‌ای، حریم خصوصی مقصد،
پرداخت مستقل، اعلان راننده، Callback تکراری و امتیازدهی.
"""

from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.contrib.gis.geos import Point
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.auction.models import Auction, AuctionOffer
from apps.auction.services import accept_auction
from apps.intent.models import DriverIntent
from apps.matching.models import PassengerRequest
from apps.policy import defaults
from apps.policy.models import DiscountCap, PolicySetting
from apps.settlement.models import Payment, Settlement
from apps.settlement.services import (
    process_gateway_callback,
    toman_to_rial,
    trip_finance,
)
from apps.trip.models import Trip, TripPassenger
from apps.trip.services import (
    cancel_trip,
    complete_trip,
    get_pickup_stops,
    pickup_passenger,
    start_trip,
)
from apps.trust.models import DriverRating

User = get_user_model()

# هر مسافر مقصد منحصربه‌فرد دارد تا نشت مقصد در پاسخ‌ها قابل تشخیص باشد.
DEST = {
    "p1": (51.4101, 35.7101),
    "p2": (51.4202, 35.7202),
    "p3": (51.4303, 35.7303),
}
# p1 نزدیک‌ترین به مبدأ راننده، p3 دورترین.
PICKUP = {
    "p1": (51.3895, 35.6895),
    "p2": (51.3990, 35.6990),
    "p3": (51.4100, 35.7100),
}


class SharedRideBase(TestCase):
    def setUp(self):
        self.driver = User.objects.create_user(
            phone_number="09120000001", password="x", role="driver",
            first_name="راننده", last_name="تست",
        )
        self.users = {}
        for i, key in enumerate(("p1", "p2", "p3"), start=2):
            self.users[key] = User.objects.create_user(
                phone_number=f"0912000000{i}", password="x", role="passenger",
                first_name=f"مسافر{i}", last_name="تست",
            )

        self._set(defaults.FARE_PER_KM, 50000)
        self._set(defaults.MAX_PASSENGERS_PER_TRIP, 3)
        self._set(defaults.ADDITIONAL_PASSENGER_WINDOW_SECONDS, 120)
        self._set(defaults.MAX_DESTINATION_DISTANCE_METERS, 750)
        DiscountCap.objects.create(name="global", max_percent=Decimal("40"))

        self.intent = DriverIntent.objects.create(
            driver=self.driver,
            origin_point=Point(51.3890, 35.6890, srid=4326),
            destination_point=Point(51.4300, 35.7300, srid=4326),
            status=DriverIntent.Status.ACTIVE,
        )
        self.auction = Auction.objects.create(
            driver_intent=self.intent,
            discount_percent=Decimal("40.00"),
            status=Auction.Status.ACTIVE,
            expires_at=timezone.now() + timedelta(minutes=10),
        )

        for key, user in self.users.items():
            self._offer(key, user)

    # -- helpers ----------------------------------------------------------

    def _set(self, key, value):
        PolicySetting.objects.update_or_create(
            key=key,
            defaults={"value": Decimal(str(value)), "is_active": True},
        )

    def _offer(self, key, user):
        request = PassengerRequest.objects.create(
            passenger=user,
            origin_point=Point(*PICKUP[key], srid=4326),
            destination_point=Point(*DEST[key], srid=4326),
            status=PassengerRequest.Status.MATCHED,
        )
        return AuctionOffer.objects.create(
            auction=self.auction,
            passenger=user,
            passenger_request=request,
            status=AuctionOffer.Status.PENDING,
        )

    def accept(self, key):
        return accept_auction(auction=self.auction, passenger=self.users[key])

    def trip(self):
        return Trip.objects.get(auction=self.auction)

    def expire_window(self):
        Auction.objects.filter(pk=self.auction.pk).update(
            additional_passengers_until=timezone.now() - timedelta(seconds=1)
        )

    def client(self, user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client


class WaitingWindowTests(SharedRideBase):
    def test_each_new_passenger_restarts_the_timer(self):
        self.accept("p1")
        self.auction.refresh_from_db()
        self.assertEqual(self.auction.additional_passenger_window_seconds, 120)

        # پنجره را تقریباً تمام‌شده می‌کنیم
        soon = timezone.now() + timedelta(seconds=5)
        Auction.objects.filter(pk=self.auction.pk).update(
            additional_passengers_until=soon
        )

        self.accept("p2")
        self.auction.refresh_from_db()

        remaining = (
            self.auction.additional_passengers_until - timezone.now()
        ).total_seconds()
        self.assertGreater(remaining, 100)

    def test_window_uses_snapshot_not_current_admin_setting(self):
        self.accept("p1")
        self._set(defaults.ADDITIONAL_PASSENGER_WINDOW_SECONDS, 10)
        self._set(defaults.MAX_PASSENGERS_PER_TRIP, 2)

        self.accept("p2")
        self.auction.refresh_from_db()

        remaining = (
            self.auction.additional_passengers_until - timezone.now()
        ).total_seconds()
        self.assertGreater(remaining, 100)
        self.assertEqual(self.auction.passenger_capacity, 3)

    def test_feature_switch_off_keeps_single_passenger(self):
        self._set(defaults.MULTI_PASSENGER_ENABLED, 0)

        self.accept("p1")
        self.auction.refresh_from_db()

        self.assertEqual(self.auction.status, Auction.Status.CLOSED)
        self.assertEqual(self.auction.passenger_capacity, 1)

    def test_full_capacity_stops_waiting(self):
        self.accept("p1")
        self.accept("p2")
        self.accept("p3")

        self.auction.refresh_from_db()
        self.assertEqual(self.auction.status, Auction.Status.CLOSED)

    def test_driver_cannot_start_while_waiting(self):
        self.accept("p1")

        with self.assertRaises(ValueError):
            start_trip(self.trip())


class DriverChoiceTests(SharedRideBase):
    def test_driver_choice_caps_capacity(self):
        Auction.objects.filter(pk=self.auction.pk).update(driver_max_passengers=2)

        self.accept("p1")
        self.accept("p2")

        self.auction.refresh_from_db()
        self.assertEqual(self.auction.passenger_capacity, 2)
        self.assertEqual(self.auction.status, Auction.Status.CLOSED)

        with self.assertRaises(Exception):
            self.accept("p3")

    def test_driver_declining_keeps_single_passenger(self):
        Auction.objects.filter(pk=self.auction.pk).update(driver_max_passengers=1)

        self.accept("p1")
        self.auction.refresh_from_db()

        self.assertEqual(self.auction.status, Auction.Status.CLOSED)

    def test_create_auction_validates_choice(self):
        from apps.auction.services import create_auction
        from core.exceptions import EligibilityError

        Auction.objects.filter(pk=self.auction.pk).delete()

        with self.assertRaises(EligibilityError):  # بیشتر از سقف ادمین
            create_auction(self.intent, Decimal("40"), max_passengers=4)

        with self.assertRaises(EligibilityError):  # تخفیف کمتر از سقف
            create_auction(self.intent, Decimal("30"), max_passengers=2)

        auction = create_auction(self.intent, Decimal("40"), max_passengers=2)
        self.assertEqual(auction.driver_max_passengers, 2)

    def test_dropoff_radius_is_admin_configurable(self):
        from apps.policy.services import get_dropoff_radius_meters

        self._set(defaults.DROPOFF_ZONE_RADIUS_METERS, 150)
        self.assertEqual(get_dropoff_radius_meters(), 150)


class FareTests(SharedRideBase):
    def test_each_passenger_pays_the_offer_not_a_split(self):
        self.accept("p1")
        self.accept("p2")
        self.accept("p3")

        trip = self.trip()
        fares = [tp.fare for tp in trip.trip_passengers.all()]

        self.assertEqual(len(fares), 3)
        self.assertTrue(all(f == fares[0] and f > 0 for f in fares))
        self.assertEqual(trip.final_fare, fares[0] * 3)

    def test_total_updates_when_passenger_leaves(self):
        self.accept("p1")
        self.accept("p2")
        fare = self.trip().trip_passengers.first().fare

        cancel_trip(self.trip(), self.users["p2"])

        self.assertEqual(self.trip().final_fare, fare)
        self.assertFalse(
            Settlement.objects.filter(passenger=self.users["p2"]).exists()
        )

    def test_settlement_is_created_per_passenger_with_own_amount(self):
        self.accept("p1")
        self.accept("p2")

        rows = Settlement.objects.filter(trip=self.trip())
        self.assertEqual(rows.count(), 2)
        for row in rows:
            self.assertEqual(
                row.amount,
                TripPassenger.objects.get(
                    trip=self.trip(), passenger=row.passenger
                ).fare,
            )

    def test_toman_to_rial_converts_exactly_once(self):
        self.assertEqual(toman_to_rial(Decimal("200000")), 2000000)


class PickupFlowTests(SharedRideBase):
    def setUp(self):
        super().setUp()
        self.accept("p3")  # عمداً دورترین اول پیوست
        self.accept("p1")
        self.accept("p2")
        self.expire_window()

    def test_nearest_passenger_is_first_stop(self):
        stops = get_pickup_stops(self.trip())

        self.assertEqual(stops[0]["passenger_id"], self.users["p1"].id)
        self.assertTrue(stops[0]["is_next"])
        self.assertEqual(
            [s["passenger_id"] for s in stops],
            [self.users[k].id for k in ("p1", "p2", "p3")],
        )
        self.assertEqual(sum(1 for s in stops if s["is_next"]), 1)

    def test_cannot_skip_the_stop_order(self):
        with self.assertRaises(ValueError):
            pickup_passenger(self.trip(), self.driver, self.users["p2"].id)

        self.assertEqual(
            TripPassenger.objects.filter(
                status=TripPassenger.Status.PICKED_UP
            ).count(),
            0,
        )

    def test_start_requires_everyone_picked_up(self):
        pickup_passenger(self.trip(), self.driver, self.users["p1"].id)

        with self.assertRaises(ValueError):
            start_trip(self.trip())

        pickup_passenger(self.trip(), self.driver, self.users["p2"].id)
        pickup_passenger(self.trip(), self.driver, self.users["p3"].id)

        self.assertEqual(start_trip(self.trip()).status, Trip.Status.ONGOING)

    def test_next_stop_advances_after_pickup(self):
        pickup_passenger(self.trip(), self.driver, self.users["p1"].id)

        stops = get_pickup_stops(self.trip())
        nxt = next(s for s in stops if s["is_next"])

        self.assertEqual(nxt["passenger_id"], self.users["p2"].id)
        self.assertEqual(stops[0]["status"], TripPassenger.Status.PICKED_UP)
        self.assertEqual(stops[0]["order"], 1)

    def test_double_click_is_idempotent(self):
        pickup_passenger(self.trip(), self.driver, self.users["p1"].id)
        pickup_passenger(self.trip(), self.driver, self.users["p1"].id)

        tp = TripPassenger.objects.get(
            trip=self.trip(), passenger=self.users["p1"]
        )
        self.assertEqual(tp.pickup_order, 1)

    def test_only_trip_driver_can_pickup(self):
        other = User.objects.create_user(
            phone_number="09129999999", password="x", role="driver"
        )

        with self.assertRaises(PermissionError):
            pickup_passenger(self.trip(), other, self.users["p1"].id)

    def test_pickup_blocked_while_window_open(self):
        Auction.objects.filter(pk=self.auction.pk).update(
            additional_passengers_until=timezone.now() + timedelta(seconds=60),
            passenger_capacity=4,
            status=Auction.Status.ACTIVE,
        )

        with self.assertRaises(ValueError):
            pickup_passenger(self.trip(), self.driver, self.users["p1"].id)

    def test_api_pickup_and_start(self):
        client = self.client(self.driver)

        for key in ("p1", "p2", "p3"):
            response = client.post(
                "/api/trip/pickup/",
                {"passenger_id": str(self.users[key].id)},
                format="json",
            )
            self.assertEqual(response.status_code, 200, response.content)

        response = client.post("/api/trip/start/", {}, format="json")
        self.assertEqual(response.status_code, 200, response.content)

    def test_api_pickup_out_of_order_is_400(self):
        response = self.client(self.driver).post(
            "/api/trip/pickup/",
            {"passenger_id": str(self.users["p3"].id)},
            format="json",
        )
        self.assertEqual(response.status_code, 400)


class PrivacyTests(SharedRideBase):
    def setUp(self):
        super().setUp()
        self.accept("p1")
        self.accept("p2")
        self.expire_window()

    def _json(self, user):
        response = self.client(user).get("/api/trip/current/")
        self.assertEqual(response.status_code, 200, response.content)
        return response.content.decode()

    def test_passenger_response_has_no_other_passenger_data(self):
        body = self._json(self.users["p1"])

        # مقصد/شماره/مبلغ مسافر دوم
        self.assertNotIn(self.users["p2"].phone_number, body)
        self.assertNotIn(str(self.users["p2"].id), body)
        self.assertNotIn("35.7202", body)
        self.assertNotIn("51.4202", body)
        # و بالعکس
        body2 = self._json(self.users["p2"])
        self.assertNotIn(self.users["p1"].phone_number, body2)
        self.assertNotIn("35.7101", body2)
        self.assertNotIn("51.4101", body2)

    def test_passenger_sees_only_own_dropoff_zone(self):
        data = self.client(self.users["p1"]).get("/api/trip/current/").json()

        zone = data["dropoff_zone"]
        self.assertAlmostEqual(zone["center"]["latitude"], DEST["p1"][1], places=4)
        self.assertAlmostEqual(zone["center"]["longitude"], DEST["p1"][0], places=4)
        # تنظیم نشده → حداکثر ۳۰۰ متر (نه کل تلورانس ۷۵۰ متری Matching)
        self.assertEqual(zone["radius_meters"], 300)
        self.assertIsNone(data["finance"])
        self.assertIsNone(data["stops"])
        self.assertIsNone(data["total_fare"])

    def test_passenger_final_fare_is_own_fare_not_total(self):
        data = self.client(self.users["p1"]).get("/api/trip/current/").json()
        trip = self.trip()
        own = TripPassenger.objects.get(trip=trip, passenger=self.users["p1"]).fare

        self.assertEqual(Decimal(data["final_fare"]), own)
        self.assertEqual(trip.final_fare, own * 2)

    def test_driver_sees_everything_needed(self):
        data = self.client(self.driver).get("/api/trip/current/").json()

        self.assertEqual(len(data["passengers"]), 2)
        for row in data["passengers"]:
            self.assertIsNotNone(row["dropoff"])
            self.assertIsNotNone(row["pickup"])
        self.assertEqual(len(data["stops"]), 2)
        self.assertEqual(Decimal(data["total_fare"]), self.trip().final_fare)
        self.assertEqual(len(data["finance"]["passengers"]), 2)


class PaymentTests(SharedRideBase):
    def setUp(self):
        super().setUp()
        for key in ("p1", "p2", "p3"):
            self.accept(key)
        self.expire_window()
        trip = self.trip()
        for key in ("p1", "p2", "p3"):
            pickup_passenger(trip, self.driver, self.users[key].id)
        start_trip(self.trip())

        self.payments = {}
        for key in ("p1", "p2", "p3"):
            payment = Payment.objects.create(
                trip=self.trip(),
                passenger=self.users[key],
                amount=TripPassenger.objects.get(
                    trip=self.trip(), passenger=self.users[key]
                ).fare,
                method=Payment.Method.CARD,
                status=Payment.Status.PENDING,
                authority=f"A-{key}",
            )
            self.payments[key] = payment

    def callback(self, key, status="OK", verify_ok=True):
        with mock.patch(
            "apps.settlement.payment_services.zarinpal.ZarinPalService.verify_payment",
            return_value=(
                {"success": True, "ref_id": f"REF-{key}"}
                if verify_ok
                else {"success": False, "message": "ناموفق"}
            ),
        ) as verify, mock.patch(
            "realtime.services.notify_group"
        ) as notify:
            with self.captureOnCommitCallbacks(execute=True):
                result = process_gateway_callback(f"A-{key}", status)
        return result, verify, notify

    def driver_payment_events(self, notify):
        return [
            c for c in notify.call_args_list
            if c.args[1] == "payment.paid" and c.args[0].startswith("driver_")
        ]

    def test_gateway_receives_rial_amount_from_database(self):
        _result, verify, _ = self.callback("p1")

        expected = toman_to_rial(self.payments["p1"].amount)
        self.assertEqual(verify.call_args.kwargs["amount"], expected)
        self.assertEqual(expected, int(self.payments["p1"].amount) * 10)

    def test_successful_payment_marks_only_that_passenger(self):
        result, _verify, _ = self.callback("p1")

        self.assertTrue(result.success)
        self.assertEqual(
            Payment.objects.get(authority="A-p1").status, Payment.Status.PAID
        )
        self.assertEqual(
            Payment.objects.get(authority="A-p2").status, Payment.Status.PENDING
        )
        self.assertEqual(
            Settlement.objects.get(
                trip=self.trip(), passenger=self.users["p1"]
            ).status,
            Settlement.Status.SETTLED,
        )
        self.assertEqual(
            Settlement.objects.get(
                trip=self.trip(), passenger=self.users["p2"]
            ).status,
            Settlement.Status.PENDING,
        )

    def test_driver_is_notified_once_even_for_duplicate_callback(self):
        _r1, _v1, notify1 = self.callback("p1")
        _r2, verify2, notify2 = self.callback("p1")

        self.assertEqual(len(self.driver_payment_events(notify1)), 1)
        self.assertEqual(len(self.driver_payment_events(notify2)), 0)
        verify2.assert_not_called()
        self.assertEqual(
            Payment.objects.filter(
                trip=self.trip(),
                passenger=self.users["p1"],
                status=Payment.Status.PAID,
            ).count(),
            1,
        )

    def test_notification_text_and_target(self):
        _r, _v, notify = self.callback("p1")
        event = self.driver_payment_events(notify)[0]

        self.assertEqual(event.args[0], f"driver_{self.driver.id}")
        payload = event.args[2]
        self.assertIn("لطفاً مبلغی از ایشان دریافت نکنید", payload["message"])
        self.assertEqual(payload["passenger_id"], str(self.users["p1"].id))

    def test_cancelled_payment_sends_no_notification(self):
        result, verify, notify = self.callback("p1", status="NOK")

        self.assertFalse(result.success)
        verify.assert_not_called()
        self.assertEqual(self.driver_payment_events(notify), [])
        self.assertEqual(
            Payment.objects.get(authority="A-p1").status, Payment.Status.FAILED
        )

    def test_failed_verification_sends_no_notification(self):
        result, _v, notify = self.callback("p1", verify_ok=False)

        self.assertFalse(result.success)
        self.assertEqual(self.driver_payment_events(notify), [])
        self.assertEqual(
            Payment.objects.get(authority="A-p1").status, Payment.Status.FAILED
        )

    def test_driver_finance_summary(self):
        self.callback("p1")
        self.callback("p3")

        finance = trip_finance(self.trip())
        fare = self.payments["p1"].amount

        self.assertEqual(finance["total"], fare * 3)
        self.assertEqual(finance["paid_total"], fare * 2)
        self.assertEqual(finance["unpaid_total"], fare)
        self.assertEqual(finance["paid_count"], 2)
        self.assertEqual(finance["unpaid_count"], 1)

        by_id = {r["passenger_id"]: r for r in finance["passengers"]}
        self.assertEqual(by_id[str(self.users["p2"].id)]["status"], "pending")
        self.assertEqual(by_id[str(self.users["p1"].id)]["status"], "paid")

    def test_passenger_sees_only_own_payment_state(self):
        self.callback("p1")

        data = self.client(self.users["p2"]).get("/api/trip/current/").json()

        self.assertIsNone(data["finance"])
        self.assertEqual(data["payment"]["passenger_id"], str(self.users["p2"].id))
        self.assertFalse(data["payment"]["is_paid"])

        data1 = self.client(self.users["p1"]).get("/api/trip/current/").json()
        self.assertTrue(data1["payment"]["is_paid"])

    def test_payment_not_allowed_before_trip_starts(self):
        from apps.settlement.payment_services.payment import create_zarinpal_payment
        from core.exceptions import BusinessLogicError

        Trip.objects.filter(pk=self.trip().pk).update(status=Trip.Status.PENDING)

        with self.assertRaises(BusinessLogicError):
            create_zarinpal_payment(
                trip=self.trip(),
                passenger=self.users["p1"],
                callback_url="http://x/cb",
            )

    def test_payment_amount_never_comes_from_client(self):
        from apps.settlement.payment_services.payment import create_zarinpal_payment

        Payment.objects.all().delete()

        with mock.patch(
            "apps.settlement.payment_services.zarinpal.ZarinPalService.request_payment",
            return_value={
                "success": True,
                "authority": "NEW-AUTH",
                "payment_url": "https://pay/NEW-AUTH",
            },
        ) as request:
            create_zarinpal_payment(
                trip=self.trip(),
                passenger=self.users["p1"],
                callback_url="http://x/cb",
            )

        fare = TripPassenger.objects.get(
            trip=self.trip(), passenger=self.users["p1"]
        ).fare
        self.assertEqual(request.call_args.kwargs["amount"], toman_to_rial(fare))
        self.assertEqual(Payment.objects.get(authority="NEW-AUTH").amount, fare)

    def test_paid_passenger_cannot_pay_again(self):
        from apps.settlement.payment_services.payment import create_zarinpal_payment
        from core.exceptions import BusinessLogicError

        self.callback("p1")

        with self.assertRaises(BusinessLogicError):
            create_zarinpal_payment(
                trip=self.trip(),
                passenger=self.users["p1"],
                callback_url="http://x/cb",
            )

    def test_payment_during_trip_survives_completion(self):
        self.callback("p1")
        complete_trip(self.trip())

        settlement = Settlement.objects.get(
            trip=self.trip(), passenger=self.users["p1"]
        )
        self.assertEqual(settlement.status, Settlement.Status.SETTLED)
        self.assertEqual(
            Settlement.objects.get(
                trip=self.trip(), passenger=self.users["p2"]
            ).status,
            Settlement.Status.PENDING,
        )
        self.assertEqual(
            Settlement.objects.filter(trip=self.trip()).count(), 3
        )

    def test_last_trip_reports_payment_and_rating_state(self):
        self.callback("p1")
        complete_trip(self.trip())

        data = self.client(self.users["p1"]).get("/api/trip/last/").json()
        self.assertTrue(data["payment"]["is_paid"])
        self.assertFalse(data["rated"])

        data2 = self.client(self.users["p2"]).get("/api/trip/last/").json()
        self.assertFalse(data2["payment"]["is_paid"])


class RatingTests(SharedRideBase):
    def setUp(self):
        super().setUp()
        self.accept("p1")
        self.expire_window()
        start_trip(self.trip())
        complete_trip(self.trip())

    def rate(self, user, **body):
        payload = {"trip_id": str(self.trip().id), "rating": 5}
        payload.update(body)
        return self.client(user).post("/api/trust/rate/", payload, format="json")

    def test_rating_is_saved_once(self):
        self.assertEqual(self.rate(self.users["p1"], comment="عالی").status_code, 201)
        self.assertEqual(self.rate(self.users["p1"]).status_code, 400)
        self.assertEqual(DriverRating.objects.count(), 1)

        data = self.client(self.users["p1"]).get("/api/trip/last/").json()
        self.assertTrue(data["rated"])

    def test_outsider_cannot_rate(self):
        self.assertEqual(self.rate(self.users["p2"]).status_code, 400)
        self.assertEqual(DriverRating.objects.count(), 0)

    def test_invalid_rating_value(self):
        self.assertEqual(self.rate(self.users["p1"], rating=9).status_code, 400)
        self.assertEqual(self.rate(self.users["p1"], rating="x").status_code, 400)
