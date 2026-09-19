from datetime import datetime, time
from decimal import Decimal
from types import SimpleNamespace

from django.contrib.gis.geos import Point
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase
from django.utils import timezone

from apps.policy import defaults, services
from apps.policy.geo import point_in_boundary, validate_boundary
from apps.policy.models import DiscountCap, PolicySetting, RegionRule, TimeWindow
from core.exceptions import EligibilityError

# 2026-09-19 شنبه است (weekday = 5)
SATURDAY = (2026, 9, 19)
SUNDAY = (2026, 9, 20)


def at(day, hour, minute=0):
    return timezone.make_aware(datetime(*day, hour, minute))


def square(x0, y0, x1, y1):
    return {
        "type": "Polygon",
        "coordinates": [[[x0, y0], [x0, y1], [x1, y1], [x1, y0], [x0, y0]]],
    }


def make_intent(origin=(50, 50), destination=(60, 60)):
    """Intent ساختگی؛ ارزیابی Policy فقط به origin/destination نیاز دارد."""

    return SimpleNamespace(
        origin_point=Point(*origin),
        destination_point=Point(*destination),
    )


class GeoTests(SimpleTestCase):

    def test_point_inside_and_outside(self):
        boundary = square(0, 0, 10, 10)
        self.assertTrue(point_in_boundary(Point(5, 5), boundary))
        self.assertFalse(point_in_boundary(Point(15, 5), boundary))

    def test_hole_is_excluded(self):
        boundary = {
            "type": "Polygon",
            "coordinates": [
                [[0, 0], [0, 10], [10, 10], [10, 0], [0, 0]],
                [[4, 4], [4, 6], [6, 6], [6, 4], [4, 4]],
            ],
        }
        self.assertTrue(point_in_boundary(Point(2, 2), boundary))
        self.assertFalse(point_in_boundary(Point(5, 5), boundary))

    def test_multipolygon_and_feature(self):
        multi = {
            "type": "MultiPolygon",
            "coordinates": [
                square(0, 0, 10, 10)["coordinates"],
                square(20, 20, 30, 30)["coordinates"],
            ],
        }
        self.assertTrue(point_in_boundary(Point(25, 25), multi))

        feature = {"type": "Feature", "geometry": square(0, 0, 10, 10)}
        self.assertTrue(point_in_boundary(Point(5, 5), feature))

    def test_invalid_boundary_contains_nothing(self):
        self.assertFalse(point_in_boundary(Point(5, 5), {"type": "Point"}))
        self.assertFalse(point_in_boundary(Point(5, 5), None))

    def test_validate_boundary(self):
        validate_boundary(square(0, 0, 10, 10))

        with self.assertRaises(ValidationError):
            validate_boundary({"type": "Point", "coordinates": [1, 2]})

        with self.assertRaises(ValidationError):
            validate_boundary(
                {"type": "Polygon", "coordinates": [[[0, 0], [1, 1]]]}
            )


