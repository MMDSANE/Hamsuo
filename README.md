# HAMSUO | همسو — وضعیت فنی فعلی پروژه

> این سند مرجع ادامه توسعه پروژه برای AI Agent بعدی است.
> ساختار، نام Appها و تصمیمات معماری ثابت هستند و نباید بدون درخواست صریح کاربر تغییر کنند.
>
> مهم:
> این README باید همیشه با وضعیت واقعی کد هماهنگ باشد.
> قبل از تغییر معماری یا نام‌گذاری، ابتدا این سند و کد فعلی بررسی شود.

---

# مفهوم محصول

HAMSUO یک Reverse Ride-Hailing Auction Layer است.

جریان اصلی محصول:

```text
Driver Intent
      ↓
Route Lock
      ↓
Driver sets fixed discount
      ↓
Auction
      ↓
Passenger Matching
      ↓
Passenger Accept / Reject
      ↓
Trip
````

### قانون مهم Auction

Auction در HAMSUO به معنی چانه‌زنی یا پیشنهاد قیمت توسط Passenger نیست.

راننده خودش درصد تخفیف را تعیین می‌کند.

مثلاً:

```text
Driver:
20% discount
```

Passenger فقط می‌تواند:

```text
Accept
یا
Reject
```

بنابراین:

```text
Driver → تعیین تخفیف
Passenger → قبول / رد
```

---

# وضعیت کلی پروژه

```text
accounts   ✅
intent     ✅
auction    ✅
matching   ✅
trip       ⏳
safety     ⏳
trust      ⏳
settlement ⏳
anomaly    ⏳
policy     🟡 زیرساخت اولیه استفاده شده
realtime   ⏳
Celery     ⏳
frontend   ⏳
```

تا اینجا هسته اصلی:

```text
Driver
  ↓
Intent
  ↓
Lock
  ↓
Auction
  ↓
Matching
  ↓
Passenger Accept / Reject
```

پیاده‌سازی و APIهای اصلی آن تست شده‌اند.

---

# `accounts` ✅

مسئول:

```text
Authentication
Users
Roles
Profiles
Driver Application
OTP
Admin
```

Roleها:

```text
DRIVER
PASSENGER
ADMIN
```

Permissions موجود:

```text
IsDriver
IsPassenger
IsAdmin
IsDriverOrPassenger
```

## DriverProfile

اطلاعات راننده در `DriverProfile` نگهداری می‌شود.

از جمله:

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

### Driver Rating

امتیاز راننده از `0.00` تا `5.00` است:

```python
rating = models.DecimalField(
    max_digits=3,
    decimal_places=2,
    default=0.00,
)
```

قانون فعلی HAMSUO:

```text
rating >= 4.00
        ↓
Driver می‌تواند این نوع سفر را ثبت کند
```

و:

```text
rating < 4.00
        ↓
Driver اجازه فعال کردن Intent را ندارد
```

در حال حاضر مقدار Rating در `DriverProfile` نگهداری می‌شود.

محاسبه و به‌روزرسانی واقعی Rating در آینده توسط اپ `trust` انجام خواهد شد.

---

# `intent` ✅

مسئول:

```text
Driver Intent
Route Lock
Eligibility
فعال‌سازی Intent
```

Models:

```text
DriverIntent
LockedDestination
```

State Machine:

```text
PENDING
   ↓
LOCKED
   ↓
ACTIVE
   ↓
COMPLETED
```

## Intent Flow

راننده:

```text
origin
destination
discount_percent
duration_minutes
```

را مشخص می‌کند.

سپس:

```text
Create Intent
      ↓
PENDING
      ↓
Lock Destination
      ↓
LOCKED
      ↓
Eligibility Check
      ↓
ACTIVE
```

بعد از ACTIVE شدن:

```text
DriverIntent
      ↓
