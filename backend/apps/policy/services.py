"""
Policy Services
===============

تنها منبع تعریف قوانین Business در Hamsuo.

اپ‌های intent / auction / matching مقدارها و تصمیم‌ها را
از همین فایل می‌گیرند و ثابت Hardcode ندارند.

مسئولیت‌ها:

    1. مقدارهای قابل تنظیم (PolicySetting) با fallback به defaults.py
    2. سقف تخفیف: سراسری (DiscountCap) + منطقه‌ای (RegionRule)
    3. ساعت‌های ممنوع/مجاز: سراسری و به‌ازای هر منطقه (TimeWindow)
    4. منطقه‌های آزاد / محدود / ممنوع (RegionRule)

فعلاً مدیر سیستم ساعت‌ها و منطقه‌ها را دستی تنظیم می‌کند؛
تشخیص خودکار شلوغی در فازهای بعد اضافه می‌شود.
"""

from dataclasses import dataclass
from decimal import Decimal

from django.db.models import Min, Prefetch
from django.utils import timezone

from core.exceptions import EligibilityError

from . import defaults
from .geo import point_in_boundary
from .models import DiscountCap, PolicySetting, RegionRule, TimeWindow


# ---------------------------------------------------------------------------
# PolicySetting
# ---------------------------------------------------------------------------

def get_setting(key: str) -> Decimal:
    """
    مقدار فعال یک PolicySetting؛ اگر نبود مقدار پیش‌فرض.

    کلید نامعتبر KeyError می‌دهد (خطای برنامه‌نویسی است، نه خطای کاربر).
    """

    spec = defaults.SETTING_SPECS[key]

    value = (
        PolicySetting.objects
        .filter(key=key, is_active=True)
        .values_list("value", flat=True)
        .first()
    )

    if value is None:
        return spec.default

    return Decimal(value)


def get_min_driver_rating() -> Decimal:
    return get_setting(defaults.MIN_DRIVER_RATING)


def get_daily_auction_quota() -> int:
    return int(get_setting(defaults.DAILY_AUCTION_QUOTA))


def get_default_auction_duration_minutes() -> int:
    return int(get_setting(defaults.DEFAULT_AUCTION_DURATION_MINUTES))


def get_min_trip_distance_meters() -> int:
    return int(get_setting(defaults.MIN_TRIP_DISTANCE_METERS))


def get_max_origin_distance_meters() -> float:
    return float(get_setting(defaults.MAX_ORIGIN_DISTANCE_METERS))


def get_max_destination_distance_meters() -> float:
    return float(get_setting(defaults.MAX_DESTINATION_DISTANCE_METERS))


def get_min_acceptable_score() -> float:
    return float(get_setting(defaults.MIN_ACCEPTABLE_SCORE))


def get_score_weights() -> tuple[float, float]:
    """
    وزن (Origin, Destination) برای Compatibility Score.

    وزن‌ها نرمال می‌شوند تا مجموعشان همیشه ۱ باشد
    و امتیاز نهایی در بازه 0 تا 1 بماند.
    """

    origin = float(get_setting(defaults.ORIGIN_SCORE_WEIGHT))
    destination = float(get_setting(defaults.DESTINATION_SCORE_WEIGHT))
    total = origin + destination

    if total <= 0:
        origin = float(defaults.SETTING_SPECS[defaults.ORIGIN_SCORE_WEIGHT].default)
        destination = float(
            defaults.SETTING_SPECS[defaults.DESTINATION_SCORE_WEIGHT].default
        )
        total = origin + destination

    return origin / total, destination / total


def get_fare_per_km() -> Decimal:
    return get_setting(defaults.FARE_PER_KM)


@dataclass(frozen=True)
class MatchingParams:
    """
    پارامترهای Matching که یک‌بار برای هر درخواست خوانده می‌شوند
    (به‌جای یک Query جدا برای هر Auction).
    """

    max_origin_distance_meters: float
    max_destination_distance_meters: float
    min_acceptable_score: float
    origin_weight: float
    destination_weight: float


def get_matching_params() -> MatchingParams:
    origin_weight, destination_weight = get_score_weights()

    return MatchingParams(
        max_origin_distance_meters=get_max_origin_distance_meters(),
        max_destination_distance_meters=get_max_destination_distance_meters(),
        min_acceptable_score=get_min_acceptable_score(),
        origin_weight=origin_weight,
        destination_weight=destination_weight,
    )


# ---------------------------------------------------------------------------
# سقف تخفیف
# ---------------------------------------------------------------------------

def get_global_discount_cap() -> Decimal:
    """
    سقف تخفیف سراسری: کمترین DiscountCap فعال،
    یا مقدار پیش‌فرض اگر هیچ‌کدام ثبت نشده باشد.
    """

    lowest = (
        DiscountCap.objects
        .filter(is_active=True)
        .aggregate(lowest=Min("max_percent"))["lowest"]
    )

    if lowest is None:
        return defaults.DEFAULT_MAX_DISCOUNT_PERCENT

    return Decimal(lowest)


# ---------------------------------------------------------------------------
# بازه‌های زمانی
# ---------------------------------------------------------------------------

