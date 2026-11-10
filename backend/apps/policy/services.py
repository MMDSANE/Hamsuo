"""
Policy Services
===============

تنها منبع اجرای Business Policy در Hamsuo.

مقدار تمام Policyهای قابل تنظیم از دیتابیس خوانده می‌شود
و توسط Admin قابل مدیریت است.

defaults.py فقط شامل کلیدها و مشخصات Validation است
و هیچ مقدار Business Policy در آن نگهداری نمی‌شود.

مسئولیت‌ها:

    1. خواندن PolicySetting از دیتابیس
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
from .models import (
    DiscountCap,
    PolicySetting,
    RegionRule,
    TimeWindow,
)


# ---------------------------------------------------------------------------
# PolicySetting
# ---------------------------------------------------------------------------

def get_setting(key: str) -> Decimal:
    """
    مقدار فعال یک PolicySetting را مستقیماً از دیتابیس می‌خواند.

    اگر کلید نامعتبر باشد KeyError می‌دهد.
    اگر Policy در دیتابیس وجود نداشته باشد، خطای EligibilityError
    ایجاد می‌شود؛ چون Policyها باید توسط Admin تنظیم شده باشند.
    """

    if key not in defaults.SETTING_SPECS:
        raise KeyError(f"Unknown policy setting: {key}")

    value = (
        PolicySetting.objects
        .filter(
            key=key,
            is_active=True,
        )
        .values_list("value", flat=True)
        .first()
    )

    if value is None:
        raise EligibilityError(
            f"Policy «{key}» تنظیم نشده است."
        )

    return Decimal(str(value))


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
    وزن‌های Origin و Destination را از دیتابیس می‌خواند.

    وزن‌ها برای استفاده در Compatibility Score نرمال می‌شوند
    تا مجموع آن‌ها همیشه ۱ باشد.

    اگر مجموع وزن‌ها صفر باشد، Policy نامعتبر است و
    EligibilityError ایجاد می‌شود.
    """

    origin = float(
        get_setting(defaults.ORIGIN_SCORE_WEIGHT)
    )

    destination = float(
        get_setting(defaults.DESTINATION_SCORE_WEIGHT)
    )

    total = origin + destination

    if total <= 0:
        raise EligibilityError(
            "مجموع وزن‌های Origin و Destination باید بیشتر از صفر باشد."
        )

    return (
        origin / total,
        destination / total,
    )


def get_fare_per_km() -> Decimal:
    return get_setting(defaults.FARE_PER_KM)


def is_multi_passenger_feature_enabled() -> bool:
    """
    کلید روشن/خاموش سراسری قابلیت چندمسافره (تنظیم مدیریتی).

    نبود رکورد → روشن (فقط ظرفیت و پنجره تعیین‌کننده‌اند)؛
    مقدار ۰ یا رکورد غیرفعال‌شده → خاموش.
    """

    record = (
        PolicySetting.objects
        .filter(key=defaults.MULTI_PASSENGER_ENABLED)
        .values_list("value", "is_active")
        .first()
    )

    if record is None:
        return True

    value, is_active = record

    # رکورد غیرفعال یعنی «تنظیم نشده»؛ مثل بقیه‌ی Policyها نادیده گرفته می‌شود.
    if not is_active:
        return True

    return Decimal(str(value)) >= 1


def get_max_passengers_per_trip() -> int:
    """
    حداکثر ظرفیت مسافران هر سفر.

    برخلاف بقیه Policyها، نبود رکورد باعث خطا نمی‌شود:
    مقدار ۱ برمی‌گردد، یعنی قابلیت چندمسافره غیرفعال است.
    اگر کلید سراسری چندمسافره خاموش باشد هم همیشه ۱ برمی‌گردد.
    """

    if not is_multi_passenger_feature_enabled():
        return 1

    try:
        return max(1, int(get_setting(defaults.MAX_PASSENGERS_PER_TRIP)))
    except EligibilityError:
        return 1


def get_dropoff_radius_meters() -> int:
    """
    شعاع «محدوده پیاده شدن» مسافر روی نقشه (متر).

    مقدار از تنظیم مدیریتی dropoff_zone_radius_meters می‌آید. اگر ادمین
    مقداری تنظیم نکرده باشد، حداکثر ۳۰۰ متر و هرگز بیش از تلورانس Matching
    مقصد (max_destination_distance_meters).
    """

    try:
        return int(get_setting(defaults.DROPOFF_ZONE_RADIUS_METERS))
    except EligibilityError:
        # تنظیم نشده: دایره‌ی کوچک و قابل‌فهم، نه کل تلورانس Matching
        # (که می‌تواند چند کیلومتر باشد).
        return int(min(get_max_destination_distance_meters(), 300))


