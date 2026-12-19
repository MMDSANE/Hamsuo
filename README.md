# HAMSUO | همسو

[راهنمای اجرای محلی با Docker Compose](docker/README.md)

## ⚡ Quick Reference (برای Agent جدید — قبل از هر چیز این را بخوان)

```text
وضعیت:            Backend Core + Celery + Realtime کامل — قدم بعدی: Frontend Integration
Realtime تست:      بخش ۷۱ (Testing Celery & Realtime) را قبل از فرانت بخوان
معماری:            Django Monolith، هر Domain یک App جدا با services.py
قانون طلایی:        Business Logic → services.py | Business Rule قابل تنظیم → apps/policy
تصمیمات قفل‌شده:    بخش ۶۷ را قبل از هر تغییر بخوان (Auction First-Accept را تغییر نده)
```

**ترتیب Endpointهای Flow اصلی (Happy Path):**

| # | نقش | Endpoint | نتیجه |
|---|------|----------|-------|
| 1 | Driver | `POST /api/settlement/fare-preview/` | دیدن قیمت پایه + سقف تخفیف |
| 2 | Driver | `POST /api/intent/create/` | Intent + Lock + Eligibility + Auction (یکجا) |
| 3 | Driver | `GET /api/intent/me/` | چک وضعیت Intent فعال |
| 4 | Passenger | `POST /api/matching/request/` | ثبت درخواست + Matching فوری |
| 5 | Passenger | `POST /api/auction/accept/` یا `reject/` | تصمیم روی Auction پیشنهادی |
| 6 | Driver | `POST /api/trip/start/` | شروع سفر |
| 7 | Passenger/Driver | `POST /api/safety/sos/` | (در صورت نیاز) اضطراری |
| 8 | Driver | `POST /api/trip/complete/` | پایان سفر → Intent/Request COMPLETED |
| 9 | Passenger | `POST /api/settlement/trips/<trip_id>/payment/` | پرداخت (ZarinPal) |

**جایی که هرکدوم تعریف شده (برای خوندن سریع قبل از تغییر):**

```text
Business Rules (قانون‌ها)     → apps/policy/defaults.py, apps/policy/services.py
Driver Intent Flow            → apps/intent/services.py
Auction + Discount + Quota    → apps/auction/services.py
Passenger Matching            → apps/matching/services.py
Trip Lifecycle                → apps/trip/services.py
Fare/Payment/Refund           → apps/settlement/services.py
SOS/Safety                    → apps/safety/services.py
```

اگر README و کد اختلاف داشتند: کد فعلی را بررسی کن، رفتار واقعی را حفظ کن، بعد README را به‌روز کن (بخش ۷۰).

---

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
  └────────► Anomaly
  │
  ▼
Trip Completed
  │
  ▼
Intent Completed
```

---

# 3. Current Project Status

وضعیت فعلی:

```text
accounts    ✅
intent      ✅
auction     ✅
matching    ✅
trip        ✅
policy      ✅ Core + Admin
safety      ✅ MVP
trust       ⏳
settlement  ✅ MVP
anomaly     ⏳
realtime    ✅ (WebSocket + JWT auth + notify_* wired)
Celery      ✅ (expire_due_auctions هر ۳۰ ثانیه)
frontend    ⏳
```

هسته اصلی Backend، Celery و Realtime پیاده‌سازی و تست شده‌اند.

تمرکز بعدی:

```text
Frontend Integration
        ↓
Full End-to-End Testing
        ↓
Production Hardening
```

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

## Rule 2 — API IDs

اصل اولیه پروژه این بوده که تا حد امکان ID داخل URL قرار نگیرد:

```text
POST /api/auction/accept/
POST /api/auction/reject/
POST /api/trip/start/
POST /api/trip/complete/
```

اما این **قانون مطلق برای تمام APIها نیست**.

برای مثال Payment API فعلی:

```text
POST /api/settlement/trips/<trip_id>/payment/
```

است.

بنابراین قبل از ساخت API جدید باید الگوی APIهای همان App بررسی شود و بدون دلیل معماری موجود تغییر نکند.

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

Policy Phase نیز طبق همین قانون انجام شد: منطق `intent` / `auction` / `matching` عوض نشد، فقط Business Ruleهای Hardcode شده به Policy منتقل شدند.

---

## Rule 5 — Business Rules

Business Ruleهای قابل تنظیم نباید در Appهای Domain به‌صورت Hardcode پراکنده شوند.

منبع اصلی Policy:

```text
apps/policy/defaults.py
apps/policy/services.py
```

است.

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

اطلاعات راننده شامل مواردی مانند:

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
Driver Rating >= get_min_driver_rating()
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
Intent Cancellation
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

Cancel:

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
        ↓
create_auction()
```

---

## Intent Eligibility

شرایط:

```text
phone verified
AND
rating >= get_min_driver_rating()
AND
distance >= get_min_trip_distance_meters()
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

Policy values از:

```text
apps.policy.services
```

خوانده می‌شوند.

---

# 9. Auction

مسئول:

```text
Auction Creation
Driver Discount
Auction Lifecycle
Passenger Decision
Daily Quota
Policy Enforcement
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

```text
Intent باید ACTIVE باشد
        ↓
Intent نباید Auction قبلی داشته باشد
        ↓
check_auction_allowed()
        ↓
discount_percent <= policy.max_discount_percent
        ↓
check_and_consume_daily_quota()
        ↓
Auction ساخته می‌شود
```

ترتیب مهم است:

```text
Policy Check
      ↓
Daily Quota
```

یعنی اگر Auction به‌خاطر Policy رد شود، سهمیه مصرف نمی‌شود.

---

## Driver Discount

Driver خودش:

```text
discount_percent
```

را تعیین می‌کند.

سقف نهایی:

```text
min(
    global DiscountCap,
    regional RegionRule limit
)
```

