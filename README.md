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
Eligibility
  │
  ▼
Auction
  │
  ▼
Passenger Matching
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
safety      ⏳
trust       ⏳
settlement  ⏳
anomaly     ⏳
policy      🟡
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
```

تا این مرحله پیاده‌سازی شده است.

**قدم بعدی اصلی: `safety`**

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
Driver Rating >= 4.00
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
rating >= 4.00
AND
distance >= 500m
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
get_active_intent_for_driver()
```

---

# 9. Auction

مسئول:

```text
Auction Creation
Driver Discount
Auction Lifecycle
Passenger Decision
Daily Quota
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

---

## Driver Discount

Driver خودش تخفیف را تعیین می‌کند:

```text
discount_percent
```

حد فعلی:

```text
MAX_DISCOUNT_PERCENT = 30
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

فعلاً:

```text
DEFAULT_DAILY_QUOTA = 3
```

این مقدار در آینده باید توسط `policy` مدیریت شود.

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

وزن فعلی:

```text
Origin      = 40%
Destination = 60%
```

حداقل Score:

```text
MIN_ACCEPTABLE_SCORE = 0.5
```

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

Trip در پروژه پیاده‌سازی شده و Flow اصلی آن تست شده است.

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
Eligibility
    ↓
Rating >= 4
    ↓
ACTIVE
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
Matching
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
                  Eligibility
                  ├─ Verified
                  └─ Rating >= 4
                       │
                       ▼
                    ACTIVE
                       │
                       ▼
                    AUCTION
                       │
                       │
                       │
                       ▼
                    MATCHING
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

## Intent → Auction

وقتی Intent فعال می‌شود:

```text
intent.services.activate_intent()
      ↓
auction.services.create_auction()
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
```

این دیاگرام Conceptual است؛ import dependency واقعی هر فایل باید قبل از تغییر بررسی شود.

---

# 36. Policy

وضعیت:

```text
🟡 Initial Infrastructure
```

Business Ruleهای فعلی هنوز بخشی Hardcode هستند:

```text
MIN_TRIP_DISTANCE_METERS = 500
MIN_DRIVER_RATING = 4.00
MAX_DISCOUNT_PERCENT = 30
DEFAULT_AUCTION_DURATION_MINUTES = 10
DEFAULT_DAILY_QUOTA = 3
```

هدف:

```text
Hardcoded Rules
      ↓
Policy Database
      ↓
Dynamic Business Rules
```

Models / concepts:

```text
TimeWindow
RegionRule
DiscountCap
```

---

# 37. Safety

وضعیت:

```text
⏳ NEXT PHASE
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

برای تشخیص رفتار غیرعادی.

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

در حالی که Trip قابلیت چند Passenger دارد.

فعلاً تغییر داده نشود.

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

# 46. Intent Cancellation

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

Endpoint موردنظر:

```text
POST /api/intent/cancel/
```

اگر `CANCELLED` هنوز در Model وجود نداشته باشد، باید قبل از استفاده Migration ساخته شود.

اگر Intent فعال باشد:

```text
ACTIVE Intent
      ↓
Cancel
      ↓
Auction نیز باید به‌درستی بسته/Expire شود
```

قبل از پیاده‌سازی نهایی این بخش:

```text
apps/intent/services.py
apps/auction/services.py
```

باید با هم بررسی شوند.

---

# 47. What The Next Agent Must Do

**پروژه را از اول نساز.**

ابتدا این README را بخوان.

سپس فقط فایل‌های مربوط به مرحله بعد را بررسی کن.

مرحله بعد:

```text
SAFETY
```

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

[ ] Safety
[ ] Trust
[ ] Settlement
[ ] Anomaly
[ ] Policy Completion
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
Safety
  ↓
Trust
  ↓
Settlement
  ↓
Anomaly
  ↓
Policy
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
👉 Safety
```

**قدم بعدی: ساخت Safety Layer روی Trip موجود.**

Safety باید بر اساس Trip فعلی طراحی شود، نه اینکه Trip دوباره بازنویسی شود.

---

# 50. Handoff Rules for Future AI Agents

اگر Context قبلی در دسترس نبود، این فایل باید کافی باشد تا Agent بداند:

```text
HAMSUO چیست
Appها چه هستند
Flow اصلی چیست
هر Service چه مسئولیتی دارد
Appها چگونه با هم ارتباط دارند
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
       ROUTE LOCK                    MATCHING
             │                             │
             ▼                             │
        ELIGIBILITY                       │
        ├─ Verified                       │
        └─ Rating >= 4                    │
             │                             │
             ▼                             │
          AUCTION ◄────────────────────────┘
             │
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
HAMSUO currently has the complete core flow from Driver Intent → Auction → Matching → Passenger Accept/Reject → Trip, and the next development phase is Safety.
```

---