Auction
```

ساخته می‌شود.

## Eligibility فعلی

برای فعال شدن Intent، موارد زیر بررسی می‌شوند:

```text
1. Intent باید LOCKED باشد
2. شماره تلفن Driver باید تأیید شده باشد
3. Driver Rating باید >= 4.00 باشد
```

همچنین در زمان ایجاد Intent:

```text
حداقل فاصله مبدأ تا مقصد = 500 متر
```

و هر Driver در هر لحظه فقط یک Intent فعال می‌تواند داشته باشد.

## Intent Services

فایل:

```text
apps/intent/services.py
```

توابع اصلی:

```text
create_driver_intent()
lock_destination()
check_eligibility()
activate_intent()
complete_intent()
get_active_intent_for_driver()
```

Business Logic در Service Layer قرار دارد.

---

# `auction` ✅

مسئول:

```text
ساخت فرصت سفر
مدیریت تخفیف راننده
مدیریت وضعیت Auction
مدیریت تصمیم Passenger
Daily Quota
```

## Models

```text
Auction
AuctionOffer
DailyQuota
```

### Auction

رابطه:

```text
DriverIntent 1 ─── 1 Auction
```

Status:

```text
PENDING
ACTIVE
EXPIRED
CLOSED
```

اطلاعات مهم:

```text
discount_percent
activated_at
expires_at
status
```

### AuctionOffer

AuctionOffer نشان‌دهنده تصمیم Passenger نسبت به Auction است.

Statusهای فعلی:

```text
ACCEPTED
REJECTED
```

رابطه:

```text
Auction 1 ─── N AuctionOffer
```

هر Passenger برای یک Auction فقط یک تصمیم می‌تواند ثبت کند:

```text
Accept
یا
Reject
```

### نکته مهم

Passenger قیمت جدید پیشنهاد نمی‌دهد.

AuctionOffer به معنی:

```text
Passenger Decision
```

است، نه Price Negotiation.

### DailyQuota

برای محدود کردن تعداد Auctionهای روزانه Driver استفاده می‌شود.

مقدار فعلی:

```text
DEFAULT_DAILY_QUOTA = 3
```

---

# Auction Services ✅

فایل:

```text
apps/auction/services.py
```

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

### نکته مهم

`get_active_auctions()` هنوز لازم است.

اما فقط به‌عنوان Service داخلی برای Matching استفاده می‌شود.

Endpoint عمومی:

```text
GET /api/auction/active/
```

در جریان اصلی محصول ضروری نیست و باید حذف شود.

## Auction Constants

فعلاً:

```text
MAX_DISCOUNT_PERCENT = 30
DEFAULT_AUCTION_DURATION_MINUTES = 10
DEFAULT_DAILY_QUOTA = 3
```

این مقادیر در آینده باید با تکمیل `policy` از Hardcode خارج شوند.

---

# Auction API

Endpointهای اصلی:

```text
POST /api/auction/accept/
POST /api/auction/reject/
POST /api/auction/admin/list/
```

### Passenger

```text
POST /api/auction/accept/
POST /api/auction/reject/
```

Passenger فقط تصمیم می‌گیرد:

```text
Accept
Reject
```

### Admin

```text
POST /api/auction/admin/list/
```

---

# `matching` ✅

مسئول:

```text
Passenger Request
Route Matching
Distance Calculation
Compatibility Score
پیدا کردن بهترین Auction
```

Model:

```text
PassengerRequest
```

## Matching Flow

Passenger:

```text
origin
destination
```

را ارسال می‌کند.

سپس:

```text
PassengerRequest
      ↓
Matching
      ↓
Active Auctions
      ↓
Route Compatibility
      ↓
Distance Calculation
      ↓
Compatibility Score
      ↓
Best Match
```

## Matching

Matching برای پیدا کردن سفر مناسب از:

```python
get_active_auctions()
```

استفاده می‌کند.

سپس:

```python
auction.driver_intent
```

را بررسی می‌کند.

و مسیر Passenger را با مسیر Driver مقایسه می‌کند.

## Compatibility Score

فعلاً:

```text
Origin compatibility      → 40%
Destination compatibility → 60%
```

محاسبه می‌شود.

حداقل Score قابل قبول:

```text
MIN_ACCEPTABLE_SCORE = 0.5
```

## نکته مهم معماری Matching

Matching فقط مسئول پیدا کردن Match است.

تصمیم نهایی Passenger متعلق به Auction Service است.

یعنی:

```text
Matching
   ↓
پیدا کردن Auction مناسب
   ↓
Passenger
   ↓
Accept / Reject
   ↓