Passenger نمی‌تواند تخفیف را تغییر دهد.

---

# 10. AuctionOffer

AuctionOffer نشان‌دهنده تصمیم Passenger است:

```text
ACCEPTED
REJECTED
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

Policy values از `apps.policy.services` خوانده می‌شوند.

✅ **`expire_due_auctions()` اکنون هر ۳۰ ثانیه خودکار توسط Celery Beat اجرا می‌شود** (`auction.expire_due_auctions` در `CELERY_BEAT_SCHEDULE`). این تابع همچنین بعد از هر اجرا:
- به راننده هر Auction منقضی‌شده `notify_driver(..., "auction.expired", ...)` می‌فرستد
- به همه PassengerRequestهای PENDING/MATCHED سازگار با آن مسیر `notify_passenger(..., "offer.gone", ...)` می‌فرستد

`create_auction()`، `accept_auction()` و `expire_auction()` (نسخه تکی) هم به همین ترتیب Realtime Event می‌فرستند — جزئیات کامل در بخش ۷۱.

---

## Important Accept Behavior

در Accept:

```text
PassengerRequest
        ↓
MATCHED
        ↓
AuctionOffer ACCEPTED
        ↓
PassengerRequest ACCEPTED
        ↓
Trip Created
        ↓
Auction CLOSED
```

`AuctionOffer` اکنون به `PassengerRequest` مرتبط است:

```text
AuctionOffer
    ↓
passenger_request
    ↓
PassengerRequest
```

این ارتباط برای حفظ Lifecycle درخواست Passenger ضروری است.

---

# 12. DailyQuota

مقدار پیش‌فرض:

```text
3
```

و از Policy خوانده می‌شود.

⚠️ `DailyQuota.max_auctions` در لحظه ایجاد رکورد روزانه از Policy گرفته می‌شود. تغییر Policy در وسط روز، رکورد موجود همان روز را به‌صورت خودکار تغییر نمی‌دهد.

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

Status فعلی:

```text
PENDING
MATCHED
ACCEPTED
COMPLETED
REJECTED
NO_MATCH
CANCELLED
```

نکته مهم:

```text
PassengerRequest
=
درخواست Passenger برای پیدا کردن سفر
```

در حالی که:

```text
Trip
=
سفر واقعی ایجادشده بعد از Accept
```

این دو نباید با هم یکی شوند.

---

# 15. Passenger Request Lifecycle

Flow:

```text
PENDING
   ↓
MATCHED
   ↓
ACCEPTED
   ↓
COMPLETED
```

یا:

```text
PENDING / MATCHED
   ↓
REJECTED
```

یا:

```text
PENDING / MATCHED
   ↓
NO_MATCH
```

یا:

```text
PENDING / MATCHED
   ↓
CANCELLED
```

بعد از:

```text
COMPLETED
```

Passenger می‌تواند Request جدید ایجاد کند.

---

## Active Request Rule

وضعیت‌های Active:

```text
PENDING
MATCHED
ACCEPTED
```

بنابراین Passenger نمی‌تواند هم‌زمان چند Request فعال داشته باشد.

اما:

```text
COMPLETED
REJECTED
NO_MATCH
CANCELLED
```

دیگر Active محسوب نمی‌شوند.

---

# 16. PassengerRequest ↔ AuctionOffer

این اتصال اکنون در Model وجود دارد:

```python
AuctionOffer.passenger_request
```

به‌صورت:

```text
OneToOneField
```

است.

در `accept_auction()`:

```text
MATCHED PassengerRequest
        ↓
AuctionOffer
        ↓
PassengerRequest → ACCEPTED
```

این اتصال برای جلوگیری از گم‌شدن Lifecycle درخواست ضروری است.

---

# 17. Matching Algorithm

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

وزن پیش‌فرض:

```text
Origin      = 40%
Destination = 60%
```

حداقل Score:

```text
0.5
```

هر دو مقدار از Policy قابل تنظیم هستند.

`find_best_match()` پارامترهای Matching را یک‌بار برای هر Passenger Request از:

```text
get_matching_params()
```

می‌گیرد و همان پارامترها را به توابع Matching می‌دهد.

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

Admin endpointهای لیستی باید قرارداد Pagination استاندارد پروژه را رعایت کنند:

```json
{
    "page": 1,
    "page_size": 20
}
```

---

# 19. Trip

## وضعیت: COMPLETE ✅

Trip در پروژه پیاده‌سازی و Flow اصلی آن تست شده است.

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
↓
Fare / Settlement / Safety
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

Trip شامل:

```text
driver
auction
route_polyline
final_fare
status
started_at
ended_at
created_at
updated_at
```

`final_fare` **مبلغ کل سفر** (مجموع مبالغ مسافران فعال) و بر اساس **Toman** است؛ مبلغ هر مسافر در `TripPassenger.fare` است (بخش ۷۱.۳).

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

مهم‌ترین اتصال فعلی:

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

---

# 25. Trip Start

Driver:

```text
POST /api/trip/start/
```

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

هم‌زمان PassengerRequestهای واقعاً متصل به Passengerهای Trip نیز:

```text
ACCEPTED
   ↓
COMPLETED
```

می‌شوند.

این تغییر برای آزاد شدن Passenger جهت ایجاد Request جدید ضروری است.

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
Eligibility (Policy)
    ↓
ACTIVE
    ↓
Policy Check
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

PassengerRequest نیز در این حالت به `ACCEPTED` تغییر نمی‌کند.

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
PassengerRequest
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
PassengerRequest COMPLETED
   ↓
Intent COMPLETED
```

---

# 33. Settlement

## وضعیت: MVP COMPLETE ✅

Settlement و Payment پیاده‌سازی شده‌اند.

مسئول:

```text
Fare Calculation
Payment
Payment Status
Settlement
ZarinPal Integration
```

---

# 34. Fare Calculation

کرایه بر اساس:

