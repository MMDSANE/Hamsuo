from decimal import Decimal

from django.contrib.gis.geos import Point
from rest_framework.test import APIClient
from django.test import TestCase

from apps.accounts.models import User
from apps.policy import defaults
from apps.policy.models import DiscountCap, PolicySetting, RegionRule
from apps.policy.services import (
    get_additional_passenger_window_seconds,
    get_discount_cap_for_intent,
    get_max_passengers_per_trip,
    is_multi_passenger_enabled,
)


class FakeIntent:
    """فقط همان فیلدهایی که سرویس‌های Policy می‌خوانند."""

    def __init__(self, origin, destination):
        self.origin_point = origin
        self.destination_point = destination


def make_intent(lng=51.40, lat=35.70):
    return FakeIntent(Point(lng, lat), Point(lng + 0.05, lat + 0.05))


def square(lng, lat, d=0.5):
    return {
        "type": "Polygon",
        "coordinates": [[
            [lng - d, lat - d], [lng + d, lat - d],
            [lng + d, lat + d], [lng - d, lat + d],
            [lng - d, lat - d],
        ]],
    }


def set_setting(key, value):
    PolicySetting.objects.update_or_create(
        key=key, defaults={"value": Decimal(str(value)), "is_active": True}
    )


class MultiPassengerSettingsTests(TestCase):
    def test_missing_records_do_not_raise(self):
        self.assertEqual(get_max_passengers_per_trip(), 1)
        self.assertEqual(get_additional_passenger_window_seconds(), 0)

    def test_values_come_from_database(self):
        set_setting(defaults.MAX_PASSENGERS_PER_TRIP, 4)
        set_setting(defaults.ADDITIONAL_PASSENGER_WINDOW_SECONDS, 45)

        self.assertEqual(get_max_passengers_per_trip(), 4)
        self.assertEqual(get_additional_passenger_window_seconds(), 45)

    def test_inactive_record_is_treated_as_missing(self):
        PolicySetting.objects.create(
            key=defaults.MAX_PASSENGERS_PER_TRIP,
            value=Decimal("4"),
            is_active=False,
        )
        self.assertEqual(get_max_passengers_per_trip(), 1)


class MultiPassengerEligibilityTests(TestCase):
    def setUp(self):
        set_setting(defaults.MAX_PASSENGERS_PER_TRIP, 4)
        DiscountCap.objects.create(name="global", max_percent=Decimal("40"))
        self.intent = make_intent()

    def test_enabled_only_at_exact_cap(self):
        self.assertTrue(is_multi_passenger_enabled(self.intent, Decimal("40.00")))
        self.assertTrue(is_multi_passenger_enabled(self.intent, 40))
        self.assertFalse(is_multi_passenger_enabled(self.intent, Decimal("39.00")))
        self.assertFalse(is_multi_passenger_enabled(self.intent, Decimal("39.99")))

    def test_disabled_when_capacity_is_one(self):
        set_setting(defaults.MAX_PASSENGERS_PER_TRIP, 1)
        self.assertFalse(is_multi_passenger_enabled(self.intent, Decimal("40")))

    def test_disabled_when_policy_incomplete(self):
        DiscountCap.objects.all().delete()
        self.assertFalse(is_multi_passenger_enabled(self.intent, Decimal("40")))

    def test_lowest_global_cap_wins(self):
        DiscountCap.objects.create(name="stricter", max_percent=Decimal("35"))
        self.assertEqual(get_discount_cap_for_intent(self.intent), Decimal("35"))
        self.assertTrue(is_multi_passenger_enabled(self.intent, Decimal("35")))
        self.assertFalse(is_multi_passenger_enabled(self.intent, Decimal("40")))

    def test_regional_cap_lower_than_global_applies(self):
        RegionRule.objects.create(
            name="busy",
            status=RegionRule.Status.LIMITED,
            max_discount_percent=Decimal("30"),
            boundary=square(51.40, 35.70),
        )
        self.assertEqual(get_discount_cap_for_intent(self.intent), Decimal("30"))
        self.assertTrue(is_multi_passenger_enabled(self.intent, Decimal("30")))
        self.assertFalse(is_multi_passenger_enabled(self.intent, Decimal("40")))

    def test_regional_cap_higher_than_global_is_ignored(self):
        RegionRule.objects.create(
            name="loose",
            status=RegionRule.Status.LIMITED,
            max_discount_percent=Decimal("60"),
            boundary=square(51.40, 35.70),
        )
        self.assertEqual(get_discount_cap_for_intent(self.intent), Decimal("40"))

    def test_region_elsewhere_does_not_apply(self):
        RegionRule.objects.create(
            name="far",
            status=RegionRule.Status.LIMITED,
            max_discount_percent=Decimal("10"),
            boundary=square(46.00, 38.00),
        )
        self.assertEqual(get_discount_cap_for_intent(self.intent), Decimal("40"))

    def test_inactive_region_is_ignored(self):
        RegionRule.objects.create(
            name="off",
            status=RegionRule.Status.LIMITED,
            max_discount_percent=Decimal("10"),
            boundary=square(51.40, 35.70),
            is_active=False,
        )
        self.assertEqual(get_discount_cap_for_intent(self.intent), Decimal("40"))


class MultiPassengerSettingsApiTests(TestCase):
    def setUp(self):
        admin = User.objects.create_user(
            phone_number="+989120000001", role=User.Role.ADMIN
        )
        self.client = APIClient()
        self.client.force_authenticate(admin)
        self.url = "/api/policy/settings/update/"

    def test_admin_can_set_new_keys(self):
        r = self.client.post(
            self.url,
            {"key": defaults.MAX_PASSENGERS_PER_TRIP, "value": 3}, format="json",
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(get_max_passengers_per_trip(), 3)

        r = self.client.post(
            self.url,
            {"key": defaults.ADDITIONAL_PASSENGER_WINDOW_SECONDS, "value": 90},
            format="json",
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(get_additional_passenger_window_seconds(), 90)

    def test_validation_rejects_bad_values(self):
        for key, value in [
            (defaults.MAX_PASSENGERS_PER_TRIP, 0),
            (defaults.MAX_PASSENGERS_PER_TRIP, 9),
            (defaults.MAX_PASSENGERS_PER_TRIP, 2.5),
            (defaults.ADDITIONAL_PASSENGER_WINDOW_SECONDS, 0),
            (defaults.ADDITIONAL_PASSENGER_WINDOW_SECONDS, 3601),
        ]:
            r = self.client.post(
                self.url, {"key": key, "value": value}, format="json"
            )
            self.assertEqual(r.status_code, 400, (key, value))

    def test_new_keys_appear_in_settings_list(self):
        set_setting(defaults.MAX_PASSENGERS_PER_TRIP, 4)
        r = self.client.get("/api/policy/settings/")
        self.assertEqual(r.status_code, 200)
        rows = r.json()
        rows = rows.get("results", rows) if isinstance(rows, dict) else rows
        self.assertIn(
            defaults.MAX_PASSENGERS_PER_TRIP, [row["key"] for row in rows]
        )