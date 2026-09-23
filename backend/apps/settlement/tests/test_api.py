from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from apps.settlement import services
from apps.settlement.models import RefundPolicy
from apps.settlement.tests.test_services import make_intent
from apps.trip.models import Trip

User = get_user_model()


class RefundPolicyApiTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        admin = User.objects.create_user(username="admin", password="x", role=User.Role.ADMIN)
        driver = User.objects.create_user(username="driver", password="x", role=User.Role.DRIVER)
        self.admin = admin
        self.driver = driver

    def test_non_admin_rejected(self):
        self.client.force_authenticate(self.driver)
        response = self.client.get("/api/settlement/refund-policies/")
        self.assertEqual(response.status_code, 403)

    def test_create_and_update(self):
        self.client.force_authenticate(self.admin)

        response = self.client.post(
            "/api/settlement/refund-policies/",
            {"name": "Early", "max_refund_percent": "100", "valid_hours_after_trip": 24},
        )
        self.assertEqual(response.status_code, 201, response.data)
        policy_id = response.data["id"]

        response = self.client.post(
            "/api/settlement/refund-policies/update/",
            {"id": policy_id, "max_refund_percent": "50"},
        )
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(Decimal(response.data["max_refund_percent"]), Decimal("50.00"))

    def test_invalid_percent_rejected(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            "/api/settlement/refund-policies/",
            {"name": "Bad", "max_refund_percent": "150", "valid_hours_after_trip": 24},
        )
        self.assertEqual(response.status_code, 400)


class PaymentSettlementReadOnlyApiTests(TestCase):

    def setUp(self):
        self.client = APIClient()
        admin = User.objects.create_user(username="admin", password="x", role=User.Role.ADMIN)
        self.client.force_authenticate(admin)

        trip = Trip.objects.create(status=Trip.Status.COMPLETED)
        self.settlement = services.create_settlement_for_trip(trip, make_intent(), 10)

    def test_settlements_list(self):
        response = self.client.get("/api/settlement/settlements/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

    def test_payments_list_empty_until_recorded(self):
        response = self.client.get("/api/settlement/payments/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 0)