```text
Trip Distance
×
Fare Per Kilometer
```

و سپس تخفیف Driver اعمال می‌شود.

فرمول:

```text
base_fare = distance_km × fare_per_km

final_fare =
    base_fare × (1 - discount_percent / 100)
```

`final_fare` هنگام ایجاد Trip ذخیره می‌شود.

بنابراین تغییر Policy در آینده باعث تغییر مبلغ سفر قبلی نمی‌شود.

---

# 35. Money Unit

واحد داخلی HAMSUO:

```text
Toman
```

است.

بنابراین:

```text
Trip.final_fare
Payment.amount
Settlement.amount
```

بر حسب Toman هستند.

فقط هنگام ارسال مبلغ به ZarinPal:

```text
Toman × 10 = Rial
```

انجام می‌شود.

---

# 36. Payment

Model:

```text
Payment
```

وضعیت‌ها:

```text
PENDING
PAID
FAILED
```

روش‌ها:

```text
WALLET
CARD
CASH
```

اطلاعات مهم:

```text
amount
method
status
paid_at
authority
ref_id
```

---

# 37. ZarinPal

Sandbox فعال است.

تنظیمات:

```text
ZARINPAL_MERCHANT_ID
ZARINPAL_SANDBOX=true
```

Flow:

```text
Trip
 ↓
Create Payment
 ↓
Amount Toman
 ↓
Convert to Rial
 ↓
ZarinPal Request
 ↓
Authority
 ↓
StartPay
 ↓
Callback
 ↓
Verify
 ↓
Payment PAID
 ↓
Settlement SETTLED
```

Sandbox Payment به‌صورت End-to-End تست شده و Verify موفق بوده است.

---

# 38. Payment API

API فعلی:

```text
POST /api/settlement/trips/<trip_id>/payment/
```

Body درخواستی Payment:

```text
method
```

و مبلغ از:

```text
trip.final_fare
```

گرفته می‌شود.

مبلغ نباید از Frontend به‌عنوان Source of Truth پذیرفته شود.

---

# 39. Settlement

`Settlement` رابطه OneToOne با Trip دارد.

Status:

```text
PENDING
SETTLED
REFUNDED
PARTIALLY_REFUNDED
```

Payment بعد از موفقیت به Settlement متصل می‌شود.

---

# 40. Safety

## وضعیت: MVP COMPLETE ✅

Safety MVP روی Trip موجود پیاده‌سازی شده است.

هدف فعلی:

```text
Trip
  ↓
Passenger
  ↓
امنیت سفر
  ↓
SOS
  ↓
Admin
  ↓
مشاهده اطلاعات سفر
  ↓
تماس با Passenger / Driver
```

---

# 41. Safety Models

مدل‌های موجود:

```text
LiveTrackingSession
SafetyAlert
SOSEvent
```

در MVP فعلی تمرکز اصلی روی:

```text
SOSEvent
```

است.

---

# 42. SOSEvent

برای Eventهای امنیتی که توسط کاربر فعال می‌شوند استفاده می‌شود.

Fields اصلی:

```text
trip
triggered_by_user
triggered_by_role
location
status
note
resolved_at
created_at
```

Triggered By:

```text
DRIVER
PASSENGER
```

Status:

```text
ACTIVE
ACKNOWLEDGED
RESOLVED
FALSE_ALARM
```

---

# 43. Safety Flow

Passenger در Trip:

```text
امنیت سفر
     ↓
POST /api/safety/sos/
     ↓
SOSEvent
     ↓
ACTIVE
     ↓
Admin
     ↓
مشاهده Trip
     ↓
مشاهده Passenger
     ↓
مشاهده Driver
     ↓
تماس تلفنی
     ↓
Resolve
```

---

# 44. Activate SOS

API:

```text
POST /api/safety/sos/
```

Body:

```json
{
    "trip_id": "UUID",
    "note": "لطفاً با من تماس بگیرید.",
    "location": {
        "type": "Point",
        "coordinates": [
            51.3890,
            35.6892
        ]
    }
}
```

`location` اختیاری است.

فرمت:

```text
[longitude, latitude]
```

است.

تبدیل GeoJSON به:

```text
django.contrib.gis.geos.Point
```

در Service انجام می‌شود.

---

# 45. Safety Service

توابع اصلی:

```text
activate_sos()
resolve_sos()
```

`activate_sos()`:

```text
Trip Lock
   ↓
Trip Status Validation
   ↓
Passenger Membership Validation
   ↓
Check Existing Active SOS
   ↓
Create SOSEvent
```

اگر Passenger برای همان Trip قبلاً SOS فعال داشته باشد، رکورد جدید ساخته نمی‌شود.

---

# 46. Safety Serializer

`SOSEventSerializer` اطلاعات موردنیاز Frontend/Admin را ارائه می‌دهد.

شامل اطلاعاتی مانند:

```text
id
trip
triggered_by_user
triggered_by_role
location
status
note
passenger_name
passenger_phone
driver_name
driver_phone
resolved_at
created_at
```

User model از:

```text
full_name
phone_number
```

استفاده می‌کند.

---

# 47. Safety Admin API

لیست Admin:

```text
POST /api/safety/admin/sos/list/
```

Body:

```json
{
    "page": 1,
    "page_size": 20
}
```

Response شامل:

```text
page
page_size
total
results
```

است.

Resolve:

```text
POST /api/safety/admin/sos/resolve/
```

Body:

```json
{
    "sos_id": "UUID"
}
```

تمام endpointهای لیستی Admin باید قرارداد Pagination زیر را رعایت کنند:

```json
{
    "page": 1,
    "page_size": 20
}
```

---

# 48. Trust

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

Policy اکنون از Rating استفاده می‌کند؛ بنابراین وقتی Trust پیاده شود، باید سازگاری آن با:

```text
get_min_driver_rating()
```

حفظ شود.

