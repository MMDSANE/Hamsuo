# HAMSUO | همسو

## Technical Handoff & Current System State

> این سند مرجع اصلی ادامه توسعه پروژه HAMSUO است.
>
> هدف این README این است که یک AI Agent یا Developer جدید بتواند پروژه را از وضعیت فعلی ادامه دهد، بدون اینکه کاربر مجبور باشد تمام فایل‌های پروژه و تصمیمات قبلی را دوباره توضیح دهد.
>
> **قبل از هر تغییر، این سند + کد فعلی مرتبط با همان مرحله باید بررسی شوند.**
>
> ساختار Appها، نام Modelها، Serviceها و تصمیمات معماری بدون درخواست صریح کاربر نباید تغییر کنند.

---

# 1. Product

HAMSUO یک:

```text
Reverse Ride-Hailing Auction Layer
```

است.

ایده اصلی:

راننده ابتدا مسیر خود را مشخص می‌کند و برای آن یک تخفیف ثابت تعیین می‌کند.

Passengerها در صورت سازگاری مسیر می‌توانند آن سفر را ببینند و:

```text
Accept
یا
Reject
```

کنند.

Passenger قیمت جدید پیشنهاد نمی‌دهد.

---

# 2. Product Flow

Flow اصلی سیستم:

```text
Driver
  │
  ▼
Driver Intent
  │
  ▼
Route Lock
  │
  ▼
Eligibility (Policy)
  │
  ▼
Auction (Policy: discount cap + time/region rules)
  │
  ▼
Passenger Matching (Policy: thresholds/weights)
  │
  ▼
Passenger Accept / Reject
  │
  ▼
Trip
  │
  ├────────► Safety
  ├────────► Trust
  ├────────► Settlement
  │
  ▼
Trip Completed
  │
  ▼
Intent Completed
```

---

# 3. Current Project Status

وضعیت واقعی فعلی:

```text
accounts    ✅
intent      ✅
auction     ✅
matching    ✅
trip        ✅
policy      🟢 Core Complete (Admin API pending)
safety      ⏳ NEXT PHASE
trust       ⏳
settlement  ⏳
anomaly     ⏳
realtime    ⏳
Celery      ⏳
frontend    ⏳
```

بنابراین:

```text
Accounts
   ↓
Intent
   ↓
Auction
   ↓
Matching
   ↓
Trip
   ↓
Policy (business rules extracted from all of the above)
```

تا این مرحله پیاده‌سازی شده است.

**قدم بعدی اصلی: `Policy Admin API` (بخش ۳۶.۴)، سپس `safety`**

---

# 4. Technology Stack

```text
Python 3.13
Django 5.2
Django REST Framework
PostgreSQL
PostGIS
Django Channels
Redis
Celery
Celery Beat
django-filter
drf-spectacular
CORS
React
Vite
Axios
React Router
Mapbox / نشان
Gunicorn
Nginx
```

---

# 5. Project Architecture

Domain Apps:

```text
apps/
├── accounts/
├── intent/
├── auction/
├── matching/
├── trip/
├── safety/
├── trust/
├── settlement/
├── anomaly/
└── policy/
```

Infrastructure:

```text
core/
realtime/
```

نکته مهم:

```text
core
realtime
```

Domain App نیستند.

---

# 6. Golden Architecture Rules

## Rule 1 — Service Layer

Business Logic باید داخل:

```text
services.py
```

باشد.

View فقط باید:

```text
Request
  ↓
Validation
  ↓
Service
  ↓
Response
```

را انجام دهد.

---

## Rule 2 — No IDs in URL

یکی از قوانین اصلی HAMSUO:

```text
NO IDs IN URL PATHS
```

نباید APIهایی مثل این طراحی شوند:

```text
/trip/<id>/
/auction/<id>/accept/
/intent/<id>/complete/
```

در عوض سیستم از:

```text
request.user
```

و در صورت نیاز Request Body استفاده می‌کند.

نمونه:

```text
POST /api/trip/start/
POST /api/trip/complete/
POST /api/auction/accept/
POST /api/auction/reject/
```

**این قانون در طراحی Policy Admin API (بخش ۳۶.۴) هم باید رعایت شود** — یعنی حتی مدیریت TimeWindow/RegionRule هم نباید از ID در URL استفاده کند.

---

## Rule 3 — Incremental Development

هر تغییر:

```text
Inspect
 ↓
Implement
 ↓
Test
 ↓
Verify
 ↓
Update README
```

باشد.

---

## Rule 4 — Do Not Redesign Working Code

اگر یک Flow فعلی کار می‌کند:

```text
DO NOT REWRITE IT
```

فقط برای تمیزتر بودن معماری، سیستم موجود بازطراحی نشود.

Policy Phase دقیقاً طبق همین قانون انجام شد: منطق و جریان `intent` / `auction` / `matching` عوض نشد، فقط ثابت‌های Hardcode با فراخوانی `apps.policy.services` جایگزین شدند.

---

# 7. Accounts

مسئول:

```text
Authentication
Users
Roles
Profiles
Permissions
OTP
Admin
JWT
```

Roles:

```text
DRIVER
PASSENGER
ADMIN
```

Permissions:

```text
IsDriver
IsPassenger
IsAdmin
IsDriverOrPassenger
```

---

## DriverProfile

اطلاعات راننده:

