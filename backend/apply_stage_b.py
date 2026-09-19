#!/usr/bin/env python3
"""
Stage B — اتصال intent / auction / matching به policy

اجرا از ریشه پروژه:

    python apply_stage_b.py --dry-run     # فقط بررسی، بدون نوشتن
    python apply_stage_b.py               # اعمال تغییرات

ویژگی‌ها:
- All-or-nothing: اگر هر ویرایش ضروری پیدا نشود، هیچ فایلی تغییر نمی‌کند.
- Idempotent: اگر فایلی قبلاً patch شده باشد، رد می‌شود.
- قبل از نوشتن، سینتکس فایل نهایی با compile() بررسی می‌شود.
- تغییرات را با `git diff` مرور کن.
"""

import re
import sys
from pathlib import Path

DRY_RUN = "--dry-run" in sys.argv
MARKER = "from apps.policy.services import"

# هر ویرایش: (نام، pattern، replacement، تعداد انتظار، اختیاری؟)
EDITS = {
    # ------------------------------------------------------------------
    "apps/intent/services.py": [
        (
            "import policy getters",
            r"from apps\.auction\.services import create_auction\n",
            "from apps.auction.services import create_auction\n"
            "from apps.policy.services import (\n"
            "    get_min_driver_rating,\n"
            "    get_min_trip_distance_meters,\n"
            ")\n",
            1,
            False,
        ),
        (
            "remove hardcoded eligibility constants",
            r"(?s)# -{20,}\n# [^\n]*Eligibility\n# -{20,}\n.*?MIN_DRIVER_RATING = 4\.00\n",
            "# ---------------------------------------------------------------------------\n"
            "# قوانین Eligibility\n"
            "# ---------------------------------------------------------------------------\n"
            "# حداقل امتیاز راننده و حداقل فاصله مسیر از اپ policy خوانده می‌شوند:\n"
            "#   get_min_driver_rating()\n"
            "#   get_min_trip_distance_meters()\n"
            "# ---------------------------------------------------------------------------\n",
            1,
            False,
        ),
        (
            "min trip distance (create_driver_intent)",
            r"if distance_meters < MIN_TRIP_DISTANCE_METERS:",
            "if distance_meters < get_min_trip_distance_meters():",
            1,
            False,
        ),
        (
            "min rating (create_driver_intent)",
            r"if driver\.driver_profile\.rating < MIN_DRIVER_RATING:",
            "if driver.driver_profile.rating < get_min_driver_rating():",
            1,
            False,
        ),
        (
            "min rating (check_eligibility)",
            r"if intent\.driver\.driver_profile\.rating < MIN_DRIVER_RATING:",
            "if intent.driver.driver_profile.rating < get_min_driver_rating():",
            1,
            False,
        ),
        (
            "dynamic rating in error messages",
            r'"حداقل امتیاز موردنیاز 4 از 5 است\."',
            'f"حداقل امتیاز موردنیاز {get_min_driver_rating().normalize():f} از 5 است."',
            2,
            True,
        ),
    ],
    # ------------------------------------------------------------------
    "apps/auction/services.py": [
        (
            "import policy getters",
            r"from apps\.intent\.models import DriverIntent\n",
            "from apps.intent.models import DriverIntent\n"
            "from apps.policy.services import (\n"
            "    check_auction_allowed,\n"
            "    get_daily_auction_quota,\n"
            "    get_default_auction_duration_minutes,\n"
            ")\n",
            1,
            False,
        ),
        (
            "remove hardcoded auction constants",
            r"(?s)# -{20,}\n# [^\n]*Auction\n# -{20,}\n\s*MAX_DISCOUNT_PERCENT = 30\.00\s+"
            r"DEFAULT_AUCTION_DURATION_MINUTES = 10\s+DEFAULT_DAILY_QUOTA = 3\n",
            "# ---------------------------------------------------------------------------\n"
            "# قوانین Auction\n"
            "# ---------------------------------------------------------------------------\n"
            "# سقف تخفیف، مدت Auction و سهمیه روزانه از اپ policy خوانده می‌شوند:\n"
            "#   check_auction_allowed()            → سقف تخفیف + ساعت/منطقه\n"
            "#   get_default_auction_duration_minutes()\n"
            "#   get_daily_auction_quota()\n"
            "# ---------------------------------------------------------------------------\n",
            1,
            False,
        ),
        (
            "daily quota default from policy",
            r'"max_auctions": DEFAULT_DAILY_QUOTA,',
            '"max_auctions": get_daily_auction_quota(),',
            1,
            False,
        ),
        (
            "policy check before quota consumption",
            r'if hasattr\(driver_intent, "auction"\):\n'
            r"        raise InvalidStateTransitionError\(\n"
            r"[^\n]*\n"
            r"        \)\n",
            r"\g<0>"
            "\n"
            "    # بررسی Policy: ساعت‌ها و منطقه‌های ممنوع + سقف تخفیف.\n"
            "    # قبل از مصرف سهمیه انجام می‌شود تا درخواست ردشده سهمیه مصرف نکند.\n"
            "    policy = check_auction_allowed(driver_intent)\n",
            1,
            False,
        ),
        (
            "discount cap from policy",
            r"if discount_percent > MAX_DISCOUNT_PERCENT:",
            "if discount_percent > policy.max_discount_percent:",
            1,
            False,
        ),
        (
            "discount cap in error message",
            r"\{MAX_DISCOUNT_PERCENT\}",
            "{policy.max_discount_percent.normalize():f}",
            1,
            False,
        ),
        (
            "default duration from policy",
            r"or DEFAULT_AUCTION_DURATION_MINUTES",
            "or get_default_auction_duration_minutes()",
            1,
            False,
        ),
        (
            "store applied time window / region on Auction",
            r"discount_percent=discount_percent,",
            "discount_percent=discount_percent,\n"
            "        time_window=policy.time_window,\n"
            "        region_rule=policy.region_rule,",
            1,
            False,
        ),
    ],
    # ------------------------------------------------------------------
    "apps/matching/services.py": [
        (
            "import policy params",
            r"from apps\.auction\.services import get_active_auctions\n",
            "from apps.auction.services import get_active_auctions\n"
            "from apps.policy.services import get_matching_params\n",
            1,
            False,
        ),
        (
            "remove hardcoded matching constants",
            r"(?s)# -{20,}\n# [^\n]*Matching\n.*?MIN_ACCEPTABLE_SCORE = 0\.5\n",
            "# ---------------------------------------------------------------------------\n"
            "# پارامترهای Matching\n"
            "# ---------------------------------------------------------------------------\n"
            "# آستانه‌های فاصله، حداقل امتیاز و وزن‌ها از اپ policy خوانده می‌شوند\n"
            "# (get_matching_params) و یک‌بار برای هر درخواست در find_best_match گرفته می‌شوند.\n"
            "# ---------------------------------------------------------------------------\n",
            1,
            False,
        ),
        (
            "route_overlap signature",
            r"def route_overlap\(\s*passenger_request: PassengerRequest,\s*driver_intent,\s*\) -> bool:",
            "def route_overlap(\n"
            "        passenger_request: PassengerRequest,\n"
            "        driver_intent,\n"
            "        params=None,\n"
            ") -> bool:",
            1,
            False,
        ),
        (
            "route_overlap thresholds",
            r"(    # [^\n]*\n)?    return \(\s*origin_distance <= MAX_ORIGIN_DISTANCE_METERS\s*"
            r"and destination_distance <= MAX_DESTINATION_DISTANCE_METERS\s*\)",
            "    params = params or get_matching_params()\n"
            "\n"
            r"\1"
            "    return (\n"
            "            origin_distance <= params.max_origin_distance_meters\n"
            "            and destination_distance <= params.max_destination_distance_meters\n"
            "    )",
            1,
            False,
        ),
        (
            "compatibility_score signature",
            r"def compatibility_score\(\s*passenger_request: PassengerRequest,\s*driver_intent,\s*\) -> float:",
            "def compatibility_score(\n"
            "        passenger_request: PassengerRequest,\n"
            "        driver_intent,\n"
            "        params=None,\n"
            ") -> float:",
            1,
            False,
        ),
        (
            "compatibility_score: load params",
            r"    # [^\n]*Origin[^\n]*\n    origin_score = max\(",
            "    params = params or get_matching_params()\n\n" + r"\g<0>",
            1,
            False,
        ),
        (
            "origin distance threshold in score",
            r"/ MAX_ORIGIN_DISTANCE_METERS",
            "/ params.max_origin_distance_meters",
            1,
            False,
        ),
        (
            "destination distance threshold in score",
            r"/ MAX_DESTINATION_DISTANCE_METERS",
            "/ params.max_destination_distance_meters",
            1,
            False,
        ),
        (
            "origin weight",
            r"origin_score \* 0\.4",
            "origin_score * params.origin_weight",
            1,
            False,
        ),
        (
            "destination weight",
            r"destination_score \* 0\.6",
            "destination_score * params.destination_weight",
            1,
            False,
        ),
        (
            "find_best_match: load params once",
            r"active_auctions = get_active_auctions\(\)",
            "active_auctions = get_active_auctions()\n"
            "\n"
            "    # پارامترهای Matching یک‌بار از Policy خوانده می‌شوند.\n"
            "    params = get_matching_params()",
            1,
            False,
        ),
        (
            "find_best_match: pass params to route_overlap",
            r"route_overlap\(\s*passenger_request,\s*intent,\s*\)",
            "route_overlap(\n"
            "                passenger_request,\n"
            "                intent,\n"
            "                params,\n"
            "        )",
            1,
            False,
        ),
        (
            "find_best_match: pass params to compatibility_score",
            r"compatibility_score\(\s*passenger_request,\s*intent,\s*\)",
            "compatibility_score(\n"
            "            passenger_request,\n"
            "            intent,\n"
            "            params,\n"
            "        )",
            1,
            False,
        ),
        (
            "min acceptable score",
            r"and best_score >= MIN_ACCEPTABLE_SCORE",
            "and best_score >= params.min_acceptable_score",
            1,
            False,
        ),
    ],
}