---

# 49. Anomaly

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

تشخیص خودکار مناطق یا ساعات شلوغ فعلاً پیاده نشده است.

---

# 50. Realtime

## وضعیت: COMPLETE ✅

Infrastructure:

```text
Django Channels (apps/realtime/)
Redis (Channel Layer)
WebSocket: ws://<host>/ws/realtime/?token=<JWT>
```

## 50.1 Group Membership

هر کاربر لاگین‌شده بر اساس نقشش، هنگام اتصال WebSocket، عضو یک Group می‌شود (`apps/realtime/consumers.py`):

```text
DRIVER    → driver_<user_id>
PASSENGER → passenger_<user_id>
ADMIN     → admin_safety
```

Auth با JWT (`rest_framework_simplejwt.AccessToken`) از روی Query String انجام می‌شود؛ توکن نامعتبر یا نبود Token باعث بسته شدن اتصال با کد `4001` می‌شود؛ نقش ناشناخته با کد `4003`.

## 50.2 notify_* — تنها نقطه ارسال Event

```text
apps.realtime.services:
    notify_driver(user_id, event_type, payload)
    notify_passenger(user_id, event_type, payload)
    notify_admins_safety(event_type, payload)
```

⚠️ **قانون مهم:** این توابع هرگز نباید یک عملیات Business را Fail کنند. اگر Redis در دسترس نباشد یا خطا بدهد، فقط Log می‌شود (`logger.exception`)، نه Exception. چون `notify_*` همیشه داخل `transaction.atomic` صدا زده می‌شود (مثلاً در `accept_auction`)، پرتاب Exception از اینجا می‌توانست کل Transaction اصلی را Rollback کند.

## 50.3 Eventهای فعلی

| Event Type | کجا فرستاده می‌شود | گیرنده |
|---|---|---|
| `auction.expired` | `expire_auction()`, `expire_due_auctions()` | Driver همان Intent |
| `offer.new` | `create_auction()` | همه Passengerهای PENDING با مسیر سازگار |
| `offer.gone` | `expire_auction()`, `expire_due_auctions()`, `accept_auction()` | Passengerهای PENDING/MATCHED مرتبط با آن Auction |
| `auction.accepted` | `accept_auction()` | Driver همان Auction |
| `trip.started` | `trip.services.start_trip()` | همه Passengerهای آن Trip |
| `trip.completed` | `trip.services.complete_trip()` | Driver + همه Passengerهای آن Trip |
| `sos.activated` | `safety.services.activate_sos()` | همه Adminهای آنلاین (`admin_safety`) |
| `sos.resolved` | `safety.services.resolve_sos()` | Passengerِ SOS‌زننده + همه Adminها |

`offer.new`/`offer.gone` دقیقاً همان افکت اسنپ/تپسی را می‌دهند: وقتی راننده جدیدی Auction می‌سازد، مسافرهای منتظر (PENDING) که مسیرشان سازگار است بلافاصله پیشنهاد جدید را در لیست خود می‌بینند، بدون Refresh یا Polling.

## 50.4 محدودیت شناخته‌شده

اگر کاربر آنلاین نباشد (WebSocket باز نداشته باشد)، پیام گم می‌شود — این لایه صرفاً برای وضعیت لحظه‌ای است، نه یک صف پیام تاریخی/دائمی. برای اعلان‌هایی که نباید گم شوند (رسید پرداخت و مشابه)، باید جدا یک مدل Notification نوشت — خارج از دامنه این فاز.

---

# 51. Celery

## وضعیت: COMPLETE ✅ (یک Task فعلی)

Broker: Redis. راه‌انداز: `hamsuo/celery.py` (لود شده در `hamsuo/__init__.py`).

## 51.1 Taskهای فعلی

```text
apps/auction/tasks.py:
    expire_due_auctions_task   → هر ۳۰ ثانیه (CELERY_BEAT_SCHEDULE)
```

فقط `auction` فعلاً Task دارد، چون تنها کاری در پروژه که واقعاً نیاز به زمان‌بندی دوره‌ای دارد همین است. `intent` / `matching` / `trip` همگی Event-Driven هستند (با API صدا زده می‌شوند)، نه Polling‌محور — نیازی به Task ندارند.

## 51.2 کارهای Background آینده (فعلاً پیاده نشده)

```text
Notifications (تاریخی/Persistent، جدا از Realtime لحظه‌ای)
Anomaly Detection
Async Processing سنگین (مثلاً محاسبات گزارش Admin)
```

## 51.3 اجرا

```bash
redis-server
celery -A hamsuo worker -l info
celery -A hamsuo beat -l info
```

جزئیات تست کامل در بخش ۷۱.

---

# 52. Policy

## وضعیت: COMPLETE ✅

Policy اکنون منبع اصلی Business Ruleهای قابل تنظیم است.

---

## 52.1 PolicySetting

کلیدهای فعلی:

```text
min_driver_rating
daily_auction_quota
default_auction_duration_minutes
min_trip_distance_meters
max_origin_distance_meters
max_destination_distance_meters
min_acceptable_score
origin_score_weight
destination_score_weight
fare_per_km
```

اگر رکورد فعال وجود نداشته باشد، مقدار پیش‌فرض `defaults.py` استفاده می‌شود.

---

## 52.2 TimeWindow

```text
rule_type
start_time
end_time
days_of_week
region_rule
is_active
```

قوانین:

```text
BLOCKED > ALLOWED
```

و از Midnight Crossing نیز پشتیبانی می‌شود.

مثال:

```text
22:00 → 02:00
```

---

## 52.3 RegionRule

```text
status:
    FREE
    LIMITED
    BLOCKED

max_discount_percent
boundary
is_active
```

Boundary فعلاً:

```text
GeoJSON
JSONField
```

است.

بررسی منطقه با Ray Casting در:

```text
apps/policy/geo.py
```