```text
national_id
license_number
vehicle_plate
vehicle_model
vehicle_color
is_verified
is_active_driver
rating
```

Rating:

```python
rating = models.DecimalField(
    max_digits=3,
    decimal_places=2,
    default=0.00,
)
```

محدوده:

```text
0.00 → 5.00
```

قانون فعلی:

```text
Driver Rating >= get_min_driver_rating()   # از Policy (پیش‌فرض 4.00)
        ↓
Eligible
```

Rating در آینده توسط `trust` محاسبه و به‌روزرسانی خواهد شد.

---

# 8. Intent

مسئول:

```text
Driver Intent
Route Lock
Eligibility
Intent Activation
Intent Completion
```

Models:

```text
DriverIntent
LockedDestination
```

---

## Intent State Machine

```text
PENDING
   ↓
LOCKED
   ↓
ACTIVE
   ↓
COMPLETED
```

Cancel نیز پیاده‌سازی شده (بخش ۴۶):

```text
PENDING / LOCKED / ACTIVE
   ↓
CANCELLED
```

---

## Intent Creation

Driver ارسال می‌کند:

```text
origin
destination
discount_percent
duration_minutes
```

Flow:

```text
POST /api/intent/create/
        ↓
create_driver_intent()
        ↓
PENDING
        ↓
lock_destination()
        ↓
LOCKED
        ↓
check_eligibility()
        ↓
activate_intent()
        ↓
ACTIVE
```

بعد از Active شدن:

```text
activate_intent()
        ↓
create_auction()
```

---

## Intent Eligibility

شرایط:

```text
phone verified
AND
rating >= get_min_driver_rating()          # Policy، پیش‌فرض 4.00
AND
distance >= get_min_trip_distance_meters() # Policy، پیش‌فرض 500
AND
driver has no other active intent
```

---

## Intent Services

```text
create_driver_intent()
lock_destination()
check_eligibility()
activate_intent()
complete_intent()
cancel_intent()
get_active_intent_for_driver()
```

**تغییر Policy Phase:** ثابت‌های `MIN_DRIVER_RATING` و `MIN_TRIP_DISTANCE_METERS` حذف شدند. مقدارها اکنون از `apps.policy.services.get_min_driver_rating()` و `get_min_trip_distance_meters()` خوانده می‌شوند. رفتار پیش‌فرض (بدون رکورد Policy در دیتابیس) دقیقاً همان قبل است.

---

# 9. Auction

مسئول:

```text
Auction Creation
Driver Discount
Auction Lifecycle
Passenger Decision
Daily Quota
Policy Enforcement (زمان، منطقه، سقف تخفیف)
```

Models:

```text
Auction
AuctionOffer
DailyQuota
```

---

## Auction State

```text
PENDING
ACTIVE
EXPIRED
CLOSED
```

---

## Auction Creation

ارتباط:

```text
DriverIntent
      │
      │ 1:1
      ▼
Auction
```

`activate_intent()` باعث ایجاد Auction می‌شود.

Flow به‌روزشده‌ی `create_auction()`:

```text
Intent باید ACTIVE باشد
        ↓
Intent نباید Auction قبلی داشته باشد
        ↓
check_auction_allowed(driver_intent)     ← Policy: ساعت + منطقه + سقف تخفیف
        ↓
discount_percent <= policy.max_discount_percent
        ↓
check_and_consume_daily_quota()          ← Policy: سهمیه روزانه
        ↓
Auction ساخته می‌شود
    (discount_percent, time_window, region_rule ذخیره می‌شوند)
```

**نکته مهم ترتیب:** بررسی Policy (ساعت/منطقه/سقف) **قبل از** مصرف سهمیه روزانه انجام می‌شود. یعنی اگر حراج به‌خاطر ساعت یا منطقه ممنوع رد شود، سهمیه‌ی راننده مصرف نمی‌شود.

---

## Driver Discount

Driver خودش تخفیف را تعیین می‌کند:

```text
discount_percent
```

حد فعلی:

```text
سقف نهایی = min(سقف سراسری از DiscountCap، سقف منطقه‌ای از RegionRule)
پیش‌فرض سراسری در نبود DiscountCap فعال: 30٪
```

Passenger نمی‌تواند این مقدار را تغییر دهد.

---

# 10. AuctionOffer

AuctionOffer نشان‌دهنده تصمیم Passenger است.

```text
ACCEPTED
REJECTED
```

Flow:

```text
Passenger
   │
   ├── Accept
   │
   └── Reject
```

Passenger قیمت پیشنهاد نمی‌دهد.

---

# 11. Auction Service

توابع اصلی:

```text
_get_or_create_daily_quota()
check_and_consume_daily_quota()
create_auction()
expire_auction()
expire_due_auctions()
accept_auction()
reject_auction()
get_active_auctions()
```

**تغییر Policy Phase:** ثابت‌های `MAX_DISCOUNT_PERCENT`، `DEFAULT_AUCTION_DURATION_MINUTES`، `DEFAULT_DAILY_QUOTA` حذف شدند و از `apps.policy.services` خوانده می‌شوند (`check_auction_allowed()`، `get_default_auction_duration_minutes()`، `get_daily_auction_quota()`).

---

## Important Internal Connection

Matching مستقیماً Auction Model را مدیریت نمی‌کند.

Matching از:

```python
get_active_auctions()
```

استفاده می‌کند.