class SettingsTests(TestCase):

    def test_default_when_no_row(self):
        self.assertEqual(services.get_min_driver_rating(), Decimal("4.00"))
        self.assertEqual(services.get_daily_auction_quota(), 3)
        self.assertEqual(services.get_default_auction_duration_minutes(), 10)
        self.assertEqual(services.get_min_trip_distance_meters(), 500)
        self.assertEqual(services.get_min_acceptable_score(), 0.5)

    def test_db_value_overrides_default(self):
        PolicySetting.objects.create(key=defaults.DAILY_AUCTION_QUOTA, value=5)
        self.assertEqual(services.get_daily_auction_quota(), 5)

    def test_inactive_row_is_ignored(self):
        PolicySetting.objects.create(
            key=defaults.DAILY_AUCTION_QUOTA,
            value=9,
            is_active=False,
        )
        self.assertEqual(services.get_daily_auction_quota(), 3)

    def test_unknown_key_raises(self):
        with self.assertRaises(KeyError):
            services.get_setting("does_not_exist")

    def test_score_weights_are_normalized(self):
        self.assertEqual(services.get_score_weights(), (0.4, 0.6))

        PolicySetting.objects.create(key=defaults.ORIGIN_SCORE_WEIGHT, value=1)
        PolicySetting.objects.create(key=defaults.DESTINATION_SCORE_WEIGHT, value=1)

        origin, destination = services.get_score_weights()
        self.assertAlmostEqual(origin, 0.5)
        self.assertAlmostEqual(destination, 0.5)

    def test_matching_params_defaults_and_override(self):
        params = services.get_matching_params()
        self.assertEqual(params.max_origin_distance_meters, 5000.0)
        self.assertEqual(params.max_destination_distance_meters, 5000.0)
        self.assertEqual(params.min_acceptable_score, 0.5)
        self.assertEqual(
            (params.origin_weight, params.destination_weight), (0.4, 0.6)
        )

        PolicySetting.objects.create(key=defaults.MIN_ACCEPTABLE_SCORE, value=Decimal("0.7"))
        self.assertEqual(services.get_matching_params().min_acceptable_score, 0.7)

    def test_setting_validation(self):
        with self.assertRaises(ValidationError):
            PolicySetting(key=defaults.MIN_DRIVER_RATING, value=6).full_clean()

        with self.assertRaises(ValidationError):
            PolicySetting(key=defaults.DAILY_AUCTION_QUOTA, value=2.5).full_clean()

        PolicySetting(key=defaults.DAILY_AUCTION_QUOTA, value=4).full_clean()


class DiscountCapTests(TestCase):

    def test_default_cap(self):
        self.assertEqual(services.get_global_discount_cap(), Decimal("30.00"))

    def test_lowest_active_cap_wins(self):
        DiscountCap.objects.create(name="a", max_percent=Decimal("25"))
        DiscountCap.objects.create(name="b", max_percent=Decimal("15"))
        DiscountCap.objects.create(name="c", max_percent=Decimal("5"), is_active=False)
        self.assertEqual(services.get_global_discount_cap(), Decimal("15.00"))