انجام می‌شود.

---

## 52.4 DiscountCap

سقف سراسری تخفیف.

اگر چند رکورد فعال باشد:

```text
minimum active cap
```

اعمال می‌شود.

---

## 52.5 Policy Services

توابع مهم:

```text
get_setting()
get_min_driver_rating()
get_daily_auction_quota()
get_default_auction_duration_minutes()
get_min_trip_distance_meters()
get_max_origin_distance_meters()
get_max_destination_distance_meters()
get_min_acceptable_score()
get_score_weights()
get_fare_per_km()
get_global_discount_cap()
get_matching_params()
check_auction_allowed()
```

---

# 53. Policy Admin

مدل‌های Policy از Django Admin قابل مدیریت هستند.

API مدیریتی نیز باید:

```text
IsAdmin
```

را enforce کند.

تمام APIهای لیستی Admin باید از Pagination قرارداد پروژه استفاده کنند:

```json
{
    "page": 1,
    "page_size": 20
}
```

در صورت تغییر APIهای Policy، ابتدا این فایل‌ها بررسی شوند:

```text
apps/policy/models.py
apps/policy/services.py
apps/policy/defaults.py
apps/policy/geo.py
apps/policy/admin.py
apps/policy/serializers.py
apps/policy/views.py
apps/policy/urls.py
```

---

# 54. How Apps Communicate

## Accounts → Intent

```text
accounts.User
      ↓
DriverIntent.driver
```

Eligibility:

```text
User.is_phone_verified
DriverProfile.rating
```

---

## Policy → Intent / Auction / Matching / Settlement

```text
apps.policy.services
      │
      ├──► intent
      ├──► auction
      ├──► matching
      └──► settlement
```

Policy نباید به این Domain Appها وابستگی معکوس ایجاد کند.

---

## Intent → Auction

```text
activate_intent()
      ↓
create_auction()
      ↓
check_auction_allowed()
```

---

## Auction → Matching

Matching Auction جدید نمی‌سازد.

```text
matching
   ↓
get_active_auctions()
```

---

## Matching → Auction

Matching فقط Match را پیدا می‌کند.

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

```text
accept_auction()
      ↓
AuctionOffer ACCEPTED
      ↓
PassengerRequest ACCEPTED
      ↓
create_trip_from_accepted_offer()
      ↓
Trip
```

---

## Trip → Intent

```text
complete_trip()
      ↓
complete_intent()
      ↓
Intent COMPLETED
```

---

## Trip → Settlement

```text
Trip
 ↓
final_fare
 ↓
Payment
 ↓
Settlement
```

---

## Trip → Safety

```text
Trip
 ↓
SOSEvent
 ↓
Admin
```

---

# 55. Dependency Flow

Dependency مفهومی:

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
      ┌────┼─────────────┐
      ▼    ▼             ▼
   safety settlement    trust
                            │
                            ▼
                         anomaly
```

Policy:

```text
policy
  ↓
intent
auction
matching
settlement
```

و Policy نباید به Domain Appهای مصرف‌کننده وابسته شود.

این دیاگرام Conceptual است؛ قبل از تغییر معماری، import dependency واقعی فایل‌ها بررسی شود.

---

# 56. Admin API Pagination Contract

تمام endpointهای **لیستی Admin** باید از این قرارداد استفاده کنند:

Request:

```json
{
    "page": 1,
    "page_size": 20
}
```

Response:

```json
{
    "page": 1,
    "page_size": 20,
    "total": 100,
    "results": []
}
```

قوانین:

```text
page >= 1
page_size >= 1
```

Pagination باید در Body باشد، نه Query Parameter.

---

# 57. Testing Status

تست‌های مهم انجام شده‌اند.

Intent:

```text
10 tests
10 passed
```

Policy:

```text
34 tests
34 passed
```

Policy coverage شامل:

```text
Geo
Polygon
MultiPolygon
Feature
Holes
PolicySetting
DiscountCap
TimeWindow
RegionRule
Midnight Crossing
Weekdays
seed_policy
```

Trip Flow نیز تست شده است:

```text
Accepted AuctionOffer
        ↓
Trip
        ↓
TripPassenger
        ↓
Auction CLOSED
```

PassengerRequest lifecycle نیز تست شده:

```text
MATCHED
   ↓
ACCEPTED
   ↓
Trip COMPLETED
   ↓
COMPLETED
   ↓
New Request Allowed
```

ZarinPal Sandbox نیز End-to-End تست شده:

```text
Request
 ↓
Payment
 ↓
Callback
 ↓
Verify
 ↓
Success
```

Safety:

```text
SOS creation
Location conversion
Serializer response
Admin listing
Resolve
```

باید در Test Suite تثبیت و پوشش داده شود اگر هنوز Testهای رسمی آن اضافه نشده‌اند.

---

# 58. Known Technical Debt

## 58.1 Auction closes after first Accept

فعلاً:

```text
Auction
   ↓
first Passenger Accept
   ↓