بنابراین:

```text
Matching
   ↓
Auction Service
   ↓
Active Auctions
```

---

# 12. DailyQuota

هر Driver تعداد محدودی Auction روزانه دارد.

```text
مقدار پیش‌فرض: 3 (از PolicySetting: daily_auction_quota)
```

⚠️ **نکته:** `DailyQuota.max_auctions` فقط در لحظه‌ی ساخت رکورد روزانه (اولین Auction آن راننده در آن روز) از Policy خوانده می‌شود. اگر مدیر سیستم مقدار Policy را وسط روز تغییر دهد، رکوردهای `DailyQuota` همان روز به‌صورت خودکار به‌روز نمی‌شوند. اگر رفتار Real-time لازم شد، باید جداگانه بررسی شود.

---

# 13. Matching

مسئول:

```text
PassengerRequest
Route Matching
Distance
Compatibility Score
Best Auction
```

Model:

```text
PassengerRequest
```

---

# 14. PassengerRequest

Status:

```text
PENDING
MATCHED
ACCEPTED
REJECTED
NO_MATCH
CANCELLED
```

PassengerRequest یعنی:

```text
Passenger is looking for a suitable trip.
```

در حالی که:

```text
Trip
=
An actual accepted journey.
```

این دو نباید با هم یکی شوند.

---

# 15. Passenger Request Flow

```text
Passenger
   ↓
POST /api/matching/request/
   ↓
PassengerRequest
   ↓
PENDING
   ↓
find_best_match()
   ↓
MATCHED
```

اگر Match پیدا نشود:

```text
NO_MATCH
```

اگر Passenger درخواست را لغو کند:

```text
CANCELLED
```

---

# 16. Matching Algorithm

Matching از:

```text
Active Auctions
```

استفاده می‌کند.

برای هر Auction:

```text
Auction
   ↓
DriverIntent
   ↓
Origin
Destination
```

با PassengerRequest مقایسه می‌شود.

---

## Compatibility Score

وزن فعلی (پیش‌فرض؛ از Policy قابل تنظیم):

```text
Origin      = 40%
Destination = 60%
```

حداقل Score:

```text
MIN_ACCEPTABLE_SCORE = 0.5   (پیش‌فرض؛ از Policy قابل تنظیم)
```

**تغییر Policy Phase:** `find_best_match()` پارامترهای Matching (آستانه فاصله مبدأ/مقصد، حداقل Score، وزن‌ها) را **یک‌بار در ابتدای هر درخواست** از `apps.policy.services.get_matching_params()` می‌خواند و همان شیء را به `route_overlap()` و `compatibility_score()` پاس می‌دهد — یعنی به‌ازای هر Auction یک Query جدا به Policy زده نمی‌شود.

---

## Matching Responsibility

Matching فقط Match پیدا می‌کند.

تصمیم Passenger در Matching انجام نمی‌شود.

```text
Matching
    ↓
Find Auction
    ↓
Passenger
    ↓
Accept / Reject
    ↓
Auction Service
```

---

# 17. Passenger Active Request Rule

هر Passenger در هر لحظه فقط باید یک Request فعال داشته باشد.

وضعیت‌های فعال:

```text
PENDING
MATCHED
ACCEPTED
```

بنابراین:

```text
Passenger
   ↓
Request #1
   ↓
Still Active
   ↓
Request #2
   ❌
```

اما پس از تعیین تکلیف:

```text
REJECTED
NO_MATCH
CANCELLED
```

می‌تواند Request جدید ایجاد کند.

برای `ACCEPTED`، Lifecycle باید با Trip هماهنگ باشد:

```text
Request
   ↓
ACCEPTED
   ↓
Trip
   ↓
Trip COMPLETED
   ↓
Passenger can request again
```

این بخش باید در ادامه توسعه Trip/Passenger lifecycle با دقت حفظ شود.

---

# 18. Matching API

Public:

```text
POST /api/matching/request/
POST /api/matching/cancel/
```

Admin:

```text
POST /api/matching/admin/list/
POST /api/matching/admin/accepted/
```

---

# 19. Trip

## وضعیت: COMPLETE ✅

Trip در پروژه پیاده‌سازی شده و Flow اصلی آن تست شده است. Policy Phase هیچ تغییری در Trip اعمال نکرد.

مسئول:

```text
Accepted Auction
↓
Trip Creation
↓
TripPassenger
↓
Trip Lifecycle
↓
Trip Completion
```

---

# 20. Trip Model

Status:

```text
PENDING
ONGOING
COMPLETED
CANCELLED
```

---

# 21. TripPassenger

برای اتصال Passenger به Trip استفاده می‌شود.

Status:

```text
BOOKED
PICKED_UP
DROPPED_OFF
CANCELLED
```

ارتباط:

```text
Trip
  ↓
TripPassenger
  ↓
Passenger
```

---

# 22. Auction → Trip Connection

مهم‌ترین اتصال فعلی سیستم:

```text
AuctionOffer
      ↓
ACCEPTED
      ↓
create_trip_from_accepted_offer()
      ↓
Trip
      ↓
TripPassenger
      ↓
Auction CLOSED
```

یعنی Accept کردن Auction فقط یک رکورد Offer نمی‌سازد.

بلکه باعث ایجاد Trip واقعی نیز می‌شود.

---

# 23. Trip Services

توابع اصلی:

```text
create_trip_from_accepted_offer()
start_trip()
complete_trip()
```

---

# 24. Trip API

```text
GET  /api/trip/current/
POST /api/trip/start/
POST /api/trip/complete/
```

هیچ IDای در URL استفاده نمی‌شود.

---

# 25. Trip Start

Driver:

```text
POST /api/trip/start/
```

را ارسال می‌کند.

سیستم Trip مربوط به Driver را پیدا می‌کند.

Flow:

```text
PENDING
   ↓
ONGOING
```

---

# 26. Trip Completion

Driver:

```text
POST /api/trip/complete/
```

را ارسال می‌کند.

Flow:

```text
ONGOING
   ↓
COMPLETED
```

سپس:

```text
Trip
  ↓
complete_intent()
  ↓
DriverIntent
  ↓
COMPLETED
```

این ارتباط باید حفظ شود.

---

# 27. End-to-End Scenario #1

## Driver Creates a Trip Opportunity

```text
Driver Login
    ↓
POST /api/intent/create/
    ↓
DriverIntent
    ↓
PENDING
    ↓
Lock Destination
    ↓
LOCKED
    ↓
Eligibility (Policy: rating, distance)
    ↓
ACTIVE
    ↓
Policy Check (ساعت/منطقه/سقف تخفیف)
    ↓
Auction Created
    ↓
Auction ACTIVE
```

---

# 28. End-to-End Scenario #2

## Passenger Finds the Trip

```text
Passenger Login
    ↓
POST /api/matching/request/
    ↓
PassengerRequest
    ↓
PENDING
    ↓
Matching (Policy: thresholds/weights)
    ↓
get_active_auctions()
    ↓
Auction
    ↓
DriverIntent
    ↓
Route Comparison
    ↓
Compatibility Score
    ↓
MATCHED
```

---

# 29. End-to-End Scenario #3

## Passenger Rejects

```text
Passenger
    ↓
Reject
    ↓
POST /api/auction/reject/
    ↓
AuctionOffer
    ↓
REJECTED
```

Auction می‌تواند همچنان:

```text
ACTIVE
```

باقی بماند.

---

# 30. End-to-End Scenario #4

## Passenger Accepts

```text
Passenger
    ↓
Accept
    ↓
POST /api/auction/accept/
    ↓
AuctionOffer
    ↓
ACCEPTED
    ↓
create_trip_from_accepted_offer()
    ↓
Trip
    ↓
TripPassenger
    ↓
Auction CLOSED
```

---

# 31. End-to-End Scenario #5

## Driver Starts Trip

```text
Trip
   ↓
PENDING
   ↓
POST /api/trip/start/
   ↓
ONGOING
```

---

# 32. End-to-End Scenario #6

## Driver Completes Trip

```text
Trip
   ↓
ONGOING
   ↓
POST /api/trip/complete/
   ↓
Trip COMPLETED
   ↓
Intent COMPLETED
```

---

# 33. Complete System Scenario

سناریوی کامل:

```text
                    DRIVER
                       │
                       ▼
                 Create Intent
                       │
                       ▼
                    PENDING
                       │
                       ▼
                 Lock Destination
                       │
                       ▼
                    LOCKED
                       │
                       ▼
                  Eligibility (Policy)
                  ├─ Verified
                  └─ Rating >= min (Policy)
                       │
                       ▼
                    ACTIVE
                       │
                       ▼
              Policy Check (Time/Region/Cap)
                       │
                       ▼
                    AUCTION
                       │
                       │
                       │
                       ▼
                    MATCHING (Policy params)
                       ▲
                       │
                Passenger Request
                       │
                       ▼
                    MATCHED
                       │
                ┌──────┴──────┐
                ▼             ▼
             REJECT         ACCEPT
                              │
                              ▼
                         AuctionOffer
                           ACCEPTED
                              │
                              ▼
                             TRIP
                              │
                           PENDING
                              │
                              ▼
                           ONGOING
                              │
                              ▼
                          COMPLETED
                              │
                              ├────► Intent COMPLETED
                              ├────► Trust
                              ├────► Settlement
                              ├────► Safety
                              └────► Anomaly
```

---

# 34. How Apps Communicate

این بخش برای Agent بعدی بسیار مهم است.

## Accounts → Intent

Intent از User مربوط به Driver استفاده می‌کند.

```text
accounts.User
      ↓
DriverIntent.driver
```

Eligibility نیز از:

```text
User.is_phone_verified
DriverProfile.rating
```

استفاده می‌کند.

---

## Policy → Intent / Auction / Matching

این ارتباط در Policy Phase اضافه شد و برای Agent بعدی حیاتی است:

```text
apps.policy.services
      │
      ├──► intent.services   (get_min_driver_rating, get_min_trip_distance_meters)
      ├──► auction.services  (check_auction_allowed, get_default_auction_duration_minutes,
      │                        get_daily_auction_quota)
      └──► matching.services (get_matching_params)
```

**هیچ‌کدام از این سه اپ دیگر ثابت Hardcode برای قوانین Business ندارند.** اگر ثابت جدیدی لازم شد (مثلاً برای Safety یا Settlement)، باید طبق همین الگو به `apps/policy/defaults.py` و `apps/policy/services.py` اضافه شود، نه در خود اپ.

`policy` هیچ Importی از `intent` / `auction` / `matching` ندارد — جهت وابستگی یک‌طرفه است.