class GlobalTimeRuleTests(TestCase):

    def test_no_rules_allows_everything(self):
        decision = services.check_auction_allowed(make_intent(), at(SATURDAY, 8))
        self.assertEqual(decision.max_discount_percent, Decimal("30.00"))
        self.assertIsNone(decision.time_window)
        self.assertIsNone(decision.region_rule)

    def test_blocked_window(self):
        TimeWindow.objects.create(
            name="Morning peak",
            rule_type=TimeWindow.RuleType.BLOCKED,
            start_time=time(7),
            end_time=time(9),
        )

        with self.assertRaises(EligibilityError):
            services.check_auction_allowed(make_intent(), at(SATURDAY, 8))

        # پایان بازه غیرشامل است.
        services.check_auction_allowed(make_intent(), at(SATURDAY, 9))
        services.check_auction_allowed(make_intent(), at(SATURDAY, 6, 59))

    def test_inactive_window_is_ignored(self):
        TimeWindow.objects.create(
            name="Off",
            start_time=time(7),
            end_time=time(9),
            is_active=False,
        )
        services.check_auction_allowed(make_intent(), at(SATURDAY, 8))

    def test_days_of_week(self):
        TimeWindow.objects.create(
            name="Saturday peak",
            start_time=time(7),
            end_time=time(9),
            days_of_week=[5],
        )

        with self.assertRaises(EligibilityError):
            services.check_auction_allowed(make_intent(), at(SATURDAY, 8))

        services.check_auction_allowed(make_intent(), at(SUNDAY, 8))

    def test_window_crossing_midnight(self):
        TimeWindow.objects.create(
            name="Night block",
            start_time=time(22),
            end_time=time(2),
        )

        for hour in (22, 23, 0, 1):
            with self.assertRaises(EligibilityError):
                services.check_auction_allowed(make_intent(), at(SUNDAY, hour))

        services.check_auction_allowed(make_intent(), at(SUNDAY, 2))
        services.check_auction_allowed(make_intent(), at(SUNDAY, 12))

    def test_crossing_midnight_uses_start_day(self):
        # بازه شنبه 22:00 تا 02:00؛ بخش بعد از نیمه‌شب متعلق به شنبه است.
        TimeWindow.objects.create(
            name="Saturday night",
            start_time=time(22),
            end_time=time(2),
            days_of_week=[5],
        )

        with self.assertRaises(EligibilityError):
            services.check_auction_allowed(make_intent(), at(SATURDAY, 23))

        with self.assertRaises(EligibilityError):
            services.check_auction_allowed(make_intent(), at(SUNDAY, 1))

        services.check_auction_allowed(make_intent(), at(SUNDAY, 23))
        services.check_auction_allowed(make_intent(), at(SATURDAY, 1))

    def test_allowed_windows_act_as_whitelist(self):
        window = TimeWindow.objects.create(
            name="Low demand",
            rule_type=TimeWindow.RuleType.ALLOWED,
            start_time=time(10),
            end_time=time(14),
        )

        decision = services.check_auction_allowed(make_intent(), at(SATURDAY, 11))
        self.assertEqual(decision.time_window, window)

        with self.assertRaises(EligibilityError):
            services.check_auction_allowed(make_intent(), at(SATURDAY, 16))

    def test_blocked_beats_allowed(self):
        TimeWindow.objects.create(
            name="Low demand",
            rule_type=TimeWindow.RuleType.ALLOWED,
            start_time=time(10),
            end_time=time(14),
        )
        TimeWindow.objects.create(
            name="Lunch peak",
            rule_type=TimeWindow.RuleType.BLOCKED,
            start_time=time(12),
            end_time=time(13),
        )

        with self.assertRaises(EligibilityError):
            services.check_auction_allowed(make_intent(), at(SATURDAY, 12, 30))

        services.check_auction_allowed(make_intent(), at(SATURDAY, 11))

    def test_window_validation(self):
        with self.assertRaises(ValidationError):
            TimeWindow(
                name="x", start_time=time(8), end_time=time(8)
            ).full_clean()

        with self.assertRaises(ValidationError):
            TimeWindow(
                name="x", start_time=time(8), end_time=time(9), days_of_week=[7]
            ).full_clean()

        TimeWindow(
            name="x", start_time=time(8), end_time=time(9), days_of_week=[0, 6]
        ).full_clean()