Auction CLOSED
```

در حالی که Trip و TripPassenger قابلیت چند Passenger دارند.

**به‌روزرسانی:** با درخواست صریح کاربر، حراج چندمسافره پیاده شد (بخش ۷۱). رفتار بالا فقط برای سفر تک‌مسافره برقرار است.

---

## 58.2 DailyQuota Policy Synchronization

`DailyQuota.max_auctions` هنگام ایجاد رکورد روزانه از Policy گرفته می‌شود.

تغییر Policy در وسط روز روی رکورد موجود همان روز اثر Real-time ندارد.

---

## 58.3 Region Boundary

`RegionRule.boundary` فعلاً:

```text
JSONField + GeoJSON
```

است.

در صورت افزایش تعداد Regionها یا نیاز به محاسبات GIS پیچیده‌تر، مهاجرت به:

```text
PostGIS PolygonField
```

قابل بررسی است.

---

## 58.4 Safety Tracking

`LiveTrackingSession` و بخشی از Safety Infrastructure وجود دارند، اما Live Tracking / WebSocket هنوز Feature کامل محصول نیست. **این دقیقاً همان چیزی است که فردا با Realtime شروع می‌شود.**

---

## 58.5 Trust

Rating فعلاً در DriverProfile وجود دارد، اما سیستم کامل Rating/Trust هنوز باید پیاده شود.

---

## 58.6 Anomaly

Anomaly Detection هنوز پیاده نشده است.

---

## 58.7 Realtime / Celery — ✅ حل شد

Channels/Redis و Celery Infrastructure وصل و تست شدند (بخش‌های ۵۰، ۵۱، ۷۱). این بند صرفاً برای تاریخچه نگه داشته شده.

**محدودیت باقی‌مانده:** لایه Realtime فقط لحظه‌ای است (بخش ۵۰.۴) — اگر کاربر آفلاین باشد، پیام گم می‌شود. برای Notification تاریخی/دائمی (که نباید گم شود) باید جدا یک مدل نوشت.

---

# 59. Intent Cancellation

## وضعیت: پیاده‌سازی شده

`cancel_intent()` Intent را از:

```text
PENDING
LOCKED
ACTIVE
```

به:

```text
CANCELLED
```

می‌برد.

نکته:

اگر Intent فعال باشد و Auction داشته باشد، هماهنگی کامل Auction Cancellation / Expiration و DailyQuota باید قبل از توسعه بیشتر این Flow بررسی شود.

این بخش نباید بدون بررسی دوباره‌ی:

```text
apps/intent/services.py
apps/auction/services.py
```

تغییر کند.

---

# 60. Frontend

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

ساختار:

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

Frontend باید از APIهای فعلی استفاده کند و نباید Business Logic Backend را دوباره پیاده‌سازی کند.

---

# 61. Frontend Integration Priorities

ترتیب پیشنهادی:

```text
1. Authentication
2. JWT
3. Axios API Client
4. Routing
5. Driver Flow
6. Passenger Flow
7. Auction
8. Matching
9. Trip
10. Payment
11. Safety
12. Admin Panel
```

---

# 62. Full End-to-End Flow

سناریوی کامل فعلی:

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
                  Eligibility
                       │
                       ▼
                    ACTIVE
                       │
                       ▼
              Policy Check
                       │
                       ▼
                    AUCTION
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
                         PassengerRequest
                           ACCEPTED
                              │
                              ▼
                             TRIP
                              │
                    ┌─────────┼─────────┐
                    ▼         ▼         ▼
                 SAFETY    PAYMENT    Trip
                              │
                              ▼
                         SETTLEMENT
                              │
                              ▼
                           ONGOING
                              │
                              ▼
                          COMPLETED
                              │
                    ┌─────────┼─────────┐
                    ▼         ▼         ▼
              Intent       Request    Trust
             COMPLETED    COMPLETED
```

---

# 63. Recommended Development Roadmap

```text
[x] Project Skeleton
[x] accounts
[x] Driver Rating
[x] Intent
[x] Auction
[x] Matching
[x] Trip
[x] PassengerRequest Lifecycle
[x] Policy Core
[x] Policy Admin
[x] Settlement
[x] Payment / ZarinPal
[x] Safety MVP
[x] Celery
[x] Realtime

[ ] Trust
[ ] Anomaly
[ ] Frontend Integration
[ ] Full E2E Test Suite
[ ] Production Hardening
```

---

# 64. Current Development Position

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
Policy
    ↓
Settlement
    ↓
Payment
    ↓
Safety MVP
    ↓
👉 CELERY + REALTIME
    ↓
FRONTEND
```

Backend Core و APIهای فعلی تکمیل شده‌اند.

از این مرحله به بعد، تغییر Backend فقط در صورت:

```text
Bug Fix
Missing Requirement
Frontend Integration Issue
Security Issue
Performance Issue
```

انجام شود — به‌جز Celery/Realtime که قدم برنامه‌ریزی‌شده‌ی بعدی است.

---

# 65. What The Next Agent Must Do

پروژه را از اول نساز.

ابتدا این README را بخوان.

سپس کد فعلی را بررسی کن.

اولویت فعلی:

```text
1. Celery (شروع با expire_due_auctions)
2. Realtime (Django Channels)
3. Frontend Integration
```

قبل از تغییر هر API:

```text
apps/<app>/models.py
apps/<app>/services.py
apps/<app>/serializers.py
apps/<app>/views.py
apps/<app>/urls.py
```

مرتبط با همان Feature را بررسی کن.

---

# 66. Important Rules for Future AI Agents

## DO

```text
Read this README
Inspect existing code
Preserve current architecture
Use Service Layer
Use Policy for Business Rules
Respect API contracts
Respect Admin Pagination
Test every change
Update README after meaningful changes
```

## DO NOT

```text
Restart implementation
Recreate existing Models
Rename Apps
Rename Services without reason
Move Business Logic randomly
Rewrite working Flows
Add unnecessary Hardcoded Business Rules
Break existing API contracts
Add IDs to URLs merely for convenience
Change Auction first-Accept behavior
```

---

# 67. Important Existing Decisions

این تصمیم‌ها نباید بدون درخواست صریح تغییر کنند:

### 1. Auction First Accept

```text
First Accept
    ↓
Auction CLOSED
```

فعلاً حفظ شود.

### 2. PassengerRequest Lifecycle

```text
MATCHED
 ↓
ACCEPTED
 ↓