---

## Intent → Auction

وقتی Intent فعال می‌شود:

```text
intent.services.activate_intent()
      ↓
auction.services.create_auction()
      ↓ (داخل create_auction)
policy.services.check_auction_allowed()
```

رابطه:

```text
DriverIntent 1 ─── 1 Auction
```

---

## Auction → Matching

Matching Auction جدید نمی‌سازد.

فقط:

```text
matching
   ↓
get_active_auctions()
```

را صدا می‌زند.

سپس:

```text
Auction
   ↓
DriverIntent
   ↓
Route
```

را برای Matching استفاده می‌کند.

---

## Matching → Auction

Matching Match را پیدا می‌کند.

اما Accept / Reject را انجام نمی‌دهد.

```text
Matching
   ↓
matched Auction
   ↓
Passenger
   ↓
Auction API
   ↓
Auction Service
```

---

## Auction → Trip

بعد از Accept:

```text
accept_auction()
      ↓
AuctionOffer ACCEPTED
      ↓
create_trip_from_accepted_offer()
      ↓
Trip
```

---

## Trip → Intent

بعد از Complete:

```text
complete_trip()
      ↓
complete_intent()
      ↓
Intent COMPLETED
```

---

## Trip → Future Systems

بعد از تکمیل Trip، داده‌های Trip در آینده وارد:

```text
Trust
Settlement
Anomaly
```

می‌شوند.

---

# 35. Dependency Flow

Dependency اصلی فعلی:

```text
                    accounts
                       │
          ┌────────────┴────────────┐
          ▼                         ▼
       intent                    matching
          │                         │
          ▼                         │
       auction ◄────────────────────┘
          │
          ▼
         trip
          │
     ┌────┼───────────┐
     ▼    ▼           ▼
   trust safety   settlement
     │      │          │
     └──────┴──────────┘
              │
              ▼
           anomaly

policy (بدون وابستگی به بالا؛ intent/auction/matching از policy می‌خوانند)
```

این دیاگرام Conceptual است؛ import dependency واقعی هر فایل باید قبل از تغییر بررسی شود.

---

# 36. Policy

## وضعیت: 🟢 Core Complete (Admin API Pending)

Policy از حالت Initial Infrastructure خارج شد و اکنون **تنها منبع تعریف قوانین Business** در کل پروژه است. تمام ثابت‌های Hardcode قبلی حذف و به Policy منتقل شدند.

---

## 36.1 Models

### PolicySetting

مقدارهای عددی ساده و قابل تنظیم:

```text
key    : یکی از کلیدهای apps/policy/defaults.py (SETTING_SPECS)
value  : Decimal
is_active : Boolean
```

کلیدهای فعلی:

```text
min_driver_rating                       (پیش‌فرض 4.00)
daily_auction_quota                     (پیش‌فرض 3)
default_auction_duration_minutes        (پیش‌فرض 10)
min_trip_distance_meters                (پیش‌فرض 500)
max_origin_distance_meters              (پیش‌فرض 5000)
max_destination_distance_meters         (پیش‌فرض 5000)
min_acceptable_score                    (پیش‌فرض 0.5)
origin_score_weight                     (پیش‌فرض 0.4)
destination_score_weight                (پیش‌فرض 0.6)
```

اگر رکورد فعالی برای یک کلید نباشد، مقدار پیش‌فرض همان (`defaults.py`) استفاده می‌شود — یعنی با دیتابیس Policy خالی، رفتار سیستم دقیقاً مثل قبل از Policy Phase است.

### TimeWindow

بازه‌ی زمانی روزانه:

```text
rule_type     : ALLOWED | BLOCKED
start_time / end_time  (می‌تواند از نیمه‌شب رد شود، مثلاً 22:00–02:00)
days_of_week  : لیست 0..6 (خالی = همه روزها)
region_rule   : FK اختیاری به RegionRule (خالی = قانون سراسری)
is_active
```

قوانین ارزیابی:

```text
BLOCKED همیشه بر ALLOWED غلبه دارد.
اگر حداقل یک ALLOWED فعال (سراسری یا همان منطقه) وجود داشته باشد،
    فقط داخل یکی از آن بازه‌ها مجاز است (Whitelist).
اگر هیچ ALLOWED ای نباشد و BLOCKED هم رد نکرده باشد → مجاز.
```

### RegionRule

```text
status  : FREE | LIMITED | BLOCKED
max_discount_percent : فقط برای LIMITED
boundary : GeoJSON (Polygon یا MultiPolygon)، مختصات [lng, lat]
           (فعلاً JSONField؛ در آینده قابل ارتقا به GIS PolygonField)
is_active
```

بررسی «داخل منطقه بودن» با Ray Casting در `apps/policy/geo.py` انجام می‌شود (بدون وابستگی به PostGIS). راننده اگر **مبدأ یا مقصد** Intent‌اش داخل یک منطقه باشد، مشمول قانون آن منطقه است.

### DiscountCap

```text
max_percent, is_active
```

سقف سراسری. اگر چند رکورد فعال باشد، کمترین مقدار اعمال می‌شود.

---

## 36.2 Services (`apps/policy/services.py`)