def _window_contains(window: TimeWindow, local_dt) -> bool:
    """
    آیا زمان محلی داخل بازه است؟ (شروع شامل، پایان غیرشامل)

    برای بازه‌ای که از نیمه‌شب رد می‌شود، بخش بعد از نیمه‌شب
    به «روز شروع» بازه نسبت داده می‌شود.
    """

    days = window.days_of_week or []
    current = local_dt.time()
    start, end = window.start_time, window.end_time

    if start < end:
        return start <= current < end and (
            not days or local_dt.weekday() in days
        )

    # بازه از نیمه‌شب رد می‌شود.
    if current >= start:
        return not days or local_dt.weekday() in days

    if current < end:
        previous_day = (local_dt.weekday() - 1) % 7
        return not days or previous_day in days

    return False


def _evaluate_time_rules(windows, local_dt):
    """
    ارزیابی مجموعه‌ای از TimeWindowها.

    خروجی: (allowed, matched_allowed_window, blocking_window)
    """

    windows = list(windows)

    for window in windows:
        if (
            window.rule_type == TimeWindow.RuleType.BLOCKED
            and _window_contains(window, local_dt)
        ):
            return False, None, window

    allowed_windows = [
        window for window in windows
        if window.rule_type == TimeWindow.RuleType.ALLOWED
    ]

    if not allowed_windows:
        return True, None, None

    for window in allowed_windows:
        if _window_contains(window, local_dt):
            return True, window, None

    return False, None, None


# ---------------------------------------------------------------------------
# ارزیابی کامل Policy برای یک Intent
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class AuctionPolicyDecision:
    """
    نتیجه ارزیابی Policy برای ساخت Auction.

    max_discount_percent: سقف نهایی تخفیف (کمینه سراسری و منطقه‌ای)
    time_window:          بازه ALLOWED که حراج داخل آن ساخته می‌شود (اگر وجود داشته باشد)
    region_rule:          محدودکننده‌ترین منطقه‌ای که مسیر راننده با آن برخورد دارد
    """

    max_discount_percent: Decimal
    time_window: TimeWindow | None = None
    region_rule: RegionRule | None = None


def _active_regions():
    return (
        RegionRule.objects
        .filter(is_active=True, boundary__isnull=False)
        .prefetch_related(
            Prefetch(
                "time_windows",
                queryset=TimeWindow.objects.filter(is_active=True),
            )
        )
        .order_by("id")
    )


def check_auction_allowed(driver_intent, at=None) -> AuctionPolicyDecision:
    """
    بررسی اینکه آیا الان اجازه ساخت Auction برای این Intent وجود دارد.

    قوانین:
        1. بازه‌های زمانی سراسری (ممنوع / مجاز)
        2. منطقه‌هایی که مبدأ یا مقصد راننده داخل آن‌ها است:
            - BLOCKED           → ممنوع
            - بازه‌های همان منطقه → مثل قانون سراسری
            - LIMITED           → سقف تخفیف منطقه اعمال می‌شود

    در صورت نقض قوانین EligibilityError پرتاب می‌شود.
    در غیر این صورت AuctionPolicyDecision برمی‌گردد.
    """

    local_now = timezone.localtime(at or timezone.now())

    # ۱) قوانین زمانی سراسری
    global_windows = TimeWindow.objects.filter(
        is_active=True,
        region_rule__isnull=True,
    )

    allowed, matched_window, blocking_window = _evaluate_time_rules(
        global_windows,
        local_now,
    )

    if not allowed:
        if blocking_window is not None:
            raise EligibilityError(
                f"در این ساعت ثبت حراج مجاز نیست ({blocking_window.name})."
            )

        raise EligibilityError(
            "ثبت حراج فقط در بازه‌های زمانی مجاز امکان‌پذیر است."
        )

    # ۲) قوانین منطقه‌ای
    origin = driver_intent.origin_point
    destination = driver_intent.destination_point

    strictest_region = None
    strictest_cap = None
    first_region = None

    for region in _active_regions():
        if not (
            point_in_boundary(origin, region.boundary)
            or point_in_boundary(destination, region.boundary)
        ):
            continue

        if region.status == RegionRule.Status.BLOCKED:
            raise EligibilityError(
                f"ثبت حراج در منطقه «{region.name}» مجاز نیست."
            )

        region_allowed, region_window, _blocking = _evaluate_time_rules(
            region.time_windows.all(),
            local_now,
        )

        if not region_allowed:
            raise EligibilityError(
                f"در منطقه «{region.name}» در این ساعت ثبت حراج مجاز نیست."
            )

        if matched_window is None:
            matched_window = region_window

        if first_region is None:
            first_region = region

        if (
            region.status == RegionRule.Status.LIMITED
            and region.max_discount_percent is not None
            and (strictest_cap is None or region.max_discount_percent < strictest_cap)
        ):
            strictest_cap = Decimal(region.max_discount_percent)
            strictest_region = region

    # ۳) سقف نهایی تخفیف
    cap = get_global_discount_cap()

    if strictest_cap is not None:
        cap = min(cap, strictest_cap)

    return AuctionPolicyDecision(
        max_discount_percent=cap,
        time_window=matched_window,
        region_rule=strictest_region or first_region,
    )
