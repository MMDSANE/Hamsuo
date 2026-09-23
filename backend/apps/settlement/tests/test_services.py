from datetime import timedelta
from decimal import Decimal
from types import SimpleNamespace as NS

from django.contrib.gis.geos import Point
from django.test import TestCase
from django.utils import timezone

from apps.policy.defaults import FARE_PER_KM
from apps.policy.models import PolicySetting
from apps.settlement import services
from apps.settlement.models import Payment, RefundPolicy, Settlement
from apps.trip.models import Trip
from core.exceptions import BusinessLogicError, EligibilityError


def make_intent(origin=(51.30, 35.70), destination=(51.31, 35.70)):
    return NS(origin_point=Point(*origin), destination_point=Point(*destination))


class FareCalculationTests(TestCase):

    def test_default_fare_per_km(self):
        self.assertEqual(services.get_fare_per_km(), Decimal("50000"))

    def test_distance_and_fare_no_discount(self):
        intent = make_intent()
        distance = services.calculate_distance_km(intent)
        self.assertGreater(distance, 0)

        fare = services.calculate_fare(intent, discount_percent=0)
        expected = (distance * Decimal("50000")).quantize(Decimal("0.01"))
        self.assertEqual(fare, expected)

    def test_fare_with_discount(self):
        intent = make_intent()
        full_fare = services.calculate_fare(intent, discount_percent=0)
        discounted = services.calculate_fare(intent, discount_percent=20)
        self.assertEqual(discounted, (full_fare * Decimal("0.8")).quantize(Decimal("0.01")))

    def test_fare_uses_custom_policy_rate(self):
        PolicySetting.objects.create(key=FARE_PER_KM, value=Decimal("10000"))
        intent = make_intent()
        distance = services.calculate_distance_km(intent)
        fare = services.calculate_fare(intent, discount_percent=0)
        self.assertEqual(fare, (distance * Decimal("10000")).quantize(Decimal("0.01")))

    def test_full_discount_gives_zero_fare(self):
        intent = make_intent()
        self.assertEqual(services.calculate_fare(intent, discount_percent=100), Decimal("0.00"))


class SettlementCreationTests(TestCase):

    def setUp(self):
        self.trip = Trip.objects.create(status=Trip.Status.COMPLETED)
        self.intent = make_intent()

    def test_create_settlement(self):
        settlement = services.create_settlement_for_trip(self.trip, self.intent, 10)
        self.assertEqual(settlement.status, Settlement.Status.PENDING)
        self.assertGreater(settlement.amount, 0)

    def test_duplicate_settlement_rejected(self):
        services.create_settlement_for_trip(self.trip, self.intent, 10)
        with self.assertRaises(BusinessLogicError):
            services.create_settlement_for_trip(self.trip, self.intent, 10)


class PaymentTests(TestCase):

    def setUp(self):
        self.trip = Trip.objects.create(status=Trip.Status.COMPLETED)
        self.settlement = services.create_settlement_for_trip(self.trip, make_intent(), 0)

    def test_record_and_mark_paid_settles(self):
        payment = services.record_payment(self.settlement, Payment.Method.WALLET)
        self.assertEqual(payment.status, Payment.Status.PENDING)

        services.mark_payment_paid(payment)
        payment.refresh_from_db()
        self.settlement.refresh_from_db()

        self.assertEqual(payment.status, Payment.Status.PAID)
        self.assertIsNotNone(payment.paid_at)
        self.assertEqual(self.settlement.status, Settlement.Status.SETTLED)
        self.assertEqual(self.settlement.payment_id, payment.id)

    def test_mark_failed(self):
        payment = services.record_payment(self.settlement, Payment.Method.CARD)
        services.mark_payment_failed(payment)
        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.FAILED)


class RefundTests(TestCase):

    def setUp(self):
        self.trip = Trip.objects.create(status=Trip.Status.COMPLETED)
        self.settlement = services.create_settlement_for_trip(self.trip, make_intent(), 0)
        payment = services.record_payment(self.settlement, Payment.Method.WALLET)
        services.mark_payment_paid(payment)
        self.settlement.refresh_from_db()
        self.completed_at = timezone.now() - timedelta(hours=2)

    def test_no_active_policy_raises(self):
        with self.assertRaises(EligibilityError):
            services.request_refund(self.settlement, self.completed_at)

    def test_full_refund_within_window(self):
        RefundPolicy.objects.create(
            name="Early", max_refund_percent=Decimal("100"), valid_hours_after_trip=24
        )
        settlement = services.request_refund(self.settlement, self.completed_at)
        self.assertEqual(settlement.status, Settlement.Status.REFUNDED)
        self.assertEqual(settlement.refund_amount, settlement.amount)

    def test_partial_refund(self):
        RefundPolicy.objects.create(
            name="Partial", max_refund_percent=Decimal("40"), valid_hours_after_trip=24
        )
        settlement = services.request_refund(self.settlement, self.completed_at)
        self.assertEqual(settlement.status, Settlement.Status.PARTIALLY_REFUNDED)
        self.assertEqual(
            settlement.refund_amount,
            (settlement.amount * Decimal("0.4")).quantize(Decimal("0.01")),
        )

    def test_expired_window_is_ignored(self):
        RefundPolicy.objects.create(
            name="Too late", max_refund_percent=Decimal("100"), valid_hours_after_trip=1
        )
        with self.assertRaises(EligibilityError):
            services.request_refund(self.settlement, self.completed_at)

    def test_most_generous_active_policy_wins(self):
        RefundPolicy.objects.create(
            name="Low", max_refund_percent=Decimal("20"), valid_hours_after_trip=24
        )
        RefundPolicy.objects.create(
            name="High", max_refund_percent=Decimal("60"), valid_hours_after_trip=24
        )
        settlement = services.request_refund(self.settlement, self.completed_at)
        self.assertEqual(
            settlement.refund_amount,
            (settlement.amount * Decimal("0.6")).quantize(Decimal("0.01")),
        )

    def test_inactive_policy_is_ignored(self):
        RefundPolicy.objects.create(
            name="Off", max_refund_percent=Decimal("100"),
            valid_hours_after_trip=24, is_active=False,
        )
        with self.assertRaises(EligibilityError):
            services.request_refund(self.settlement, self.completed_at)

    def test_refund_on_pending_settlement_rejected(self):
        trip2 = Trip.objects.create(status=Trip.Status.COMPLETED)
        pending_settlement = services.create_settlement_for_trip(trip2, make_intent(), 0)
        RefundPolicy.objects.create(
            name="Any", max_refund_percent=Decimal("50"), valid_hours_after_trip=24
        )
        with self.assertRaises(BusinessLogicError):
            services.request_refund(pending_settlement, self.completed_at)