```text
get_setting(key)                       → مقدار فعال یا پیش‌فرض
get_min_driver_rating()
get_daily_auction_quota()
get_default_auction_duration_minutes()
get_min_trip_distance_meters()
get_max_origin_distance_meters()
get_max_destination_distance_meters()
get_min_acceptable_score()
get_score_weights()                    → (origin, destination) نرمال‌شده به مجموع 1
get_global_discount_cap()              → کمترین DiscountCap فعال یا پیش‌فرض
get_matching_params()                  → MatchingParams (یک‌بار برای هر Matching Request)
check_auction_allowed(driver_intent, at=None)
    → AuctionPolicyDecision(max_discount_percent, time_window, region_rule)
    → در نقض قوانین: EligibilityError
```

`check_auction_allowed()` منطق اصلی Policy است: اول بازه‌های زمانی سراسری، بعد منطقه‌هایی که مبدأ/مقصد راننده داخلشان است (BLOCKED → رد، بازه‌ی همان منطقه → مثل قانون سراسری، LIMITED → سقف منطقه) و در نهایت سقف تخفیف نهایی را برمی‌گرداند.

---

## 36.3 Admin و Seed

- تمام مدل‌ها در `apps/policy/admin.py` ثبت شده‌اند (`TimeWindow` به‌صورت Inline زیر `RegionRule`).
- دستور مدیریتی `python manage.py seed_policy` مقدارهای پیش‌فرض `PolicySetting` و یک `DiscountCap` سراسری می‌سازد؛ Idempotent است و رکورد موجود را دست نمی‌زند.
- **مدیر سیستم فعلاً از همین ادمین جنگو، ساعت‌ها و منطقه‌ها را دستی تنظیم می‌کند.** تشخیص خودکار مناطق شلوغ در فاز بعدی (احتمالاً همراه `anomaly` یا یک ماژول جدا) اضافه می‌شود؛ الان پیاده نشده.

---

## 36.4 Exact Next Step — Policy Admin API

**این قدم بعدی است، قبل از Safety.**

هدف: یک API برای مدیریت `PolicySetting` / `TimeWindow` / `RegionRule` / `DiscountCap` که فقط `IsAdmin` به آن دسترسی دارد، طبق Rule 2 (بدون ID در URL).

نکات طراحی:
- چون این مدل‌ها معمولاً چندتایی هستند (چند TimeWindow، چند RegionRule)، برای عملیات روی یک رکورد خاص باید از یک شناسه‌ی معنادار در Body استفاده شود (نه ID در URL) — مثلاً `key` برای PolicySetting، یا یک UUID/slug که در Body پاس داده می‌شود. الگوی دقیق باید قبل از پیاده‌سازی با کاربر تأیید شود، چون هیچ نمونه‌ی مشابهی (لیست چندتایی با ویرایش تکی) در بقیه‌ی پروژه با همین قانون وجود ندارد.
- مسیرهای پیشنهادی (نمونه، نه قطعی):
  ```text
  GET  /api/policy/settings/
  POST /api/policy/settings/update/
  GET  /api/policy/regions/
  POST /api/policy/regions/create/
  POST /api/policy/regions/update/
  POST /api/policy/time-windows/create/
  ...
  ```
- Serializer باید همان Validationهای موجود در `models.py` (`clean()`) و `geo.validate_boundary()` را رعایت کند.
- قبل از پیاده‌سازی، `apps/policy/models.py` و `apps/policy/services.py` (همین نسخه) باید مطالعه شوند — این‌ها منبع Truth هستند.

بعد از این API، طبق Roadmap (بخش ۴۸)، نوبت `Safety` است.

---

# 37. Safety

وضعیت:

```text
⏳ بعد از Policy Admin API
```

هدف:

```text
Trip
  ↓
Safety
```

قابلیت‌های آینده:

```text
Live Location
Trip Tracking
SOS
Safety Alerts
Emergency Events
```

قبل از شروع، طبق بخش ۴۷، فایل‌های `apps/trip/` باید بررسی شوند تا مشخص شود Safety به کدام state/eventهای Trip متصل می‌شود.

---

# 38. Trust

وضعیت:

```text
⏳
```

مسئول:

```text
Driver Rating
Passenger Rating
Trust Score
```

Flow آینده:

```text
Trip Completed
      ↓
Passenger rates Driver
      ↓
Trust
      ↓
DriverProfile.rating
```

---

# 39. Settlement

وضعیت:

```text
⏳
```

مسئول:

```text
Fare
Discount
Financial Settlement
```

Flow:

```text
Trip Completed
      ↓
Calculate Fare
      ↓
Apply Discount
      ↓
Settlement
```

---

# 40. Anomaly

وضعیت:

```text
⏳
```

هدف:

```text
Auction Behavior
Passenger Behavior
Driver Behavior
Trip Behavior
```

برای تشخیص رفتار غیرعادی. **تشخیص خودکار مناطق/ساعات شلوغ برای Policy** (بخش ۳۶.۳) احتمالاً به این اپ مرتبط خواهد بود.

---

# 41. Realtime

وضعیت:

```text
⏳
```

Infrastructure:

```text
Django Channels
Redis
WebSocket
```

استفاده آینده:

```text
Live Location
Trip Status
Auction Updates
Safety Events
```

---

# 42. Celery

وضعیت:

```text
⏳
```

کارهای Background:

```text
Auction Expiration
Notifications
Periodic Checks
Anomaly Detection
Async Processing
```

---

# 43. Frontend

