# HAMSUO | همسو — وضعیت فنی فعلی پروژه

> این سند مرجع ادامه توسعه پروژه برای AI Agent بعدی است.
> ساختار، نام Appها و تصمیمات معماری ثابت هستند و نباید بدون درخواست صریح کاربر تغییر کنند.

---

## مفهوم محصول

HAMSUO یک Reverse Ride-Hailing Auction Layer است:

```text
Driver Intent
      ↓
Route Lock
      ↓
Auction
      ↓
Passenger Matching
      ↓
Auction Offer
      ↓
Driver Accept
      ↓
Trip
```

راننده ابتدا مقصد خود را Lock می‌کند، سپس یک Auction با تخفیف و مدت اعتبار مشخص ایجاد می‌شود. مسافرانی که مسیرشان با مسیر راننده هم‌خوانی دارد، می‌توانند وارد Auction شوند.

---

# وضعیت فعلی پروژه

## `accounts` ✅ کامل

Authentication، JWT، OTP، Password Login، Roleها، Profileها، Driver Application و Admin API کامل شده‌اند.

Permissions موجود:

```text
IsDriver
IsPassenger
IsAdmin
IsDriverOrPassenger
```

---

## `intent` ✅ کامل، ولی نیازمند Refactor

مدل‌های اصلی:

```text
DriverIntent
LockedDestination
```

State Machine:

```text
PENDING → LOCKED → ACTIVE → COMPLETED
```

API فعلی Intent کار می‌کند.

### تغییر باقی‌مانده

`activate_intent()` باید بعد از ACTIVE شدن Intent، یک Auction ایجاد کند.

همچنین `discount_percent` و `duration_minutes` باید از ورودی Driver گرفته شده و به:

```python
auction.services.create_auction()
```

ارسال شوند.

---

# `matching` 🔶 کامل، ولی نیازمند Refactor

مدل:

```text
PassengerRequest
```

منطق فعلی Matching شامل:

```text
route_overlap()
compatibility_score()
create_passenger_request()
find_best_match()
accept_match()
reject_match()
cancel_request()
```

### تغییر مهم

`find_best_match()` در نسخه فعلی مستقیماً روی:

```python
DriverIntent.objects.filter(status=ACTIVE)
```

کار می‌کند.

این باید تغییر کند به:

```python
from apps.auction.services import get_active_auctions
```

و Matching باید روی Auctionهای ACTIVE کار کند.

مسیر:

```text
Auction
   ↓
auction.driver_intent
   ↓
route_overlap()
   ↓
compatibility_score()
```

بعد از پیدا شدن بهترین Match باید:

```python
create_offer(
    auction,
    passenger,
    compatibility_score
)
```

نیز صدا زده شود تا `AuctionOffer` ساخته شود.

---

# `auction` 🔶 در حال تکمیل

## Models ✅

مدل‌های ساخته‌شده:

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

### AuctionOffer

رابطه:

```text
Auction 1 ─── N AuctionOffer
```

Status:

```text
PENDING
ACCEPTED
REJECTED
CANCELLED
```

هر Passenger فقط یک Offer برای هر Auction می‌تواند داشته باشد.

### DailyQuota

برای محدود کردن تعداد Auctionهای روزانه هر Driver استفاده می‌شود.

---

## Services ✅

`apps/auction/services.py` کامل شده است.

توابع:

```text
_get_or_create_daily_quota()
check_and_consume_daily_quota()
create_auction()
expire_auction()
expire_due_auctions()
create_offer()
accept_offer()
reject_offer()
cancel_offer()
get_active_auctions()
```

منطق Business در Service Layer قرار دارد و Viewها نباید این منطق را پیاده‌سازی کنند.

ثابت‌های فعلی:

```text
MAX_DISCOUNT_PERCENT = 30
DEFAULT_AUCTION_DURATION_MINUTES = 10
DEFAULT_DAILY_QUOTA = 3
```

این‌ها موقت هستند و در فاز `policy` باید از Hardcode خارج شوند.

---

## Serializers ✅

فایل:

```text
apps/auction/serializers.py
```

شامل:

```text
AuctionSerializer
AdminAuctionSerializer
AuctionOfferSerializer
```

---

## Views ✅

فایل:

```text
apps/auction/views.py
```

Endpointهای پیاده‌سازی‌شده:

```text
POST /api/auction/offer/
POST /api/auction/offer/accept/
POST /api/auction/offer/reject/
POST /api/auction/offer/cancel/
GET  /api/auction/active/
POST /api/auction/admin/list/
```

### Passenger

```text
POST /api/auction/offer/
GET  /api/auction/active/
POST /api/auction/offer/cancel/
```

### Driver

```text
POST /api/auction/offer/accept/
POST /api/auction/offer/reject/
```

### Admin

```text
POST /api/auction/admin/list/
```

Admin pagination:

```json
{
    "page": 1,
    "page_size": 20
}
```

Response:

```json
{
    "count": 100,
    "page": 1,
    "page_size": 20,
    "results": []
}
```

---

## URLs ✅

فایل:

```text
apps/auction/urls.py
```

و باید در:

```text
backend/Hamsuo/urls.py
```

این include وجود داشته باشد:

```python
path("api/auction/", include("apps.auction.urls")),
```

---

## Admin ✅

فایل:

```text
apps/auction/admin.py
```

مدل‌های ثبت‌شده در Django Admin:

```text
Auction
AuctionOffer
DailyQuota
```

دارای:

```text
list_display
list_filter
search_fields
ordering
```

---

# وضعیت Migration

بعد از قرار دادن Models باید اجرا شود:

```bash
python manage.py makemigrations auction
python manage.py migrate
```

سپس:

```bash
python manage.py check
```

و در صورت وجود Test:

```bash
python manage.py test
```

---

# جریان جدید سیستم

جریان قدیمی:

```text
Driver
  ↓
POST /api/intent/create/
  ↓
DriverIntent ACTIVE
  ↓
Matching مستقیم روی DriverIntent
  ↓
PassengerRequest MATCHED
```

این جریان باید حذف شود.

جریان جدید:

```text
Driver
  ↓
POST /api/intent/create/
  ↓
DriverIntent ACTIVE
  ↓
create_auction()
  ↓
Auction ACTIVE
  ↓
Passenger Request
  ↓
find_best_match()
  ↓
Active Auction
  ↓
auction.driver_intent
  ↓
Route Matching
  ↓
compatibility_score
  ↓
create_offer()
  ↓
AuctionOffer PENDING
  ↓
Driver Accept
  ↓
AuctionOffer ACCEPTED
  ↓
Other Offers REJECTED
  ↓
Auction CLOSED
  ↓
Trip
```

---

# 🔴 NEXT STEPS — دقیقاً از اینجا ادامه بده

## Step 1 — Migration / Check

ابتدا مطمئن شو:

```text
models.py
services.py
serializers.py
views.py
urls.py
admin.py
```

در `apps/auction` قرار دارند.

سپس:

```bash
python manage.py makemigrations auction
python manage.py migrate
python manage.py check
```

---

## Step 2 — Refactor Matching

فایل:

```text
apps/matching/services.py
```

تابع:

```python
find_best_match()
```

باید تغییر کند.

به‌جای:

```python
DriverIntent.objects.filter(status=DriverIntent.Status.ACTIVE)
```

استفاده شود از:

```python
get_active_auctions()
```

و برای هر Auction:

```python
intent = auction.driver_intent
```

بعد از پیدا شدن بهترین Match:

```python
create_offer(
    auction,
    passenger,
    compatibility_score
)
```

باید اجرا شود.

---

## Step 3 — Refactor Intent

فایل‌های:

```text
apps/intent/services.py
apps/intent/serializers.py
apps/intent/views.py
```

باید تغییر کنند.

`activate_intent()` پس از فعال شدن Intent باید:

```python
create_auction(
    driver_intent=intent,
    discount_percent=...,
    duration_minutes=...,
)
```

را اجرا کند.

Driver باید بتواند:

```text
discount_percent
duration_minutes
```

را هنگام ایجاد Intent مشخص کند.

---

## Step 4 — E2E Test

جریان کامل باید تست شود:

```text
Create Intent
    ↓
Lock Destination
    ↓
Activate Intent
    ↓
Auction Created
    ↓
Auction ACTIVE
    ↓
Passenger Request
    ↓
Matching
    ↓
AuctionOffer Created
    ↓
Driver Accepts Offer
    ↓
Offer ACCEPTED
    ↓
Other Offers REJECTED
    ↓
Auction CLOSED
```

---

# بعد از Auction

پس از تکمیل Refactor و E2E:

```text
trip
↓
realtime
↓
Celery
↓
safety
↓
trust
↓
settlement
↓
anomaly
↓
policy
↓
frontend integration
```

---

# وضعیت نهایی فعلی

```text
[x] Project Skeleton
[x] accounts
[x] intent
[🔶] matching — Refactor باقی‌مانده
[🔶] auction — Models + Services + Serializers + Views + URLs + Admin
[ ] auction migration / E2E verification
[ ] trip
[ ] realtime
[ ] Celery
[ ] safety
[ ] trust
[ ] settlement
[ ] anomaly
[ ] policy
[ ] Frontend Integration
```

## مهم‌ترین کار بعدی

```text
apps/matching/services.py
        ↓
find_best_match()
        ↓
تغییر از DriverIntent به Active Auction
        ↓
create_offer()
```

بعد از آن:

```text
apps/intent/
        ↓
activate_intent()
        ↓
create_auction()
```

و سپس E2E کامل Auction.