COMPLETED
```

و بعد Passenger می‌تواند Request جدید بسازد.

### 3. Fare Snapshot

`Trip.final_fare` قیمت نهایی سفر را Snapshot می‌کند.

Policy بعدی نباید قیمت Trip قدیمی را تغییر دهد.

### 4. Money Unit

داخلی:

```text
Toman
```

ZarinPal:

```text
Rial
```

### 5. Policy

Business Ruleهای قابل تنظیم باید از:

```text
apps.policy
```

خوانده شوند.

### 6. Safety

Safety روی:

```text
Trip
```

سوار است و نباید Trip را برای پیاده‌سازی Safety بازنویسی کرد.

### 7. Admin Pagination

تمام Admin List APIها:

```json
{
    "page": 1,
    "page_size": 20
}
```

را در Body دریافت می‌کنند.

---

# 68. One-Line Project State

```text
HAMSUO currently has its core Backend flow implemented from Driver Intent → Auction → Matching → Passenger Accept/Reject → Trip → Completion, with Policy-driven business rules, PassengerRequest lifecycle management, Settlement and ZarinPal payment, and an MVP Safety/SOS layer; the next steps are Celery (starting with automatic auction expiration) and Realtime (Django Channels), followed by Frontend Integration and full E2E testing.
```

---

# 69. Handoff Summary

اگر Agent جدید فقط یک بخش از این README را بخواند، باید این را بداند:

```text
HAMSUO
=
Reverse Ride-Hailing Auction Layer

Current Backend:
COMPLETE CORE

Core Flow:
Driver Intent
→ Route Lock
→ Policy Eligibility
→ Auction
→ Matching
→ Passenger Accept/Reject
→ Trip
→ Payment/Settlement
→ Safety
→ Trip Completion
→ Intent Completion

Current Next Step:
Celery (auction expiration) → Realtime (Channels) → Frontend Integration

Do not:
- redesign working architecture
- recreate existing models
- move business logic out of services
- introduce unnecessary hardcoded rules
- break existing API contracts
- change first-Accept Auction behavior
- forget Admin Pagination
```

---

# 70. Final Note

این README باید همراه با **کد فعلی پروژه** به‌عنوان Source of Truth استفاده شود.

اگر README و کد با یکدیگر اختلاف داشتند:

```text
1. Inspect actual current code
2. Determine whether the README is stale
3. Preserve working behavior
4. Update README after verification
```

هر Agent جدید قبل از توسعه باید ابتدا:

```text
Understand
→ Inspect
→ Implement
→ Test
→ Verify
→ Document
```

را انجام دهد.


---

# 71. Shared Ride (حراج چندمسافره) و پرداخت مستقل مسافران

> این بخش جایگزین بندهای قدیمی‌تر درباره‌ی «Auction بعد از اولین Accept بسته می‌شود» (۵۸.۱ و ۶۷.۱) است. آن رفتار فقط وقتی هنوز برقرار است که سفر تک‌مسافره باشد.

## 71.1 وضعیت Auction چندمسافره

```text
اولین مسافر Accept می‌کند
   ↓
Trip (PENDING) + TripPassenger + Settlement مستقل مسافر
   ↓
Auction ACTIVE می‌ماند اگر: ظرفیت ≥ 2 و پنجره > 0 و تخفیف = سقف نهایی مجاز و سوییچ روشن
   ↓
additional_passengers_until = الان + additional_passenger_window_seconds
   ↓
هر مسافر جدید → تایمر دوباره از ابتدا (از Snapshot خود Auction)
   ↓