# ثابت‌هایی که بعد از patch نباید در فایل‌های patch‌شده باقی بمانند.
REMOVED_NAMES = [
    "MIN_TRIP_DISTANCE_METERS",
    "MIN_DRIVER_RATING",
    "MAX_DISCOUNT_PERCENT",
    "DEFAULT_AUCTION_DURATION_MINUTES",
    "DEFAULT_DAILY_QUOTA",
    "MAX_ORIGIN_DISTANCE_METERS",
    "MAX_DESTINATION_DISTANCE_METERS",
    "MIN_ACCEPTABLE_SCORE",
]


def main():
    root = Path.cwd()
    results = {}
    errors = []

    for rel_path, edits in EDITS.items():
        path = root / rel_path

        if not path.exists():
            errors.append(f"[{rel_path}] فایل پیدا نشد (از ریشه پروژه اجرا کن).")
            continue

        text = path.read_text(encoding="utf-8")

        if MARKER in text:
            print(f"[skip] {rel_path}: قبلاً patch شده است.")
            continue

        for name, pattern, replacement, expected, optional in edits:
            found = len(re.findall(pattern, text))

            if found != expected:
                if optional and found == 0:
                    print(f"[warn] {rel_path}: «{name}» پیدا نشد و رد شد (اختیاری).")
                    continue

                errors.append(
                    f"[{rel_path}] «{name}»: انتظار {expected} تطابق، پیدا شد {found}."
                )
                continue

            text = re.sub(pattern, replacement, text)

        try:
            compile(text, rel_path, "exec")
        except SyntaxError as exc:
            errors.append(f"[{rel_path}] خطای سینتکس بعد از patch: {exc}")
            continue

        results[rel_path] = text

    if errors:
        print("\nهیچ فایلی تغییر نکرد. مشکلات:")
        for error in errors:
            print("  -", error)
        sys.exit(1)

    for rel_path, text in results.items():
        leftovers = [n for n in REMOVED_NAMES if re.search(rf"\b{n}\b", text)]

        if leftovers:
            print(f"[warn] {rel_path}: هنوز به این ثابت‌ها ارجاع دارد: {', '.join(leftovers)}")

        if DRY_RUN:
            print(f"[dry-run] {rel_path}: OK")
        else:
            (root / rel_path).write_text(text, encoding="utf-8")
            print(f"[done] {rel_path}")

    print("\nتمام شد." if not DRY_RUN else "\nDry-run موفق بود؛ بدون --dry-run اجرا کن.")


if __name__ == "__main__":
    main()
