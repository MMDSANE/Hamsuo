"""
Policy Defaults
===============

مقدارهای پیش‌فرض و مشخصات هر PolicySetting.

اگر برای یک کلید در دیتابیس رکورد فعالی وجود نداشته باشد،
services.py از مقدار پیش‌فرض همین فایل استفاده می‌کند؛
بنابراین سیستم حتی با دیتابیس خالیِ Policy هم مثل قبل کار می‌کند.

این مقدارها همان ثابت‌های Hardcode قبلی اپ‌های
intent / auction / matching هستند.
"""

from dataclasses import dataclass
from decimal import Decimal

# ---------------------------------------------------------------------------
# کلیدهای PolicySetting
# ---------------------------------------------------------------------------

MIN_DRIVER_RATING = "min_driver_rating"
DAILY_AUCTION_QUOTA = "daily_auction_quota"
DEFAULT_AUCTION_DURATION_MINUTES = "default_auction_duration_minutes"
MIN_TRIP_DISTANCE_METERS = "min_trip_distance_meters"
MAX_ORIGIN_DISTANCE_METERS = "max_origin_distance_meters"
MAX_DESTINATION_DISTANCE_METERS = "max_destination_distance_meters"
MIN_ACCEPTABLE_SCORE = "min_acceptable_score"
ORIGIN_SCORE_WEIGHT = "origin_score_weight"
DESTINATION_SCORE_WEIGHT = "destination_score_weight"
FARE_PER_KM = "fare_per_km"

# سقف تخفیف سراسری وقتی هیچ DiscountCap فعالی ثبت نشده باشد.
DEFAULT_MAX_DISCOUNT_PERCENT = Decimal("30.00")


@dataclass(frozen=True)
class SettingSpec:
    default: Decimal
    label: str
    integer: bool = False
    min_value: Decimal | None = None
    max_value: Decimal | None = None


SETTING_SPECS = {
    MIN_DRIVER_RATING: SettingSpec(
        default=Decimal("4.00"),
        label="Minimum driver rating",
        min_value=Decimal("0"),
        max_value=Decimal("5"),
    ),
    DAILY_AUCTION_QUOTA: SettingSpec(
        default=Decimal("3"),
        label="Daily auction quota per driver",
        integer=True,
        min_value=Decimal("0"),
    ),
    DEFAULT_AUCTION_DURATION_MINUTES: SettingSpec(
        default=Decimal("10"),
        label="Default auction duration (minutes)",
        integer=True,
        min_value=Decimal("1"),
    ),
    MIN_TRIP_DISTANCE_METERS: SettingSpec(
        default=Decimal("500"),
        label="Minimum trip distance (meters)",
        integer=True,
        min_value=Decimal("0"),
    ),
    MAX_ORIGIN_DISTANCE_METERS: SettingSpec(
        default=Decimal("5000"),
        label="Matching: max passenger origin distance from driver route (meters)",
        integer=True,
        min_value=Decimal("1"),
    ),
    MAX_DESTINATION_DISTANCE_METERS: SettingSpec(
        default=Decimal("5000"),
        label="Matching: max passenger destination distance from driver destination (meters)",
        integer=True,
        min_value=Decimal("1"),
    ),
    MIN_ACCEPTABLE_SCORE: SettingSpec(
        default=Decimal("0.5"),
        label="Matching: minimum acceptable compatibility score",
        min_value=Decimal("0"),
        max_value=Decimal("1"),
    ),
    ORIGIN_SCORE_WEIGHT: SettingSpec(
        default=Decimal("0.4"),
        label="Matching: origin weight in compatibility score",
        min_value=Decimal("0"),
        max_value=Decimal("1"),
    ),
    DESTINATION_SCORE_WEIGHT: SettingSpec(
        default=Decimal("0.6"),
        label="Matching: destination weight in compatibility score",
        min_value=Decimal("0"),
        max_value=Decimal("1"),
    ),
    FARE_PER_KM: SettingSpec(
        default=Decimal("50000"),
        label="Settlement: base fare per kilometer (تومان)",
        min_value=Decimal("0.01"),
    ),
}