class RegionRuleTests(TestCase):

    def setUp(self):
        self.now = at(SATURDAY, 8)

    def make_region(self, **kwargs):
        defaults_ = {
            "name": "Center",
            "boundary": square(0, 0, 10, 10),
        }
        defaults_.update(kwargs)
        return RegionRule.objects.create(**defaults_)

    def test_intent_outside_region_is_unaffected(self):
        self.make_region(status=RegionRule.Status.BLOCKED)
        decision = services.check_auction_allowed(make_intent(), self.now)
        self.assertIsNone(decision.region_rule)

    def test_blocked_region_by_origin_or_destination(self):
        self.make_region(status=RegionRule.Status.BLOCKED)

        with self.assertRaises(EligibilityError):
            services.check_auction_allowed(
                make_intent(origin=(5, 5), destination=(60, 60)), self.now
            )

        with self.assertRaises(EligibilityError):
            services.check_auction_allowed(
                make_intent(origin=(60, 60), destination=(5, 5)), self.now
            )

    def test_inactive_region_is_ignored(self):
        self.make_region(status=RegionRule.Status.BLOCKED, is_active=False)
        services.check_auction_allowed(
            make_intent(origin=(5, 5), destination=(6, 6)), self.now
        )

    def test_region_without_boundary_is_ignored(self):
        self.make_region(status=RegionRule.Status.BLOCKED, boundary=None)
        services.check_auction_allowed(
            make_intent(origin=(5, 5), destination=(6, 6)), self.now
        )

    def test_region_blocked_only_in_its_window(self):
        region = self.make_region(status=RegionRule.Status.FREE)
        TimeWindow.objects.create(
            name="Region peak",
            rule_type=TimeWindow.RuleType.BLOCKED,
            start_time=time(7),
            end_time=time(9),
            region_rule=region,
        )
        intent = make_intent(origin=(5, 5), destination=(6, 6))

        with self.assertRaises(EligibilityError):
            services.check_auction_allowed(intent, at(SATURDAY, 8))

        # خارج از بازه منطقه مجاز است.
        decision = services.check_auction_allowed(intent, at(SATURDAY, 12))
        self.assertEqual(decision.region_rule, region)

        # همان بازه برای مسیر خارج از منطقه اثری ندارد.
        services.check_auction_allowed(make_intent(), at(SATURDAY, 8))

    def test_region_window_does_not_leak_into_global_rules(self):
        region = self.make_region()
        TimeWindow.objects.create(
            name="Region peak",
            start_time=time(7),
            end_time=time(9),
            region_rule=region,
        )
        services.check_auction_allowed(make_intent(), at(SATURDAY, 8))

    def test_limited_region_lowers_cap(self):
        region = self.make_region(
            status=RegionRule.Status.LIMITED,
            max_discount_percent=Decimal("10"),
        )
        decision = services.check_auction_allowed(
            make_intent(origin=(5, 5), destination=(6, 6)), self.now
        )
        self.assertEqual(decision.max_discount_percent, Decimal("10"))
        self.assertEqual(decision.region_rule, region)

    def test_region_cap_cannot_exceed_global_cap(self):
        self.make_region(
            status=RegionRule.Status.LIMITED,
            max_discount_percent=Decimal("50"),
        )
        decision = services.check_auction_allowed(
            make_intent(origin=(5, 5), destination=(6, 6)), self.now
        )
        self.assertEqual(decision.max_discount_percent, Decimal("30.00"))

    def test_lowest_regional_cap_wins(self):
        self.make_region(
            name="A",
            status=RegionRule.Status.LIMITED,
            max_discount_percent=Decimal("20"),
        )
        strict = self.make_region(
            name="B",
            status=RegionRule.Status.LIMITED,
            max_discount_percent=Decimal("12"),
            boundary=square(40, 40, 70, 70),
        )
        decision = services.check_auction_allowed(
            make_intent(origin=(5, 5), destination=(60, 60)), self.now
        )
        self.assertEqual(decision.max_discount_percent, Decimal("12"))
        self.assertEqual(decision.region_rule, strict)

    def test_region_validation(self):
        with self.assertRaises(ValidationError):
            RegionRule(
                name="x",
                status=RegionRule.Status.LIMITED,
                max_discount_percent=None,
            ).full_clean()

        with self.assertRaises(ValidationError):
            RegionRule(
                name="x",
                boundary={"type": "Point", "coordinates": [1, 2]},
            ).full_clean()

        RegionRule(
            name="x",
            status=RegionRule.Status.LIMITED,
            max_discount_percent=Decimal("10"),
            boundary=square(0, 0, 1, 1),
        ).full_clean()


class SeedPolicyCommandTests(TestCase):

    def test_seed_is_idempotent_and_keeps_existing_values(self):
        PolicySetting.objects.create(key=defaults.DAILY_AUCTION_QUOTA, value=7)

        call_command("seed_policy")
        call_command("seed_policy")

        self.assertEqual(
            PolicySetting.objects.count(), len(defaults.SETTING_SPECS)
        )
        self.assertEqual(services.get_daily_auction_quota(), 7)
        self.assertEqual(DiscountCap.objects.count(), 1)
        self.assertEqual(services.get_global_discount_cap(), Decimal("30.00"))
