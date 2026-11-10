"""
Policy Setting Definitions
==========================

این فایل فقط کلیدها و مشخصات PolicySettingها را تعریف می‌کند.

مقدار واقعی تمام Policyها از دیتابیس خوانده می‌شود
و توسط Admin قابل مدیریت است.

هیچ مقدار Business Policy در این فایل hardcode نمی‌شود.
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

MAX_PASSENGERS_PER_TRIP = "max_passengers_per_trip"

ADDITIONAL_PASSENGER_WINDOW_SECONDS = "additional_passenger_window_seconds"

MULTI_PASSENGER_ENABLED = "multi_passenger_enabled"

DROPOFF_ZONE_RADIUS_METERS = "dropoff_zone_radius_meters"


# ---------------------------------------------------------------------------
# Setting specification
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class SettingSpec:
    """
    مشخصات یک PolicySetting.

    default عمداً وجود ندارد؛
    مقدار Policy باید از دیتابیس خوانده شود.
    """

    label: str
    integer: bool = False
    min_value: Decimal | None = None
    max_value: Decimal | None = None


SETTING_SPECS = {
    MIN_DRIVER_RATING: SettingSpec(
        label="Minimum driver rating",
        min_value=Decimal("0"),
        max_value=Decimal("5"),
    ),

    DAILY_AUCTION_QUOTA: SettingSpec(
        label="Daily auction quota per driver",
        integer=True,
        min_value=Decimal("0"),
    ),

    DEFAULT_AUCTION_DURATION_MINUTES: SettingSpec(
        label="Default auction duration (minutes)",
        integer=True,
        min_value=Decimal("1"),
    ),

    MIN_TRIP_DISTANCE_METERS: SettingSpec(
        label="Minimum trip distance (meters)",
        integer=True,
        min_value=Decimal("0"),
    ),

    MAX_ORIGIN_DISTANCE_METERS: SettingSpec(
        label=(
            "Matching: max passenger origin distance "
            "from driver route (meters)"
        ),
        integer=True,
        min_value=Decimal("1"),
    ),

    MAX_DESTINATION_DISTANCE_METERS: SettingSpec(
        label=(
            "Matching: max passenger destination distance "
            "from driver destination (meters)"
        ),
        integer=True,
        min_value=Decimal("1"),
    ),

    MIN_ACCEPTABLE_SCORE: SettingSpec(
        label="Matching: minimum acceptable compatibility score",
        min_value=Decimal("0"),
        max_value=Decimal("1"),
    ),

    ORIGIN_SCORE_WEIGHT: SettingSpec(
        label="Matching: origin weight in compatibility score",
        min_value=Decimal("0"),
        max_value=Decimal("1"),
    ),

    DESTINATION_SCORE_WEIGHT: SettingSpec(
        label="Matching: destination weight in compatibility score",
        min_value=Decimal("0"),
        max_value=Decimal("1"),
    ),

    FARE_PER_KM: SettingSpec(
        label="Settlement: base fare per kilometer (تومان)",
        min_value=Decimal("0.01"),
    ),

    MAX_PASSENGERS_PER_TRIP: SettingSpec(
        label="Multi-passenger: max passengers per trip (1 = disabled)",
        integer=True,
        min_value=Decimal("1"),
        max_value=Decimal("8"),
    ),

    ADDITIONAL_PASSENGER_WINDOW_SECONDS: SettingSpec(
        label=(
            "Multi-passenger: seconds to accept additional passengers "
            "after the first one"
        ),
        integer=True,
        min_value=Decimal("1"),
        max_value=Decimal("3600"),
    ),

    DROPOFF_ZONE_RADIUS_METERS: SettingSpec(
        label="Passenger map: drop-off zone circle radius (meters)",
        integer=True,
        min_value=Decimal("50"),
        max_value=Decimal("5000"),
    ),

    MULTI_PASSENGER_ENABLED: SettingSpec(
        label="Multi-passenger: feature switch (1 = enabled, 0 = disabled)",
        integer=True,
        min_value=Decimal("0"),
        max_value=Decimal("1"),
    ),
}