def get_additional_passenger_window_seconds() -> int:
    """
    مدت پذیرش مسافران اضافی بعد از پذیرش اولین مسافر (ثانیه).

    نبود رکورد → ۰ (یعنی پنجره‌ای وجود ندارد)، بدون خطا.
    """

    try:
        return max(
            0,
            int(get_setting(defaults.ADDITIONAL_PASSENGER_WINDOW_SECONDS)),
        )
    except EligibilityError:
        return 0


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
    """
    تمام Policyهای موردنیاز Matching را از دیتابیس می‌خواند.
    """

    origin_weight, destination_weight = get_score_weights()

    return MatchingParams(
        max_origin_distance_meters=get_max_origin_distance_meters(),
        max_destination_distance_meters=(
            get_max_destination_distance_meters()
        ),
        min_acceptable_score=get_min_acceptable_score(),
        origin_weight=origin_weight,
        destination_weight=destination_weight,
    )


# ---------------------------------------------------------------------------
# سقف تخفیف
# ---------------------------------------------------------------------------

def get_global_discount_cap() -> Decimal:
    """
    سقف تخفیف سراسری را از DiscountCapهای فعال می‌خواند.

    اگر چند سقف فعال وجود داشته باشد،
    کمترین مقدار اعمال می‌شود.

    اگر هیچ DiscountCap فعالی وجود نداشته باشد،
    Policy ناقص است و EligibilityError ایجاد می‌شود.
    """

    lowest = (
        DiscountCap.objects
        .filter(is_active=True)
        .aggregate(
            lowest=Min("max_percent")
        )["lowest"]
    )

    if lowest is None:
        raise EligibilityError(
            "هیچ سقف تخفیف سراسری فعالی تنظیم نشده است."
        )

    return Decimal(str(lowest))


def get_discount_cap_for_intent(driver_intent) -> Decimal:
    """
    سقف نهایی تخفیف برای یک Intent = کمترین مقدار بین سقف سراسری
    و سقف مناطق LIMITED که مبدأ یا مقصد در آن‌ها می‌افتد
    (همان منطق check_auction_allowed، بدون ارزیابی بازه‌های زمانی).

    بازه‌های زمانی عمداً ارزیابی نمی‌شوند: این تابع در زمان پذیرش مسافر
    استفاده می‌شود و ممنوع‌شدن ساعت پس از ساخت Auction نباید پذیرش را
    خراب کند.
    """

    caps = [get_global_discount_cap()]

    origin = driver_intent.origin_point
    destination = driver_intent.destination_point

    regions = RegionRule.objects.filter(
        is_active=True,
        boundary__isnull=False,
        status=RegionRule.Status.LIMITED,
        max_discount_percent__isnull=False,
    )

    for region in regions:
        if (
            point_in_boundary(origin, region.boundary)
            or point_in_boundary(destination, region.boundary)
        ):
            caps.append(Decimal(str(region.max_discount_percent)))

    return min(caps)


def is_multi_passenger_enabled(driver_intent, discount_percent) -> bool:
    """
    قابلیت چندمسافره فقط وقتی فعال است که:

        1. ظرفیت سفر (از تنظیمات مدیریتی) حداقل ۲ باشد.
        2. تخفیف راننده دقیقاً برابر سقف نهایی مجاز باشد
           (۴۰٪ با سقف ۴۰٪ فعال؛ ۳۹٪ غیرفعال).

    اگر Policy ناقص باشد (مثلاً سقف سراسری تنظیم نشده)، False برمی‌گردد.
    """

    if get_max_passengers_per_trip() < 2:
        return False

    try:
        cap = get_discount_cap_for_intent(driver_intent)
    except EligibilityError:
        return False

    cent = Decimal("0.01")

    return (
        Decimal(str(discount_percent)).quantize(cent)
        == cap.quantize(cent)
    )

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
    start = window.start_time
    end = window.end_time

    if start < end:
        return (
            start <= current < end
            and (
                not days
                or local_dt.weekday() in days
            )
        )

    # بازه از نیمه‌شب رد می‌شود.
    if current >= start:
        return (
            not days
            or local_dt.weekday() in days
        )

    if current < end:
        previous_day = (local_dt.weekday() - 1) % 7

        return (
            not days
            or previous_day in days
        )

    return False


