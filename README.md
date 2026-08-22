<div align="center">

# 🚗 HAMSUO | همسو

### Reverse Ride-Hailing Auction Layer

**از مسیر خالی راننده تا فرصت سفر امن برای مسافر**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Django](https://img.shields.io/badge/Django-5.x-092E20?style=for-the-badge&logo=django&logoColor=white)](https://djangoproject.com)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-PostGIS-336791?style=for-the-badge&logo=postgresql&logoColor=white)](https://postgis.net)
[![Redis](https://img.shields.io/badge/Redis-Channels-DC382D?style=for-the-badge&logo=redis&logoColor=white)](https://redis.io)
[![Status](https://img.shields.io/badge/Status-Architecture%20Design-yellow?style=for-the-badge)]()

</div>

---

## 📖 فهرست

- [معرفی محصول](#-معرفی-محصول)
- [استک فناوری](#️-استک-فناوری-نهایی)
- [معماری پروژه](#-ساختار-پروژه-django-apps)
- [جریان اصلی سیستم](#-جریان-داده-اصلی-core-flow)
- [لایه Real-time](#-لایه-real-time)
- [Celery Tasks](#-celery-tasks-کلیدی)
- [مدل داده](#️-مدل-داده)
- [نقشه راه](#️-نقشه-راه-پیاده‌سازی)
- [نکات پیاده‌سازی](#-نکات-مهم-برای-فاز-کدنویسی)

---

## 💡 معرفی محصول

> اگر راننده‌ای در هر صورت قرار است مسیری را طی کند، چرا بخشی از ظرفیت خالی همان مسیر به مسافرانی که در همان جهت حرکت دارند عرضه نشود؟

**همسو** مدل کلاسیک تاکسی‌اینترنتی را معکوس می‌کند:

```diff
- مدل سنتی:  Passenger Request  →  Driver Matching
+ مدل همسو:  Driver Intent  →  Route Lock  →  Passenger Matching
```

راننده مقصد خود را **قفل** می‌کند، مسیرش با تخفیف کنترل‌شده وارد یک لایه حراج می‌شود، و مسافرانی که مقصدشان با آن مسیر همخوانی دارد می‌توانند آن را انتخاب کنند — همه‌چیز تحت پوشش کامل یک لایه امنیت و ردیابی زنده.

---

## 🛠️ استک فناوری نهایی

| لایه | تکنولوژی | دلیل انتخاب |
|---|---|---|
| 🐍 Backend | **Django** | ORM قوی، Admin رایگان، GeoDjango بومی، سرعت توسعه بالا برای تیم کوچک |
| 🗺️ دیتابیس | **PostgreSQL + PostGIS** | تنها گزینه‌ی جدی برای geospatial queries (فاصله، هم‌پوشانی مسیر) |
| ⚡ Real-time | **Django Channels + Redis** | WebSocket برای ردیابی زنده GPS، آپدیت حراج، نوتیفیکیشن |
| 🔄 Async Tasks | **Celery + Redis Broker** | چک انحراف مسیر، expire حراج، نوتیفیکیشن دوره‌ای، Refund |
| 💾 Cache / Channel Layer | **Redis** | موقعیت لحظه‌ای رانندگان، session حراج، pub/sub |
| 🔌 API | **Django REST Framework** | آماده برای اتصال به اپ موبایل native در آینده |
| 🎨 فرانت دمو/ادمین | **React** | داشبورد Policy + نمایش نقشه زنده |
| 📍 نقشه | **Mapbox / نشان** | ترسیم مسیر، نمایش راننده‌های فعال |
| 🔐 Auth | **Django + DRF Token/JWT** | برای اپ راننده/مسافر در فازهای بعدی |

> **تصمیم معماری:** فاز اول (دمو/پایلوت) کاملاً روی وب اجرا می‌شود. اپ native (Flutter/React Native) تنها زمانی وارد می‌شود که نیاز واقعی به background GPS tracking در فاز production پیدا شود.

---

## 🏗️ ساختار پروژه (Django Apps)

هر بخش از سند محصول، یک app مستقل با مرز مشخص:

```
hamsuo/
├── config/                     # settings, urls, asgi/wsgi
│
├── apps/
│   ├── accounts/                # 👤 کاربران، احراز هویت، پروفایل راننده/مسافر
│   │
│   ├── intent/                  # 🎯 ثبت و قفل مقصد راننده
│   │   └── models: DriverIntent, LockedDestination
│   │
│   ├── matching/                 # 🧩 Route Compatibility Engine
│   │   └── services: compatibility_score(), route_overlap()
│   │
│   ├── auction/                  # 🔨 حراج، فقس تخفیف، سهمیه، policy زمانی/منطقه‌ای
│   │   └── models: Auction, AuctionOffer, DailyQuota
│   │
│   ├── trip/                     # 🚕 سفر مشترک/معمولی، رزرو، وضعیت سفر
│   │   └── models: Trip, TripPassenger
│   │
│   ├── safety/                   # 🛡️ ردیابی زنده، SOS، نوتیفیکیشن ۵دقیقه‌ای
│   │   ├── models: LiveTrackingSession, SafetyAlert, SOSEvent
│   │   └── consumers: LocationConsumer (Channels)
│   │
│   ├── trust/                    # ⭐ امتیاز راننده/مسافر، Eligibility
│   │   └── models: TrustScore, DriverRating
│   │
│   ├── settlement/                # 💳 پرداخت، Escrow، Refund پلکانی
│   │   └── models: Payment, RefundPolicy, Settlement
│   │
│   ├── anomaly/                   # 🚨 تشخیص رفتار غیرعادی
│   │   └── services: detect_route_deviation(), detect_fake_intent()
│   │
│   └── policy/                    # ⚙️ پارامترهای قابل تنظیم از ادمین
│       └── models: TimeWindow, RegionRule, DiscountCap
│
├── core/                          # utils مشترک، permissions، exceptions
└── realtime/                      # تنظیمات Channels، routing، consumers مشترک
```

---

## 🔄 جریان داده اصلی (Core Flow)

```mermaid
sequenceDiagram
    participant D as 🚗 راننده
    participant S as ⚙️ سیستم
    participant P as 🧍 مسافر

    D->>S: ثبت Intent (مقصد)
    S->>S: قفل مقصد (غیرقابل تغییر)
    S->>S: بررسی Eligibility (Trust + Policy)
    S->>S: فعال‌سازی Auction
    S-->>P: Broadcast زنده روی نقشه (Channels)
    P->>S: مشاهده و انتخاب گزینه حراج
    S->>S: محاسبه Compatibility Score
    S->>S: ایجاد Trip
    S->>S: شروع Live Tracking Session
    loop طول سفر
        S->>S: GPS ping → بررسی انحراف مسیر
        S-->>P: نوتیفیکیشن ایمنی هر ۵ دقیقه
    end
    S->>S: پایان سفر → Settlement + Refund پلکانی
```

---

## ⚡ لایه Real-time

### Django Channels Consumers

| Consumer | وظیفه |
|---|---|
| `LocationConsumer` | دریافت GPS ping، broadcast به گروه Trip |
| `AuctionConsumer` | Broadcast لحظه‌ای حراج‌های فعال به مسافران در محدوده |
| `SafetyConsumer` | مدیریت نوتیفیکیشن ۵دقیقه‌ای و SOS |

### نقش‌های Redis

```
┌─────────────────────────────────────┐
│              Redis                   │
├─────────────────────────────────────┤
│ 1. Channel Layer (برای Channels)     │
│ 2. GEO Cache (موقعیت لحظه‌ای رانندگان)│
│ 3. Celery Broker                     │
│ 4. TTL (انقضای خودکار آگهی‌های حراج)  │
└─────────────────────────────────────┘
```

> 💡 **بهینه‌سازی کلیدی:** برای query "راننده‌های نزدیک به مسیر"، ابتدا از `GEOADD`/`GEOSEARCH` ردیس برای فیلتر اولیه استفاده کن و فقط برای محاسبه دقیق Compatibility Score سراغ PostGIS برو. این ترکیب بار روی دیتابیس اصلی را به‌شدت کاهش می‌دهد.

---

## ⏱️ Celery Tasks کلیدی

| Task | تناوب/تریگر | کار |
|---|---|---|
| `check_route_deviation` | هر N ثانیه در طول سفر | مقایسه موقعیت واقعی با مسیر مورد انتظار |
| `send_safety_checkin` | هر ۵ دقیقه | ارسال نوتیفیکیشن ایمنی به مسافر |
| `expire_auctions` | هر دقیقه | غیرفعال کردن حراج‌های منقضی |
| `reset_daily_quota` | نیمه‌شب (cron) | ریست سهمیه روزانه راننده‌ها |
| `calculate_refund` | پایان سفر | اعمال Refund پلکانی طبق policy |
| `detect_anomaly_patterns` | دوره‌ای | تحلیل رفتار غیرعادی راننده/مسافر |

---

## 🗄️ مدل داده

<details>
<summary><b>مشاهده ساختار مدل‌ها (سطح بالا)</b></summary>

```
User (accounts)
 ├── DriverProfile
 └── PassengerProfile

DriverIntent
 ├── driver              → FK(User)
 ├── origin_point        → PointField (PostGIS)
 ├── destination_point   → PointField
 ├── locked_at
 └── status              → pending / locked / active / completed

Auction
 ├── driver_intent       → FK
 ├── discount_percent
 ├── time_window
 ├── region_rule         → FK(policy.RegionRule)
 └── status

Trip
 ├── auction             → FK, nullable (سفر معمولی خالیه)
 ├── driver, passenger(s)
 ├── route_polyline      → LineStringField
 └── status

LiveTrackingSession
 ├── trip                → FK
 ├── last_ping_at
 └── deviation_flags     → JSON

TrustScore
 ├── user                → FK
 ├── score
 └── history

Settlement
 ├── trip                → FK
 ├── amount, refund_amount
 └── status
```

</details>

---

## 🗺️ نقشه راه پیاده‌سازی

```mermaid
graph LR
    A[فاز ۰<br/>اسکلت پروژه] --> B[فاز ۱<br/>Intent & Lock]
    B --> C[فاز ۲<br/>Matching Engine]
    C --> D[فاز ۳<br/>Auction ساده]
    D --> E[فاز ۴<br/>Real-time]
    E --> F[فاز ۵<br/>Safety Layer]
    F --> G[فاز ۶<br/>Settlement & Trust]
    G --> H[فاز ۷<br/>Policy Dashboard]
    H --> I[فاز ۸<br/>دمو نهایی]

    style A fill:#2d333b,color:#fff
    style I fill:#238636,color:#fff
```

| فاز | عنوان | توضیح |
|:---:|---|---|
| ۰ | اسکلت پروژه | Django project + apps خالی + مدل‌های اصلی + راه‌اندازی PostGIS |
| ۱ | Intent & Lock | ثبت/قفل مقصد راننده (بدون real-time، فقط API + Admin) |
| ۲ | Matching Engine | الگوریتم Route Compatibility (نسخه ساده: فاصله + جهت) |
| ۳ | Auction ساده | ایجاد حراج، نمایش لیست به مسافر (polling ساده) |
| ۴ | Real-time | افزودن Channels: ردیابی زنده + broadcast حراج |
| ۵ | Safety Layer | نوتیفیکیشن ۵دقیقه‌ای، SOS، تشخیص انحراف مسیر |
| ۶ | Settlement & Trust | پرداخت، Refund پلکانی، امتیازدهی |
| ۷ | Policy Dashboard | پنل تنظیم پارامترها (اول Django Admin، بعد React) |
| ۸ | دمو نهایی | سناریوی کامل end-to-end + داشبورد زنده روی نقشه |

---

## ✅ نکات مهم برای فاز کدنویسی

- [ ] منطق **Compatibility Score** را از ابتدا در یک `service layer` جدا بنویس (نه در view/model) تا بعداً قابل تست و ارتقا (حتی به ML) باشد.
- [ ] `LockedDestination` باید در سطح دیتابیس هم غیرقابل تغییر باشد — با `immutable field pattern` یا یک جدول history جدا.
- [ ] تمام پارامترهای Policy (فقس تخفیف، ساعت مجاز، سهمیه) را از روز اول در جدول‌های `policy` بگذار، نه hardcode.
- [ ] برای دمو، اولویت با فازهای **۰ تا ۴** است — هسته اصلی تمایز محصول (`Driver Intent → Lock → Auction → Matching`) همین‌جاست.

---

<div align="center">

**HAMSUO** — از مسیر خالی تا سفر امن

</div>