Auction Service
```

توابع قدیمی:

```text
accept_match()
reject_match()
```

دیگر بخشی از Flow اصلی نیستند و نباید دوباره به Matching برگردند.

---

# Public Matching API

```text
POST /api/matching/request/
POST /api/matching/cancel/
```

Passenger:

```text
POST /api/matching/request/
```

درخواست Matching ایجاد می‌کند.

---

# Admin Matching API

```text
POST /api/matching/admin/list/
POST /api/matching/admin/accepted/
```

این بخش فعلاً برای مشاهده و مدیریت داده‌های Matching استفاده می‌شود.

بعد از ساخت کامل `trip` بخشی از این منطق ممکن است به Trip منتقل یا ساده‌سازی شود.

---

# جریان فعلی کامل

```text
                    ACCOUNTS
                       │
              ┌────────┴────────┐
              ↓                 ↓
           DRIVER            PASSENGER
              │                 │
              ↓                 ↓
           INTENT        Passenger Request
              │                 │
              ↓                 │
          LOCK DESTINATION      │
              │                 │
              ↓                 │
        Eligibility             │
        ├─ Phone verified       │
        └─ Rating >= 4          │
              │                 │
              ↓                 │
            AUCTION ←──── MATCHING
              │
              ↓
       Passenger sees
       suitable Auction
              │
        ┌─────┴─────┐
        ↓           ↓
      ACCEPT       REJECT
        │           │
        ↓           ↓
    Auction      Auction
     CLOSED       remains
                  ACTIVE
```

---

# Driver Rating در Flow

قانون Rating الان بخشی از Eligibility است:

```text
Driver
  ↓
Create Intent
  ↓
Lock Destination
  ↓
Check Eligibility
  ↓
Rating >= 4 ?
  ├── NO  → Reject
  │
  └── YES
        ↓
      ACTIVE
        ↓
      Auction
```

بعداً:

```text
Trip
  ↓
Passenger Rating
  ↓
Trust
  ↓
DriverProfile.rating
  ↓
Future Intent Eligibility
```

---

# `trip` ⏳ NEXT PHASE

این اپ هنوز پیاده‌سازی نشده و مرحله بعدی پروژه است.

هدف:

```text
Accepted Auction
      ↓
Trip
      ↓
Driver + Passenger
      ↓
Trip Started
      ↓
Trip In Progress
      ↓
Trip Completed
```

Trip باید به موجودیت‌های مرتبط مثل:

```text
Driver
Passenger
DriverIntent
Auction
```

متصل شود.

پس از Complete شدن Trip:

```text
Trip
 ↓
complete_intent()
```

نیز باید انجام شود.

---

# `safety` ⏳

بعد از ساخت Trip:

```text
Live Location
SOS
Safety Alerts
Trip Tracking
```

در این App قرار می‌گیرند.

---

# `trust` ⏳

مسئول:

```text
Driver Rating
Passenger Rating
Trust Score
```

Rating فعلی Driver در:

```text
DriverProfile.rating
```

ذخیره می‌شود.

اما منطق محاسبه و Update آن باید در `trust` پیاده‌سازی شود.

---

# `settlement` ⏳

بعد از Trip:

```text
Trip Completed
      ↓
Fare / Discount Calculation
      ↓
Settlement
```

مدیریت مالی و تسویه در این App قرار خواهد گرفت.

---

# `anomaly` ⏳

برای تشخیص رفتارهای غیرعادی:

```text
User Behavior
Trip Behavior
Auction Behavior
Matching Behavior
      ↓
Anomaly Detection
```

---

# `policy` 🟡

هدف:

خارج کردن Business Rules از Hardcode.

قوانین فعلی که بعداً باید به Policy منتقل شوند:

```text
MIN_TRIP_DISTANCE_METERS = 500
MIN_DRIVER_RATING = 4
MAX_DISCOUNT_PERCENT = 30
DEFAULT_AUCTION_DURATION = 10
DEFAULT_DAILY_QUOTA = 3
```

همچنین:

```text
TimeWindow
RegionRule
DiscountCap
```

در این App قرار می‌گیرند.

---

# `realtime` ⏳

زیرساخت:

```text
Django Channels
Redis
WebSocket
```

برای قابلیت‌هایی مثل:

```text
Live Trip Location
Trip Status
Safety Events
Auction Updates
```

استفاده خواهد شد.

---

# Celery ⏳

برای کارهای Background مثل:

```text
Auction Expiration
Notifications
Periodic Checks
Anomaly Detection
Async Processing
```

استفاده خواهد شد.

---

# Admin

مدل‌های مهم فعلی:

```text
User
DriverProfile
PassengerProfile
DriverApplication
Auction
AuctionOffer
DailyQuota
PassengerRequest
DriverIntent
LockedDestination
```

---

# Testing Status

تا این مرحله APIهای اصلی:

```text
Intent
Auction
Matching
```

به‌صورت دستی تست شده‌اند و Flow فعلی سالم بوده است.

تست قبلی Service مربوط به Intent:

```text
10 tests
10 passed
```

---

# آخرین تغییرات انجام‌شده

## Driver Rating

به `DriverProfile` اضافه شده:

```python
rating = models.DecimalField(
    max_digits=3,
    decimal_places=2,
    default=0.00,
)
```

محدوده منطقی:

```text
0.00 → 5.00
```

در:

```text
apps/intent/services.py
```

قانون زیر به Eligibility اضافه شده:

```python
MIN_DRIVER_RATING = 4.00
```

و:

```python
if intent.driver.driver_profile.rating < MIN_DRIVER_RATING:
    raise EligibilityError(
        "امتیاز راننده برای ثبت این نوع سفر کافی نیست. "
        "حداقل امتیاز موردنیاز 4 از 5 است."
    )