وضعیت:

```text
⏳
```

Stack:

```text
React
Vite
Axios
React Router
```

ساختار فعلی:

```text
src/
├── components/
│   ├── common/
│   ├── auth/
│   ├── map/
│   ├── auction/
│   ├── trip/
│   └── safety/
├── pages/
│   ├── auth/
│   ├── driver/
│   └── passenger/
├── services/
│   ├── api/
│   └── auth/
├── hooks/
└── utils/
```

Frontend integration بعد از تثبیت Backend ادامه پیدا می‌کند.

---

# 44. Testing Status

تا این مرحله:

```text
Intent
Auction
Matching
Trip
Policy   ← جدید
```

تست شده‌اند.

Intent:

```text
10 tests
10 passed
```

Trip نیز Service Flow آن تست شده است.

Auction → Trip نیز تست شده:

```text
Accepted AuctionOffer
        ↓
Trip created
        ↓
TripPassenger created
        ↓
Auction CLOSED
```

**Policy (جدید):**

```text
apps/policy/tests/test_services.py
34 tests, 34 passed
```

پوشش: `point_in_boundary` / `validate_boundary` (Polygon، MultiPolygon، Feature، حفره)، PolicySetting (پیش‌فرض، override، رکورد غیرفعال، کلید نامعتبر، Validation)، DiscountCap (پیش‌فرض، کمترین فعال)، TimeWindow (بلاک، Whitelist، BLOCKED>ALLOWED، روزهای هفته، عبور از نیمه‌شب، Validation)، RegionRule (بلاک، غیرفعال، بدون boundary، سقف منطقه‌ای، کمترین سقف بین چند منطقه، Validation)، دستور `seed_policy` (Idempotent بودن).

⚠️ روی دیتابیس PostGIS واقعی پروژه هنوز اجرا نشده — قبل از ادامه، `python manage.py test apps.policy apps.intent apps.auction apps.matching apps.trip` را روی محیط واقعی اجرا و نتیجه را تأیید کن.

---

# 45. Known Technical Debt

## 45.1 Auction closes after first Accept

فعلاً:

```text
Auction
   ↓
first Passenger Accept
   ↓
Auction CLOSED
```

در حالی که سند محصول (۲۱ صفحه‌ای) از ظرفیت چند-مسافره صحبت می‌کند و Trip قابلیت چند Passenger دارد.

**کاربر تصمیم گرفته این ناسازگاری را خودش بعداً برطرف کند. تا اطلاع بعدی این بخش تغییر داده نشود.**

---

## 45.2 PassengerRequest ↔ AuctionOffer

در حال حاضر AuctionOffer مستقیماً PassengerRequest را reference نمی‌کند.

قبل از تغییر Model باید Flow کامل بررسی شود.

---

## 45.3 Matching Distance

Distance calculation فعلی MVP است.

در آینده می‌توان GIS calculation دقیق‌تری برای فاصله Point از Route/Segment اضافه کرد.

فعلاً بدون نیاز واقعی تغییر نکند.

---

## 45.4 DailyQuota غیر Real-time نسبت به Policy (جدید)

`DailyQuota.max_auctions` فقط در لحظه‌ی ساخت رکورد روزانه از Policy خوانده می‌شود؛ تغییر Policy وسط روز روی رکوردهای همان روز اثر فوری ندارد (جزئیات در بخش ۱۲).

---

## 45.5 Region Boundary به‌صورت JSONField (جدید)

`RegionRule.boundary` فعلاً GeoJSON در یک `JSONField` است و بررسی «داخل منطقه بودن» با Ray Casting در Python انجام می‌شود (`apps/policy/geo.py`)، نه PostGIS. برای تعداد کم منطقه مشکلی ندارد؛ اگر تعداد/دقت منطقه‌ها زیاد شد، ارتقا به `PolygonField` واقعی (PostGIS) باید بررسی شود.

---

# 46. Intent Cancellation

## وضعیت: ✅ پیاده‌سازی شده

Complete و Cancel دو مفهوم جدا هستند.

```text
Complete
=
Trip successfully finished
```

اما:

```text
Cancel
=
Driver stops the Intent before completion
```

`cancel_intent()` در `apps/intent/services.py` پیاده شده و Intent را از هر یک از وضعیت‌های در جریان (`PENDING` / `LOCKED` / `ACTIVE`) به `CANCELLED` می‌برد.

⚠️ **این تابع فعلاً فقط وضعیت Intent را تغییر می‌دهد.** اگر Intent در وضعیت `ACTIVE` باشد (یعنی Auction فعال دارد)، `cancel_intent()` به‌صورت خودکار Auction مرتبط را `EXPIRE`/`CLOSE` نمی‌کند و سهمیه‌ی مصرف‌شده هم برنمی‌گردد. قبل از قرار دادن این تابع پشت یک API عمومی (`POST /api/intent/cancel/`)، این هماهنگی با `apps/auction/services.py` باید بررسی و تکمیل شود.

---

# 47. What The Next Agent Must Do

**پروژه را از اول نساز.**

ابتدا این README را بخوان.

سپس فقط فایل‌های مربوط به مرحله بعد را بررسی کن.

مرحله بعد (به ترتیب):

```text
1. Policy Admin API   (بخش ۳۶.۴)
2. SAFETY             (بخش ۳۷)
```

قبل از شروع Policy Admin API:

