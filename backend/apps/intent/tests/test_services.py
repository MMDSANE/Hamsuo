"""
تست‌های واحد برای intent/services.py
پوشش کامل مسیر موفق و مسیرهای خطا برای هر تابع.
"""

from django.contrib.gis.geos import Point
from django.test import TestCase

from apps.accounts.models import DriverProfile, User
from core.exceptions import EligibilityError, InvalidStateTransitionError
from apps.intent import services
from apps.intent.models import DriverIntent


class DriverIntentServiceTests(TestCase):
    def setUp(self):
        # ساخت یک راننده تاییدشده برای استفاده در تمام تست‌ها
        self.driver = User.objects.create(
            phone_number="09120000000",
            role=User.Role.DRIVER,
            is_phone_verified=True,
        )

        # ساخت پروفایل راننده
        DriverProfile.objects.create(
            user=self.driver,
            rating=5.00,
            is_verified=True,
            is_active_driver=True,
        )

        # دو نقطه با فاصله واقعی
        # (میدان آزادی تا فرودگاه امام، تقریبی)
        self.origin = Point(
            51.3347,
            35.6997,
            srid=4326,
        )

        self.destination = Point(
            51.1526,
            35.4106,
            srid=4326,
        )

    def test_create_driver_intent_success(self):
        intent = services.create_driver_intent(
            self.driver,
            self.origin,
            self.destination,
        )

        self.assertEqual(
            intent.status,
            DriverIntent.Status.PENDING,
        )
        self.assertEqual(
            intent.driver,
            self.driver,
        )

    def test_create_driver_intent_rejects_non_driver(self):
        passenger = User.objects.create(
            phone_number="09120000001",
            role=User.Role.PASSENGER,
        )

        with self.assertRaises(EligibilityError):
            services.create_driver_intent(
                passenger,
                self.origin,
                self.destination,
            )

    def test_create_driver_intent_rejects_short_distance(self):
        near_point = Point(
            51.3348,
            35.6998,
            srid=4326,
        )

        with self.assertRaises(EligibilityError):
            services.create_driver_intent(
                self.driver,
                self.origin,
                near_point,
            )

    def test_create_driver_intent_rejects_duplicate_active(self):
        services.create_driver_intent(
            self.driver,
            self.origin,
            self.destination,
        )

        with self.assertRaises(EligibilityError):
            services.create_driver_intent(
                self.driver,
                self.origin,
                self.destination,
            )

    def test_lock_destination_success(self):
        intent = services.create_driver_intent(
            self.driver,
            self.origin,
            self.destination,
        )

        locked = services.lock_destination(intent)

        self.assertEqual(
            locked.status,
            DriverIntent.Status.LOCKED,
        )
        self.assertIsNotNone(locked.locked_at)
        self.assertTrue(
            hasattr(locked, "locked_destination")
        )

    def test_lock_destination_rejects_wrong_status(self):
        intent = services.create_driver_intent(
            self.driver,
            self.origin,
            self.destination,
        )

        services.lock_destination(intent)

        with self.assertRaises(InvalidStateTransitionError):
            services.lock_destination(intent)

    def test_activate_intent_success(self):
        intent = services.create_driver_intent(
            self.driver,
            self.origin,
            self.destination,
        )

        intent = services.lock_destination(intent)

        activated = services.activate_intent(
            intent,
            discount_percent=10,
        )

        self.assertEqual(
            activated.status,
            DriverIntent.Status.ACTIVE,
        )

    def test_activate_intent_rejects_unverified_phone(self):
        # ابتدا Intent را با شماره تاییدشده ایجاد می‌کنیم.
        intent = services.create_driver_intent(
            self.driver,
            self.origin,
            self.destination,
        )

        intent = services.lock_destination(intent)

        # بعد از Lock شدن، شماره تلفن را تاییدنشده می‌کنیم
        # تا check_eligibility در مرحله activate آن را رد کند.
        self.driver.is_phone_verified = False
        self.driver.save(update_fields=["is_phone_verified"])

        with self.assertRaises(EligibilityError):
            services.activate_intent(
                intent,
                discount_percent=10,
            )

    def test_complete_intent_success(self):
        intent = services.create_driver_intent(
            self.driver,
            self.origin,
            self.destination,
        )

        intent = services.lock_destination(intent)

        intent = services.activate_intent(
            intent,
            discount_percent=10,
        )

        completed = services.complete_intent(intent)

        self.assertEqual(
            completed.status,
            DriverIntent.Status.COMPLETED,
        )

    def test_complete_intent_rejects_wrong_status(self):
        intent = services.create_driver_intent(
            self.driver,
            self.origin,
            self.destination,
        )

        with self.assertRaises(InvalidStateTransitionError):
            services.complete_intent(intent)