def _evaluate_time_rules(windows, local_dt):
    """
    ارزیابی مجموعه‌ای از TimeWindowها.

    خروجی:

        (
            allowed,
            matched_allowed_window,
            blocking_window,
        )

    قوانین:

        BLOCKED همیشه بر ALLOWED غلبه دارد.

        اگر هیچ ALLOWEDای وجود نداشته باشد،
        محدودیت ALLOWED وجود ندارد.

        اگر ALLOWED وجود داشته باشد،
        زمان فعلی باید داخل یکی از آن‌ها باشد.
    """

    windows = list(windows)

    # BLOCKED همیشه اولویت دارد.
    for window in windows:
        if (
            window.rule_type == TimeWindow.RuleType.BLOCKED
            and _window_contains(window, local_dt)
        ):
            return False, None, window

    allowed_windows = [
        window
        for window in windows
        if window.rule_type == TimeWindow.RuleType.ALLOWED
    ]

    # اگر ALLOWED تعریف نشده باشد،
    # محدودیت زمانی از این مجموعه وجود ندارد.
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

    max_discount_percent:
        سقف نهایی تخفیف؛ کمینه سقف سراسری و منطقه‌ای.

    time_window:
        بازه ALLOWED که حراج داخل آن ساخته می‌شود.

    region_rule:
        محدودکننده‌ترین منطقه‌ای که مسیر راننده با آن برخورد دارد.
    """

    max_discount_percent: Decimal
    time_window: TimeWindow | None = None
    region_rule: RegionRule | None = None


def _active_regions():
    """
    تمام RegionRuleهای فعال دارای boundary را همراه با
    TimeWindowهای فعال آن‌ها می‌خواند.
    """

    return (
        RegionRule.objects
        .filter(
            is_active=True,
            boundary__isnull=False,
        )
        .prefetch_related(
            Prefetch(
                "time_windows",
                queryset=TimeWindow.objects.filter(
                    is_active=True,
                ),
            )
        )
        .order_by("id")
    )


def check_auction_allowed(
    driver_intent,
    at=None,
) -> AuctionPolicyDecision:
    """
    بررسی می‌کند که آیا در زمان فعلی اجازه ساخت Auction
    برای DriverIntent وجود دارد یا خیر.

    قوانین:

        1. بازه‌های زمانی سراسری:
            - BLOCKED → ممنوع
            - ALLOWED → در صورت وجود، فقط داخل آن مجاز

        2. RegionRule:
            - BLOCKED → ممنوع
            - TimeWindow منطقه → اعمال می‌شود
            - LIMITED → سقف تخفیف منطقه‌ای اعمال می‌شود
            - FREE → بدون محدودیت تخفیف منطقه‌ای

        3. سقف نهایی تخفیف:
            کمترین مقدار بین سقف سراسری و سقف منطقه‌ای.

    در صورت نقض Policy، EligibilityError پرتاب می‌شود.
    در غیر این صورت AuctionPolicyDecision برمی‌گردد.
    """

    local_now = timezone.localtime(
        at or timezone.now()
    )

    # -----------------------------------------------------------------------
    # 1) قوانین زمانی سراسری
    # -----------------------------------------------------------------------

    global_windows = (
        TimeWindow.objects
        .filter(
            is_active=True,
            region_rule__isnull=True,
        )
    )

    (
        allowed,
        matched_window,
        blocking_window,
    ) = _evaluate_time_rules(
        global_windows,
        local_now,
    )

    if not allowed:

        if blocking_window is not None:
            raise EligibilityError(
                f"در این ساعت ثبت حراج مجاز نیست "
                f"({blocking_window.name})."
            )

        raise EligibilityError(
            "ثبت حراج فقط در بازه‌های زمانی مجاز "
            "امکان‌پذیر است."
        )

    # -----------------------------------------------------------------------
    # 2) قوانین منطقه‌ای
    # -----------------------------------------------------------------------

    origin = driver_intent.origin_point
    destination = driver_intent.destination_point

    strictest_region = None
    strictest_cap = None
    first_region = None

    for region in _active_regions():

        # بررسی برخورد مبدأ یا مقصد با منطقه
        if not (
            point_in_boundary(
                origin,
                region.boundary,
            )
            or point_in_boundary(
                destination,
                region.boundary,
            )
        ):
            continue

        # ---------------------------------------------------------------
        # BLOCKED
        # ---------------------------------------------------------------

        if region.status == RegionRule.Status.BLOCKED:
            raise EligibilityError(
                f"ثبت حراج در منطقه "
                f"«{region.name}» مجاز نیست."
            )

        # ---------------------------------------------------------------
        # TimeWindow منطقه
        # ---------------------------------------------------------------

        (
            region_allowed,
            region_window,
            blocking_window,
        ) = _evaluate_time_rules(
            region.time_windows.all(),
            local_now,
        )

        if not region_allowed:

            if blocking_window is not None:
                raise EligibilityError(
                    f"در منطقه «{region.name}» "
                    f"در این ساعت ثبت حراج مجاز نیست "
                    f"({blocking_window.name})."
                )

            raise EligibilityError(
                f"در منطقه «{region.name}» "
                "در این ساعت ثبت حراج مجاز نیست."
            )

        # اگر هنوز Window سراسری match نشده،
        # Window منطقه‌ای را نگه می‌داریم.
        if matched_window is None and region_window is not None:
            matched_window = region_window

        if first_region is None:
            first_region = region

        # ---------------------------------------------------------------
        # LIMITED
        # ---------------------------------------------------------------

        if (
            region.status == RegionRule.Status.LIMITED
            and region.max_discount_percent is not None
        ):
            region_cap = Decimal(
                str(region.max_discount_percent)
            )

            if (
                strictest_cap is None
                or region_cap < strictest_cap
            ):
                strictest_cap = region_cap
                strictest_region = region

    # -----------------------------------------------------------------------
    # 3) سقف نهایی تخفیف
    # -----------------------------------------------------------------------

    global_cap = get_global_discount_cap()

    if strictest_cap is not None:
        final_cap = min(
            global_cap,
            strictest_cap,
        )
    else:
        final_cap = global_cap

    return AuctionPolicyDecision(
        max_discount_percent=final_cap,
        time_window=matched_window,
        region_rule=(
            strictest_region
            or first_region
        ),
    )