```text
apps/policy/models.py
apps/policy/services.py
apps/policy/defaults.py
apps/policy/geo.py
apps/policy/admin.py
```

را بررسی کن — این‌ها منبع Truth قوانین Business هستند.

قبل از شروع Safety:

```text
apps/trip/models.py
apps/trip/services.py
apps/trip/views.py
apps/trip/urls.py
apps/trip/tests/
```

را بررسی کن تا دقیقاً مشخص باشد Safety به کدام Trip state و eventها متصل خواهد شد.

سپس:

```text
apps/safety/
```

را طراحی و پیاده‌سازی کن.

---

# 48. Recommended Development Roadmap

```text
[x] Project Skeleton
[x] accounts
[x] Driver Rating
[x] Intent
[x] Auction
[x] Matching
[x] Trip
[x] Policy Completion (Models + Services + Wiring)

[ ] Policy Admin API
[ ] Safety
[ ] Trust
[ ] Settlement
[ ] Anomaly
[ ] Realtime
[ ] Celery
[ ] Frontend Integration
[ ] Full End-to-End Testing
[ ] Production Hardening
```

ترتیب پیشنهادی:

```text
Trip
  ↓
Policy Completion  ✅ انجام شد
  ↓
Policy Admin API   ← اینجا هستیم
  ↓
Safety
  ↓
Trust
  ↓
Settlement
  ↓
Anomaly
  ↓
Realtime
  ↓
Celery
  ↓
Frontend
  ↓
Full E2E
```

---

# 49. Exact Next Step

```text
CURRENT POSITION
──────────────────────────────

Accounts
    ↓
Intent
    ↓
Auction
    ↓
Matching
    ↓
Trip
    ↓
Policy (Core Complete)
    ↓
Policy Admin API
    ↓
👉 Safety
```

**`با موفقیت پیاده سازی شد` طراحی و پیاده‌سازی API مدیریتی Policy (بخش ۳۶.۴)، بدون ID در URL و فقط با دسترسی `IsAdmin`.**

بعد از آن: **ساخت Safety Layer روی Trip موجود** (بدون بازنویسی Trip).

---

# 50. Handoff Rules for Future AI Agents

اگر Context قبلی در دسترس نبود، این فایل باید کافی باشد تا Agent بداند:

```text
HAMSUO چیست
Appها چه هستند
Flow اصلی چیست
هر Service چه مسئولیتی دارد
Appها چگونه با هم ارتباط دارند
Policy چگونه قوانین را به بقیه اپ‌ها می‌دهد
Trip چگونه ساخته می‌شود
Accept چگونه به Trip تبدیل می‌شود
Trip چگونه Intent را Complete می‌کند
چه چیزهایی پیاده شده
چه چیزهایی باقی مانده
قدم بعدی چیست
چه چیزهایی نباید تغییر کنند
```

Agent بعدی:

```text
DO:
- Read this README
- Inspect relevant existing files
- Preserve architecture
- Make incremental changes
- Test changes
- Update README

DO NOT:
- Restart implementation
- Recreate existing models
- Rename apps
- Move business logic randomly
- Add IDs to URL paths
- Redesign working flows without request
- Ask user to resend the entire project
- Add new Hardcoded business-rule constants anywhere outside apps/policy
  (اگر ثابت جدیدی لازم شد، در apps/policy/defaults.py و services.py اضافه شود)
- Touch the "Auction closes after first Accept" behavior (بخش ۴۵.۱) — کاربر خودش این را بعداً اصلاح می‌کند
```

اگر اطلاعات یک فایل برای انجام یک Task لازم بود، فقط همان فایل یا فایل‌های ضروری درخواست شوند.

---

# 51. Final Product Flow

```text
                         ACCOUNTS
                            │
             ┌──────────────┴──────────────┐
             ▼                             ▼
          DRIVER                        PASSENGER
             │                             │
             ▼                             ▼
          INTENT                    PASSENGER REQUEST
             │                             │
             ▼                             ▼
       ROUTE LOCK                    MATCHING ◄──┐
             │                             │     │
             ▼                             │     │
        ELIGIBILITY (Policy)               │     │
        ├─ Verified                        │     │
        └─ Rating >= min (Policy)          │     │
             │                             │     │
             ▼                             │     │
     Policy Check (Time/Region/Cap)        │     │
             │                             │     │
             ▼                             │     │
          AUCTION ◄────────────────────────┘     │
             │                                   │
             │ (params: Policy) ─────────────────┘
             ▼
      Passenger Decision
         │          │
         ▼          ▼
       ACCEPT      REJECT
         │
         ▼
    AuctionOffer
     ACCEPTED
         │
         ▼
        TRIP
         │
      ┌──┴──┐
      ▼     ▼
   SAFETY  Trip Lifecycle
            │
            ▼
         COMPLETED
            │
      ┌─────┼─────────┐
      ▼     ▼         ▼
    TRUST SETTLEMENT ANOMALY
            │
            ▼
       INTENT COMPLETE
```

---

# 52. One-Line Project State

```text
HAMSUO currently has the complete core flow from Driver Intent → Auction → Matching →
Passenger Accept/Reject → Trip, all business rules (ratings, quotas, discount caps,
time/region restrictions, matching thresholds) now live in the Policy app instead of
hardcoded constants, and the next development phase is a Policy Admin API followed by Safety.
```

---