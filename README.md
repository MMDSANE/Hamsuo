<div align="center">

# 🚗 HAMSUO | همسو

### Reverse Ride-Hailing Auction Layer

**از مسیر خالی راننده تا فرصت سفر امن برای مسافر**


[![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge\&logo=python\&logoColor=white)](https://python.org)
[![Django](https://img.shields.io/badge/Django-5.2-092E20?style=for-the-badge\&logo=django\&logoColor=white)](https://djangoproject.com)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-PostGIS-336791?style=for-the-badge\&logo=postgresql\&logoColor=white)](https://postgis.net)
[![Redis](https://img.shields.io/badge/Redis-Channels-DC382D?style=for-the-badge\&logo=redis\&logoColor=white)](https://redis.io)
[![React](https://img.shields.io/badge/React-Vite-61DAFB?style=for-the-badge\&logo=react\&logoColor=black)](https://react.dev)
[![Status](https://img.shields.io/badge/Status-Architecture%20%26%20Skeleton-yellow?style=for-the-badge)]()

</div>

---

## 📖 فهرست

* [معرفی محصول](#-معرفی-محصول)
* [استک فناوری نهایی](#️-استک-فناوری-نهایی)
* [ساختار کلی پروژه](#-ساختار-کلی-پروژه)
* [ساختار Backend](#-ساختار-backend)
* [ساختار Frontend](#-ساختار-frontend)
* [معماری Django Apps](#-معماری-django-apps)
* [جریان اصلی سیستم](#-جریان-داده-اصلی-core-flow)
* [لایه Real-time](#-لایه-real-time)
* [Redis](#-نقش-redis)
* [Celery Tasks](#-celery-tasks-کلیدی)
* [مدل داده](#️-مدل-داده)
* [نقشه راه](#️-نقشه-راه-پیادهسازی)
* [اصول پیاده‌سازی](#-اصول-مهم-برای-فاز-کدنویسی)
* [وضعیت فعلی پروژه](#-وضعیت-فعلی-پروژه)

---

## 💡 معرفی محصول

> اگر راننده‌ای در هر صورت قرار است مسیری را طی کند، چرا بخشی از ظرفیت خالی همان مسیر به مسافرانی که در همان جهت حرکت دارند عرضه نشود؟

**همسو** مدل کلاسیک تاکسی اینترنتی را معکوس می‌کند:

```diff
- مدل سنتی: Passenger Request → Driver Matching
+ مدل همسو: Driver Intent → Route Lock → Passenger Matching
```

راننده ابتدا مقصد و مسیر موردنظر خود را ثبت می‌کند. سیستم مقصد را قفل کرده و پس از بررسی شرایط، مسیر را به‌صورت یک فرصت سفر با تخفیف کنترل‌شده در اختیار مسافران واجد شرایط قرار می‌دهد.

مسافرانی که مقصد و مسیرشان با مسیر راننده سازگاری دارد، می‌توانند این فرصت را انتخاب کنند.

تمام این فرآیند در کنار یک لایه امنیت، Trust، ردیابی زنده و تشخیص انحراف مسیر انجام می‌شود.




نکته مهم: این سند مرجع اصلی پروژه HAMSUO است. ساختار فعلی پروژه دقیقاً مطابق همین سند است. قبل از هر تغییری، ساختار و تصمیم‌های معماری آن را حفظ کن و از ایجاد معماری متفاوت یا تغییر نام‌ها خودداری کن. پروژه تا بخش Project Skeleton ساخته شده و باید از وضعیت فعلی ادامه داده شود.
---

# 🛠️ استک فناوری نهایی

| لایه              | تکنولوژی                  | کاربرد                                   |
| ----------------- | ------------------------- | ---------------------------------------- |
| Backend           | **Django 5.2**            | Backend اصلی، ORM، Admin، Business Logic |
| API               | **Django REST Framework** | REST API                                 |
| Authentication    | **SimpleJWT**             | JWT Authentication                       |
| Database          | **PostgreSQL + PostGIS**  | داده‌های اصلی و Geospatial Queries       |
| Real-time         | **Django Channels**       | WebSocket و ارتباط زنده                  |
| Cache / Realtime  | **Redis**                 | Cache، Channel Layer، GEO و Broker       |
| Async Tasks       | **Celery**                | پردازش‌های background                    |
| Task Scheduling   | **Celery Beat**           | اجرای دوره‌ای Taskها                     |
| Filtering         | **django-filter**         | فیلتر APIها                              |
| API Documentation | **drf-spectacular**       | OpenAPI / Swagger                        |
| CORS              | **django-cors-headers**   | اتصال Frontend به Backend                |
| Frontend          | **React + Vite**          | Web Application                          |
| HTTP Client       | **Axios**                 | ارتباط Frontend با API                   |
| Routing           | **React Router**          | Routing سمت Frontend                     |
| Maps              | **Mapbox / نشان**         | نقشه و مسیر                              |
| Server            | **Gunicorn**              | اجرای Django در Production               |
| Web Server        | **Nginx**                 | Reverse Proxy / Static Files             |

---

# 🏗️ ساختار کلی پروژه

ساختار فعلی پروژه به این شکل است:

```text
Hamsuo/
│
├── backend/
│   │
│   ├── Hamsuo/
│   │   ├── __init__.py
│   │   ├── settings.py
│   │   ├── urls.py
│   │   ├── asgi.py
│   │   └── wsgi.py
│   │
│   ├── apps/
│   │   ├── __init__.py
│   │   │
│   │   ├── accounts/
│   │   ├── intent/
│   │   ├── matching/
│   │   ├── auction/
│   │   ├── trip/
│   │   ├── safety/
│   │   ├── trust/
│   │   ├── settlement/
│   │   ├── anomaly/
│   │   └── policy/
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── exceptions.py
│   │   ├── permissions.py
│   │   └── utils.py
│   │
│   ├── realtime/
│   │   ├── __init__.py
│   │   ├── routing.py
│   │   └── consumers.py
│   │
│   ├── manage.py
│   └── requirements.txt
│
└── frontend/
    │
    ├── src/
    │   ├── components/
    │   │   ├── common/
    │   │   ├── auth/
    │   │   ├── map/
    │   │   ├── auction/
    │   │   ├── trip/
    │   │   └── safety/
    │   │
    │   ├── pages/
    │   │   ├── auth/
    │   │   ├── driver/
    │   │   └── passenger/
    │   │
    │   ├── layouts/
    │   │
    │   ├── services/
    │   │   ├── api/
    │   │   │   └── client.js
    │   │   └── auth/
    │   │       └── authService.js
    │   │
    │   ├── hooks/
    │   │   └── useAuth.js
    │   │
    │   ├── utils/
    │   │   └── constants.js
    │   │
    │   └── App.jsx
    │
    ├── package.json
    ├── vite.config.js
    └── ...
```

> `Hamsuo/` هسته Django project است و **Django App نیست**.
>
> `core/` و `realtime/` نیز Infrastructure Packages هستند و Domain App محسوب نمی‌شوند.

---

# 🐍 ساختار Backend

## Django Project

```text
backend/
└── Hamsuo/
    ├── settings.py
    ├── urls.py
    ├── asgi.py
    └── wsgi.py
```

### `settings.py`

وظایف اصلی:

* Django Configuration
* Database
* REST Framework
* JWT
* CORS
* Channels
* Redis
* Celery
* Cache
* Static Files
* Security
* Environment Variables

---

# 📦 Django Apps

هر بخش Domain یک App مستقل دارد.

## `accounts`

```text
accounts/
├── migrations/
├── __init__.py
├── admin.py
├── apps.py
├── models.py
├── serializers.py
├── services.py
├── authentication/
│   ├── __init__.py
│   ├── password.py
│   ├── otp.py
│   └── jwt.py
├── permissions.py
├── urls.py
├── views.py
└── tests/
    ├── __init__.py
    ├── test_models.py
    ├── test_services.py
    ├── test_authentication.py
    └── test_views.py
```

مسئول:

* User Management
* Driver Profile
* Passenger Profile
* Admin Profile
* Password Authentication
* OTP Authentication
* JWT Authentication
* Role-based Permissions
* User Profile Management

### Authentication

HAMSUO از دو روش Authentication پشتیبانی می‌کند:

```text
Password Login
       │
       ▼
PasswordAuthentication
       │
       ▼
JWT
```

و:

```text
OTP Request
     │
     ▼
SMS.ir
     │
     ▼
OTP Verification
     │
     ▼
JWT
```

### Authentication Components

```text
authentication/
├── password.py
├── otp.py
└── jwt.py
```

### OTP

OTPها:

* به‌صورت Hash در Database ذخیره می‌شوند.
* دارای Expiration Time هستند.
* دارای محدودیت تعداد تلاش هستند.
* فقط یک‌بار قابل استفاده هستند.
* دارای Request Cooldown هستند.

ارتباط با Provider پیامک در لایه مستقل قرار دارد:

```text
backend/
└── services/
    └── sms/
        └── sms_service.py
```

Provider فعلی:

```text
SMS.ir
```

### Profile API

کاربر احراز هویت‌شده می‌تواند پروفایل خود را دریافت و ویرایش کند:

```text
GET   /api/accounts/me/
PATCH /api/accounts/me/
```

اطلاعات حساس و Role توسط کاربر قابل تغییر نیستند.

### Role Permissions

Roleهای اصلی:

```text
DRIVER
PASSENGER
ADMIN
```

Permissionهای Role-based در:

```text
accounts/permissions.py
```

مدیریت می‌شوند.
```text

مسئول:

* User
* Authentication
* Driver Profile
* Passenger Profile
* Role Management

---

## `intent`

```text
intent/
├── models.py
├── serializers.py
├── views.py
├── urls.py
├── services.py
├── tasks.py
└── admin.py
```

مسئول:

* ثبت Intent راننده
* Origin
* Destination
* Lock کردن مقصد
* وضعیت Intent

مدل‌های اصلی:

```text
DriverIntent
LockedDestination
```

---

## `matching`

```text
matching/
├── models.py
├── serializers.py
├── views.py
├── urls.py
├── services.py
├── tasks.py
└── admin.py
```

مسئول:

* Route Compatibility
* Route Overlap
* Compatibility Score
* فیلتر اولیه جغرافیایی
* محاسبه سازگاری مسیر

توابع اصلی:

```text
compatibility_score()
route_overlap()
```

> منطق Matching باید در Service Layer قرار بگیرد، نه داخل View یا Model.

---

## `auction`

```text
auction/
├── models.py
├── serializers.py
├── views.py
├── urls.py
├── services.py
├── tasks.py
└── admin.py
```

مسئول:

* Auction
* Discount
* Daily Quota
* Time Window
* Region Rules
* فعال/منقضی شدن حراج

مدل‌های اصلی:

```text
Auction
AuctionOffer
DailyQuota
```

---

## `trip`

```text
trip/
├── models.py
├── serializers.py
├── views.py
├── urls.py
├── services.py
├── tasks.py
└── admin.py
```

مسئول:

* ایجاد Trip
* Passenger Assignment
* Trip State
* Route
* پایان سفر

مدل‌های اصلی:

```text
Trip
TripPassenger
```

---

## `safety`

```text
safety/
├── models.py
├── serializers.py
├── views.py
├── urls.py
├── services.py
├── tasks.py
├── consumers.py
└── admin.py
```

مسئول:

* Live Tracking
* GPS Ping
* SOS
* Safety Alerts
* Route Deviation

مدل‌های اصلی:

```text
LiveTrackingSession
SafetyAlert
SOSEvent
```

---

## `trust`

```text
trust/
├── models.py
├── serializers.py
├── views.py
├── urls.py
├── services.py
├── tasks.py
└── admin.py
```

مسئول:

* Trust Score
* Driver Rating
* Eligibility

مدل‌های اصلی:

```text
TrustScore
DriverRating
```

---

## `settlement`

```text
settlement/
├── models.py
├── serializers.py
├── views.py
├── urls.py
├── services.py
├── tasks.py
└── admin.py
```

مسئول:

* Payment
* Settlement
* Refund
* Escrow Logic

مدل‌های اصلی:

```text
Payment
RefundPolicy
Settlement
```

---

## `anomaly`

```text
anomaly/
├── models.py
├── serializers.py
├── views.py
├── urls.py
├── services.py
├── tasks.py
└── admin.py
```

مسئول:

* تشخیص رفتار غیرعادی
* Route Deviation
* Fake Intent Detection
* Anomaly Patterns

توابع اصلی:

```text
detect_route_deviation()
detect_fake_intent()
detect_anomaly_patterns()
```

---

## `policy`

```text
policy/
├── models.py
├── serializers.py
├── views.py
├── urls.py
├── services.py
├── tasks.py
└── admin.py
```

مسئول:

* Time Windows
* Region Rules
* Discount Limits
* Daily Quotas
* Business Rules

مدل‌های اصلی:

```text
TimeWindow
RegionRule
DiscountCap
```

> Policy نباید به‌صورت Hardcode در Business Logic قرار بگیرد. پارامترهای قابل تنظیم باید در Database نگهداری شوند.

---

# 🧱 Core

`core/` یک Domain App نیست.

```text
core/
├── __init__.py
├── exceptions.py
├── permissions.py
└── utils.py
```

مسئول:

* Shared Exceptions
* Shared Permissions
* Utility Functions
* Common Backend Logic

---

# ⚡ Realtime

`realtime/` نیز Domain App نیست.

```text
realtime/
├── __init__.py
├── routing.py
└── consumers.py
```

مسئول:

* Channels Routing
* WebSocket Consumers مشترک
* ارتباطات Real-time

Consumerهای اصلی سیستم:

```text
LocationConsumer
AuctionConsumer
SafetyConsumer
```

---

# 🎨 Frontend

Frontend با:

```text
React + Vite
```

ساخته شده است.

## ساختار

```text
frontend/
└── src/
    │
    ├── components/
    │   ├── common/
    │   ├── auth/
    │   ├── map/
    │   ├── auction/
    │   ├── trip/
    │   └── safety/
    │
    ├── pages/
    │   ├── auth/
    │   ├── driver/
    │   └── passenger/
    │
    ├── layouts/
    │
    ├── services/
    │   ├── api/
    │   │   └── client.js
    │   └── auth/
    │       └── authService.js
    │
    ├── hooks/
    │   └── useAuth.js
    │
    ├── utils/
    │   └── constants.js
    │
    └── App.jsx
```

### Components

کامپوننت‌های مشترک:

```text
components/common/
```

احراز هویت:

```text
components/auth/
```

نقشه:

```text
components/map/
```

Auction:

```text
components/auction/
```

Trip:

```text
components/trip/
```

Safety:

```text
components/safety/
```

### Pages

صفحات Authentication:

```text
pages/auth/
```

صفحات Driver:

```text
pages/driver/
```

صفحات Passenger:

```text
pages/passenger/
```

### Services

ارتباط با Backend:

```text
services/api/client.js
```

مدیریت Authentication:

```text
services/auth/authService.js
```

### Hooks

```text
hooks/useAuth.js
```

برای مدیریت وضعیت Authentication در Frontend.

---

# 🔐 Authentication

HAMSUO از JWT برای Authentication API استفاده می‌کند.

کاربر می‌تواند از دو روش وارد سیستم شود:

```text
                ┌── Password Login ──┐
                │                    │
User ───────────┤                    ├──> JWT
                │                    │
                └──── OTP Login ─────┘
```

### Password Authentication

```text
Phone Number + Password
          ↓
PasswordAuthentication
          ↓
User Validation
          ↓
JWT Access + Refresh
```

### OTP Authentication

```text
Phone Number
     ↓
Generate OTP
     ↓
Hash OTP
     ↓
Store OTPCode
     ↓
SMS.ir
     ↓
User submits OTP
     ↓
Verify Hash / Expiration / Attempts
     ↓
Mark Phone Verified
     ↓
JWT Access + Refresh
```

### JWT

Token شامل اطلاعات اصلی زیر است:

```text
user_id
phone_number
role
```

و شامل:

```text
Access Token
Refresh Token
```

Authentication در APIها با:

```text
Authorization: Bearer <access_token>
```

انجام می‌شود.


---

# 🔄 جریان داده اصلی

```mermaid
sequenceDiagram
    participant D as 🚗 Driver
    participant S as ⚙️ Hamsuo
    participant P as 🧍 Passenger

    D->>S: ثبت Driver Intent
    S->>S: Lock Destination
    S->>S: Eligibility Check
    S->>S: Activate Auction
    S-->>P: Broadcast Active Auction
    P->>S: مشاهده Auction
    P->>S: انتخاب Auction
    S->>S: Compatibility Score
    S->>S: Create Trip
    S->>S: Start Live Tracking

    loop طول سفر
        D->>S: GPS Ping
        S->>S: Route Deviation Check
        S-->>P: Safety Notification
    end

    S->>S: End Trip
    S->>S: Settlement
    S->>S: Refund Calculation
```

---

# ⚡ لایه Real-time

## `LocationConsumer`

مسئول:

* دریافت GPS Ping
* ذخیره آخرین موقعیت
* Broadcast موقعیت به Trip Group
* بررسی اولیه Route Deviation

---

## `AuctionConsumer`

مسئول:

* Broadcast حراج‌های فعال
* نمایش فرصت‌های نزدیک به Passenger
* به‌روزرسانی لحظه‌ای Auction

---

## `SafetyConsumer`

مسئول:

* Safety Notifications
* SOS
* هشدارهای امنیتی
* وضعیت Live Tracking

---

# 🔴 Redis

Redis در معماری Hamsuo چند نقش دارد:

```text
┌─────────────────────────────────────────┐
│                  Redis                  │
├─────────────────────────────────────────┤
│ 1. Django Channels Channel Layer       │
│ 2. Driver Live Location / GEO Cache    │
│ 3. Celery Broker                        │
│ 4. Auction TTL                          │
│ 5. Cache                                │
└─────────────────────────────────────────┘
```

برای پیدا کردن رانندگان نزدیک:

```text
GEOADD
GEOSEARCH
```

به‌عنوان فیلتر اولیه استفاده می‌شوند.

سپس محاسبات دقیق‌تر جغرافیایی با:

```text
PostGIS
```

انجام می‌شود.

---

# ⏱️ Celery Tasks

| Task                      | Trigger    | وظیفه               |
| ------------------------- | ---------- | ------------------- |
| `check_route_deviation`   | حین سفر    | بررسی انحراف مسیر   |
| `send_safety_checkin`     | هر ۵ دقیقه | Safety Check        |
| `expire_auctions`         | هر دقیقه   | منقضی کردن Auction  |
| `reset_daily_quota`       | نیمه‌شب    | Reset سهمیه         |
| `calculate_refund`        | پایان سفر  | محاسبه Refund       |
| `detect_anomaly_patterns` | دوره‌ای    | تشخیص رفتار غیرعادی |

---

# 🗄️ مدل داده

## User

```text
User
├── DriverProfile
├── PassengerProfile
└── AdminProfile
```

User دارای Roleهای زیر است:

```text
driver
passenger
admin
```

اطلاعات اصلی:

```text
phone_number
first_name
last_name
birth_date
gender
is_phone_verified
is_active
is_staff
```

### OTPCode

```text
OTPCode
├── phone_number
├── code_hash
├── expires_at
├── attempts
├── is_used
└── created_at
```

کد OTP به‌صورت Plain Text در Database ذخیره نمی‌شود.


---

## DriverIntent

```text
DriverIntent
├── driver → FK(User)
├── origin_point → PointField
├── destination_point → PointField
├── locked_at
└── status
```

Status:

```text
pending
locked
active
completed
```

---

## Auction

```text
Auction
├── driver_intent → FK
├── discount_percent
├── time_window → FK
├── region_rule → FK
└── status
```

---

## Trip

```text
Trip
├── auction → FK(nullable)
├── driver
├── passenger(s)
├── route_polyline → LineStringField
└── status
```

Auction برای سفرهایی که از سیستم Auction استفاده نمی‌کنند می‌تواند `null` باشد.

---

## LiveTrackingSession

```text
LiveTrackingSession
├── trip → FK
├── last_ping_at
└── deviation_flags → JSON
```

---

## TrustScore

```text
TrustScore
├── user → FK
├── score
└── history
```

---

## Settlement

```text
Settlement
├── trip → FK
├── amount
├── refund_amount
└── status
```

---

# 🔒 اصول امنیتی و Business Logic

### Locked Destination

پس از Lock شدن مقصد:

```text
DriverIntent.destination
```

نباید به‌صورت عادی قابل تغییر باشد.

این محدودیت باید در سطح:

```text
Application Layer
+
Database Layer
```

در نظر گرفته شود.

---

### Compatibility Score

منطق:

```text
compatibility_score()
```

باید در Service Layer قرار داشته باشد.

نه:

```text
View
```

و نه:

```text
Model
```

تا در آینده امکان ارتقا به الگوریتم‌های پیشرفته‌تر یا ML وجود داشته باشد.

---

### Policy

پارامترهایی مانند:

```text
Maximum Discount
Allowed Time Window
Region Rules
Daily Quota
```

نباید Hardcode شوند.

این پارامترها باید از:

```text
policy
```

خوانده شوند.

---

# 🗺️ نقشه راه پیاده‌سازی

```mermaid
graph LR
    A[فاز ۰<br/>Project Skeleton]
    --> B[فاز ۱<br/>Intent & Lock]

    B --> C[فاز ۲<br/>Matching Engine]

    C --> D[فاز ۳<br/>Auction]

    D --> E[فاز ۴<br/>Real-time]

    E --> F[فاز ۵<br/>Safety]

    F --> G[فاز ۶<br/>Settlement & Trust]

    G --> H[فاز ۷<br/>Policy Dashboard]

    H --> I[فاز ۸<br/>Final Demo]
```

| فاز | عنوان              | توضیح                                          |
| :-: | ------------------ | ---------------------------------------------- |
|  ۰  | Project Skeleton   | ساختار Django + Apps + Core + Realtime + React |
|  ۱  | Intent & Lock      | ثبت Intent و قفل مقصد                          |
|  ۲  | Matching Engine    | Route Compatibility                            |
|  ۳  | Auction            | ایجاد و نمایش Auction                          |
|  ۴  | Real-time          | Channels + WebSocket                           |
|  ۵  | Safety             | GPS + SOS + Route Deviation                    |
|  ۶  | Settlement & Trust | Payment + Refund + Trust                       |
|  ۷  | Policy Dashboard   | مدیریت Policy                                  |
|  ۸  | Final Demo         | اجرای کامل End-to-End                          |

---

# 🚀 اولویت پیاده‌سازی

هسته اصلی تمایز Hamsuo این زنجیره است:

```text
Driver Intent
      ↓
Destination Lock
      ↓
Eligibility
      ↓
Auction
      ↓
Passenger Matching
      ↓
Compatibility Score
      ↓
Trip
```

بنابراین در فاز اولیه تمرکز روی این بخش‌هاست:

```text
accounts
   ↓
intent
   ↓
matching
   ↓
auction
   ↓
trip
```

سپس:

```text
realtime
   ↓
safety
   ↓
trust
   ↓
settlement
   ↓
anomaly
   ↓
policy dashboard
```

---

````markdown
# 📌 وضعیت فعلی پروژه

## Backend

### انجام شده

* [x] Django Project
* [x] Project Package با نام `Hamsuo`
* [x] `settings.py`
* [x] `urls.py`
* [x] `asgi.py`
* [x] `wsgi.py`
* [x] `apps/`
* [x] `accounts`
* [x] `intent`
* [x] `matching`
* [x] `auction`
* [x] `trip`
* [x] `safety`
* [x] `trust`
* [x] `settlement`
* [x] `anomaly`
* [x] `policy`
* [x] `core`
* [x] `realtime`
* [x] فایل‌های پایه Domain Apps

### زیرساخت تعریف‌شده

* [x] Django REST Framework
* [x] JWT
* [x] django-filter
* [x] CORS
* [x] Channels
* [x] Redis Configuration
* [x] Celery Configuration
* [x] Django Redis Cache
* [x] PostgreSQL Configuration

### System Prerequisites

موارد زیر باید روی سیستم توسعه‌دهنده نصب و آماده باشند:

* [x] Python 3.13
* [x] PostgreSQL
* [x] GDAL
* [x] GEOS
* [x] PostGIS
* [x] Redis
* [x] Node.js / npm

### Domain Models پیاده‌سازی‌شده

#### `accounts`
* [x] `User`
* [x] `DriverProfile`
* [x] `PassengerProfile`
* [x] `AdminProfile`
* [x] `Password Authentication`
* [x] `OTP Authentication`
* [x] `JWT Authentication`
* [x] `Role Permissions`
* [x] `Profile API`

#### `intent`
* [x] `DriverIntent`
* [x] `LockedDestination`

#### `matching`
* [x] Domain Structure
* [ ] Models — فعلاً نیاز نیست
* [ ] `compatibility_score()`
* [ ] `route_overlap()`

#### `auction`
* [x] `Auction`
* [x] `AuctionOffer`
* [x] `DailyQuota`

#### `trip`
* [x] `Trip`
* [x] `TripPassenger`

#### `safety`
* [x] `LiveTrackingSession`
* [x] `SafetyAlert`
* [x] `SOSEvent`

#### `trust`
* [x] `TrustScore`
* [x] `DriverRating`

#### `settlement`
* [x] `Payment`
* [x] `RefundPolicy`
* [x] `Settlement`

#### `anomaly`
* [x] Domain Structure
* [ ] Models — فعلاً نیاز نیست
* [ ] Anomaly Detection Logic

#### `policy`
* [x] `TimeWindow`
* [x] `RegionRule`
* [x] `DiscountCap`

### وضعیت فعلی

```text
Project Skeleton        ✅
Domain Models           ✅
Accounts                ✅
Authentication          ✅
Profile API             ✅
Intent & Lock           ⏳ NEXT
````

تمام Domain Modelهای موردنیاز معماری فعلی پیاده‌سازی شده‌اند.

`matching` و `anomaly` فعلاً بدون Model باقی می‌مانند و منطق آن‌ها در Service Layer پیاده‌سازی خواهد شد.

### هنوز باید پیاده‌سازی شود

* [ ] Intent & Lock Services
* [ ] Intent REST API
* [ ] Matching Engine
* [ ] Auction Logic
* [ ] Auction REST API
* [ ] Channels Consumers
* [ ] Celery Tasks
* [ ] Safety Layer
* [ ] Settlement Logic
* [ ] Trust System
* [ ] Policy System
* [ ] Anomaly Detection
* [ ] Frontend Integration

---

# 🎨 Frontend

### انجام شده

* [x] React
* [x] Vite
* [x] Axios
* [x] React Router
* [x] Components Structure
* [x] Pages Structure
* [x] Layouts Structure
* [x] Services Structure
* [x] Hooks Structure
* [x] Utils Structure
* [x] API Client Structure
* [x] Authentication Service Structure
* [x] Basic Routing

### ساختار فعلی

```text
src/
├── components/
│   ├── common/
│   ├── auth/
│   ├── map/
│   ├── auction/
│   ├── trip/
│   └── safety/
│
├── pages/
│   ├── auth/
│   ├── driver/
│   └── passenger/
│
├── layouts/
│
├── services/
│   ├── api/
│   │   └── client.js
│   └── auth/
│       └── authService.js
│
├── hooks/
│   └── useAuth.js
│
├── utils/
│   └── constants.js
│
└── App.jsx
```

### هنوز باید پیاده‌سازی شود

* [ ] Authentication UI
* [ ] Driver Dashboard
* [ ] Passenger Dashboard
* [ ] Map UI
* [ ] Driver Intent UI
* [ ] Auction UI
* [ ] Trip UI
* [ ] Live Tracking UI
* [ ] Safety UI
* [ ] API Integration
* [ ] WebSocket Integration

---

# 🧭 Architecture Principle

Hamsuo از ابتدا باید به‌صورت **Domain-Oriented Architecture** توسعه داده شود.

هر Domain مسئول منطق خودش است:

```text
accounts       → Identity
intent         → Driver Intent
matching       → Route Compatibility
auction        → Auction
trip           → Trip Lifecycle
safety         → Safety
trust          → Trust
settlement     → Financial Settlement
anomaly        → Anomaly Detection
policy         → Business Rules
```

و زیرساخت‌های مشترک:

```text
core           → Shared Backend Infrastructure
realtime       → WebSocket / Channels Infrastructure
Hamsuo         → Django Project Configuration
```

این تفکیک باعث می‌شود Business Logic سیستم به‌مرور قابل توسعه، تست و جایگزینی باشد.

---

<div align="center">

## 🚗 HAMSUO

### Driver Intent → Route Lock → Passenger Matching

**از مسیر خالی تا سفر امن**

</div>