پر شدن ظرفیت / پایان تایمر / شروع سفر → Auction CLOSED
```

* **ظرفیت و مدت پنجره** در لحظه‌ی اولین پذیرش روی خود Auction ثبت می‌شود (`passenger_capacity`، `additional_passenger_window_seconds`). تغییر تنظیمات ادمین فقط روی حراج‌های بعدی اثر دارد.
* تایمر فقط در Backend است (`Auction.additional_passengers_until`)؛ فرانت با `server_time` شمارش معکوس می‌کند. رفرش چیزی را ریست نمی‌کند.
* Race Condition: `accept_auction` روی Auction (و سپس Trip) `select_for_update` می‌گیرد؛ پذیرش‌های هم‌زمان سریال می‌شوند و ظرفیت هرگز رد نمی‌شود. ترتیب قفل همیشه Auction → Trip است.
* بسته شدن بدون مسافر جدید: `close_due_additional_windows` (Celery Beat، هر ۳۰ ثانیه) Auction را CLOSED می‌کند؛ سفر همان‌طور که هست (تک‌مسافره) ادامه دارد. درستی پذیرش به Task وابسته نیست؛ `accept_auction` زمان را خودش بررسی می‌کند.
* تا وقتی منتظر همسفر هستیم `start_trip` و `pickup_passenger` خطا می‌دهند (راننده حرکت نمی‌کند).

## 71.2 تنظیمات مدیریتی (PolicySetting)

| کلید | معنی |
|---|---|
| `multi_passenger_enabled` | ۱ = روشن، ۰ = خاموش (نبود رکورد = روشن) |
| `max_passengers_per_trip` | ظرفیت (۱ = تک‌مسافره) |
| `additional_passenger_window_seconds` | مدت انتظار برای مسافر بعدی (ثانیه) |

اعتبارسنجی در `SETTING_SPECS` / `PolicySetting.clean()` (Backend). UI: پنل ادمین → سیاست‌ها → «حراج چندمسافره». `seed_policy` رکوردهای گمشده را می‌سازد.

## 71.3 مبلغ هر مسافر و مجموع سفر

* `TripPassenger.fare` = مبلغ قابل پرداخت همان مسافر (Snapshot، تومان). مبلغ پیشنهادی راننده بین مسافران **تقسیم نمی‌شود**.
* `Trip.final_fare` = **مبلغ کل سفر** = مجموع `fare` مسافران فعال (`recalculate_trip_total`). با هر ورود/خروج مسافر به‌روز می‌شود.
* برای سفرهای قدیمی که `fare` ندارند، `passenger_fare_of()` به `final_fare` برمی‌گردد (سفر تک‌مسافره).
* در API: برای **مسافر** `final_fare` = سهم خودش (مجموع دیگران را نمی‌بیند)؛ برای **راننده** `final_fare`/`total_fare` = مجموع سفر.

## 71.4 سوار کردن مرحله‌ای (برای ≥ ۲ مسافر)

* `trip.services.get_pickup_stops()` ترتیب را Nearest-Neighbor حساب می‌کند: از مبدأ راننده (`DriverIntent.origin_point`) به نزدیک‌ترین محل سوار شدن، سپس از آخرین مسافر سوارشده.
* `POST /api/trip/pickup/` با Body `{"passenger_id": "<uuid>"}`؛ فقط «توقف بعدی» پذیرفته می‌شود (پرش ممکن نیست)، کلیک تکراری Idempotent است.
* `start_trip` برای ≥ ۲ مسافر فقط بعد از سوار شدن همه مجاز است. سفر تک‌مسافره مثل قبل مستقیم شروع می‌شود.
* فیلدهای جدید `TripPassenger`: `pickup_order`، `picked_up_at`.

## 71.5 حریم خصوصی مقصد

* پاسخ `GET /api/trip/current/` برای مسافر فقط ردیف خود او را دارد؛ `stops`، `finance`، `total_fare` برای مسافر `null` است.
* محدوده‌ی پیاده شدن (`dropoff_zone`) فقط برای مسافر و فقط برای مقصد شخصی خودش است. شعاع = `max_destination_distance_meters` (همان تلورانس Matching مقصد)، نه عدد ساختگی.
* راننده به pickup/dropoff همه‌ی مسافران دسترسی دارد (برای مسیریابی).

## 71.6 پرداخت

* پرداخت آنلاین از لحظه‌ی **شروع سفر** (ONGOING) تا بعد از پایان (COMPLETED) برای هر مسافر مستقل است (`POST /api/settlement/trips/<trip_id>/payment/`). مبلغ همیشه از `TripPassenger.fare` خوانده می‌شود.
* `Settlement` هنگام پیوستن مسافر ساخته می‌شود (نه فقط پایان سفر)؛ پرداخت وسط سفر درست به تسویه‌ی همان مسافر وصل می‌شود.
* Callback درگاه: `settlement.services.process_gateway_callback` — Verify واقعی با مبلغ دیتابیس، قفل ردیف، Idempotent (Callback تکراری نه تراکنش می‌سازد نه اعلان می‌فرستد)، قید یکتایی «یک Payment پرداخت‌شده برای هر (trip, passenger)».
* اعلان `payment.paid` فقط پس از Commit و فقط از مسیر PENDING→PAID به راننده (Group `driver_<id>`) و پرداخت‌کننده می‌رود. لغو/ناموفق هیچ اعلانی ندارد.
* خلاصه‌ی مالی راننده: `trip_finance()` (در `finance` پاسخ Trip برای راننده). وضعیت مسافر: `passenger_payment_state()` (در `payment`).
* `GET /api/trip/last/`: آخرین سفر پایان‌یافته/لغوشده با وضعیت واقعی پرداخت و `rated` (منبع صفحه‌ی پایانی).
* امتیازدهی: `POST /api/trust/rate/` (`trip_id`, `rating` 1..5, `comment`). یک‌بار برای هر (سفر، مسافر). **`DriverProfile.rating` عمداً تغییر نمی‌کند** (فرمول میانگین هنوز تصمیم کسب‌وکاری نشده).

## 71.7 واحد پول

* داخل سیستم و API همه‌چیز **تومان** است. تنها تبدیل تومان→ریال `settlement.services.toman_to_rial()` است (هنگام ارتباط با ZarinPal).
* فرانت‌اند هیچ تبدیلی نمی‌کند؛ قالب‌بندی فقط با `frontend/src/utils/money.js` (`formatToman`) انجام می‌شود.

## 71.8 دو تایمر جدا

| تایمر | منبع | رویداد |
|---|---|---|
| انقضای حراج | `Auction.expires_at` (`expires_at` در API) | `AuctionTimer` (UI فوری‌تر وقتی راننده همسفر دارد) |
| انتظار همسفر | `Auction.additional_passengers_until` (`joining_until`) | `JoinInfo` / `CompanionLine` |

## 71.9 Eventهای Realtime اضافه‌شده

`trip.passenger_picked_up`، `payment.paid`، (و از قبل) `auction.joining_updated`، `trip.passenger_joined`، `trip.passenger_left`، `trip.joining_closed`.

## 71.10 Migrationها

پوشه‌های `migrations/` در `.gitignore` هستند. بعد از pull این‌ها را اجرا کنید:

```bash
python manage.py makemigrations auction trip policy
python manage.py migrate
python manage.py seed_policy
```

فیلدهای جدید: `Auction.additional_passenger_window_seconds`، `TripPassenger.fare / pickup_order / picked_up_at`، و کلید جدید `multi_passenger_enabled` در `PolicySetting.key` choices.

## 71.11 محدودیت‌های شناخته‌شده

* موقعیت لحظه‌ای راننده در Backend ذخیره نمی‌شود؛ «نزدیک‌ترین مسافر» از مبدأ Intent و بعد از آخرین محل سوار شدن حساب می‌شود.
* پرداخت نقدی در Backend ثبت نمی‌شود (دکمه‌ی «پرداخت نقدی به راننده» فقط راهنمای UI است؛ راننده آن را «پرداخت‌نشده» می‌بیند).
* Notification دائمی نداریم؛ اگر راننده هنگام پرداخت آفلاین باشد، اعلان لحظه‌ای را از دست می‌دهد، ولی `finance` در اولین Poll بعدی درست است.
* بازپرداخت (Refund) برای مسافری که بعد از پرداخت از سفر خارج می‌شود پیاده نشده؛ چون پرداخت فقط از شروع سفر ممکن است و لغو مسافر فقط قبل از شروع.