```

بنابراین:

```text
3.99 → رد
4.00 → قبول
4.50 → قبول
5.00 → قبول
```

---

# وضعیت نهایی فعلی

```text
[x] Project Skeleton
[x] accounts
[x] Driver Rating field
[x] Driver Rating Eligibility
[x] intent
[x] auction
[x] matching
[ ] trip
[ ] realtime
[ ] Celery
[ ] safety
[ ] trust
[ ] settlement
[ ] anomaly
[ ] policy completion
[ ] frontend integration
```

---

# 🔴 NEXT STEP

مرحله بعدی پروژه:

```text
TRIP
```

هدف:

```text
Auction Accepted
      ↓
Create Trip
      ↓
Driver + Passenger
      ↓
Trip Lifecycle
      ↓
Trip Completed
      ↓
Intent Completed
```

قبل از شروع Trip باید:

```text
Auction
   ↓
Passenger Accept
   ↓
Accepted AuctionOffer
   ↓
Trip
```

را به‌صورت دقیق طراحی و پیاده‌سازی کنیم.

---

# قوانین مهم برای AI Agent بعدی

1. ساختار Appها را تغییر نده.
2. نام Appها را تغییر نده.
3. `core` و `realtime` زیرساخت هستند و Domain App نیستند.
4. Business Logic در Service Layer قرار بگیرد.
5. View نباید Business Logic اصلی داشته باشد.
6. Passenger قیمت پیشنهاد نمی‌دهد.
7. Driver تخفیف را تعیین می‌کند.
8. Passenger فقط Accept / Reject می‌کند.
9. Matching فقط Match پیدا می‌کند.
10. Accept / Reject مربوط به Auction Service است.
11. `get_active_auctions()` یک Service داخلی است و برای Matching لازم است.
12. Endpoint عمومی `GET /api/auction/active/` در Flow اصلی لازم نیست.
13. Driver با Rating کمتر از `4.00` نباید بتواند این نوع Intent را فعال کند.
14. Rating در آینده توسط `trust` محاسبه و به‌روزرسانی می‌شود.
15. قوانین Hardcode فعلی در آینده باید به `policy` منتقل شوند.
16. قبل از تغییر معماری، ابتدا کد فعلی و این README بررسی شود.
17. تغییرات بزرگ مرحله‌به‌مرحله انجام شوند و بعد از هر مرحله تست شوند.

---

# Product Flow نهایی مورد انتظار

```text
                    ┌─────────────┐
                    │   ACCOUNTS  │
                    └──────┬──────┘
                           │
             ┌─────────────┴─────────────┐
             ↓                           ↓
          DRIVER                      PASSENGER
             │                           │
             ↓                           ↓
          INTENT                  PASSENGER REQUEST
             │                           │
             ↓                           │
       ROUTE LOCK                       │
             │                           │
             ↓                           │
        ELIGIBILITY                      │
        ├─ Verified                      │
        └─ Rating >= 4                   │
             │                           │
             ↓                           │
          AUCTION ←──────────────── MATCHING
             │
             ↓
       Passenger sees
       suitable trip
             │
        ┌────┴────┐
        ↓         ↓
      ACCEPT     REJECT
        │
        ↓
       TRIP
        │
   ┌────┼─────┐
   ↓    ↓     ↓
SAFETY TRUST SETTLEMENT
        │
        ↓
      COMPLETE
        │
        ↓
     ANOMALY
```

---

# Current Development Position

```text
                    YOU ARE HERE
                         ↓
Accounts → Intent → Auction → Matching → [TRIP]
                                           ↑
                                      NEXT PHASE
```

````

برای Push هم همین commit مناسب است:

```bash
git add .
git commit -m "feat: add driver rating eligibility rule"
git push
````
