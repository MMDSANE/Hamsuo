# HAMSUO Frontend Roadmap

## Handoff Note

این سند برای یک Agent یا Developer جدید نوشته شده تا بتواند توسعه Frontend را از صفر شروع کند، بدون اینکه کاربر مجبور باشد همه تصمیمات قبلی را دوباره توضیح دهد.

**Backend کامل است** (Django + DRF + PostGIS + Celery + Django Channels) — این سند فقط Frontend را پوشش می‌دهد. Backend را دوباره نساز و APIهای موجود را تغییر نده مگر با تأیید صریح کاربر.

اگر به جزئیات دقیق یک Endpoint نیاز داشتی که اینجا نیست، به کاربر بگو کدام فایل Backend (مثلاً `apps/<app>/views.py` یا `serializers.py`) را بفرستد — حدس نزن.

---

## 1. هدف این فاز

ساخت یک Frontend **کامل و قابل‌ارائه** (نه یک MVP سریع) برای نشان دادن به شرکت‌هایی مثل Snapp یا Uber. یعنی:

- UI تمیز و حرفه‌ای، نه فقط فرم خام
- هر دو نقش Driver و Passenger کامل
- Realtime واقعی و قابل‌مشاهده (نه Polling)
- صفحات Trip، Payment، SOS
- تخمین زمانی: ۲ تا ۳ هفته کار متمرکز

---

## 2. تصمیمات از قبل گرفته‌شده — تغییر نده مگر کاربر بخواهد

| موضوع | تصمیم |
|---|---|
| نقشه | **Leaflet + react-leaflet + OpenStreetMap** — نه Neshan، نه Google Maps (پولی نیست) |
| الگوی انتخاب مبدأ/مقصد | **مرکز ثابت** (Fixed Center Marker) — دقیقاً مثل اسنپ: یک Marker وسط صفحه ثابت می‌ماند، کاربر نقشه را زیرش جابه‌جا می‌کند؛ نه کلیک‌محور |
| جستجوی آدرس (Geocoding) | **Nominatim** (سرویس رایگان خود OpenStreetMap) |
| مسیریابی (Routing) | **OSRM** — سرور Demo عمومی برای این فاز کافی است؛ برای Production واقعی باید خودش Host شود (هر دو رایگان، فقط سرور شخصی لازم دارد) |
| فرمت مختصات به Backend | `{"latitude": ..., "longitude": ...}` — دقیقاً همان چیزی که `PointInputSerializer` در `apps/intent` و `apps/matching` از قبل قبول می‌کند |
| Auth | JWT (`rest_framework_simplejwt`) — توکن هم برای REST هم برای WebSocket (از Query String) استفاده می‌شود |
| Realtime | WebSocket خام از طریق Django Channels، نه Socket.IO یا سرویس ثالث |

یک کامپوننت اولیه (`MapPicker.jsx`، نسخه کلیک‌محور) قبلاً به‌عنوان مرجع نوشته شده؛ باید به الگوی مرکز-ثابت (Fixed Center) تبدیل شود، نه نوشتن از صفر.

---

## 3. Stack پیشنهادی

```text
React (Vite)
React Router
Axios
Leaflet + react-leaflet
Zustand یا React Context (برای State سبک — Redux لازم نیست)
```

---

## 4. ترتیب فازها (به همین ترتیب پیش برو، فاز بعد را شروع نکن تا قبلی کار کند)

```text
Phase 0 — Setup پروژه
Phase 1 — Authentication
Phase 2 — نقشه (MapPicker نسخه Fixed-Center + Nominatim + OSRM)
Phase 3 — Driver Flow
Phase 4 — Passenger Flow
Phase 5 — WebSocket / Realtime Integration
Phase 6 — Trip Lifecycle + Payment + SOS
Phase 7 — Admin Panel (حداقلی)
Phase 8 — Polish نهایی (UI/UX، انیمیشن، Responsive)
```

---

## 5. Phase 0 — Setup

```bash
npm create vite@latest hamsuo-frontend -- --template react
cd hamsuo-frontend
npm install react-router-dom axios leaflet react-leaflet
```

ساختار پیشنهادی (از README بک‌اند هم همین ساختار قبلاً تأیید شده بود):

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
│   ├── api/          ← یک axios instance با baseURL + JWT interceptor
│   ├── realtime/      ← یک WebSocket client wrapper
│   └── auth/
├── hooks/
└── utils/
```

یک Axios instance مرکزی بساز که:
- `baseURL` از `.env` بخواند
- توکن JWT را در Header `Authorization: Bearer <token>` بگذارد
- روی خطای ۴۰۱، کاربر را به صفحه Login بفرستد

---

## 6. Phase 1 — Authentication

نیاز به جزئیات دقیق OTP/JWT از کاربر داری (این سند فرمت دقیق Login/OTP را ندارد، چون هنوز به این Agent داده نشده). **قبل از شروع این فاز، از کاربر بخواه:**
- `apps/accounts/views.py` و `apps/accounts/serializers.py` یا مستندات API آن‌ها

آنچه از قبل مشخص است:
- نقش‌ها: `DRIVER` / `PASSENGER` / `ADMIN`
- بعد از Login، همان JWT هم برای هدر REST و هم برای Query String اتصال WebSocket استفاده می‌شود:
  ```
  ws://<host>/ws/realtime/?token=<JWT>
  ```

---

## 7. Phase 2 — نقشه

### 7.1 کامپوننت اصلی: `FixedCenterMapPicker`

رفتار مثل اسنپ:
- یک Marker ثابت وسط صفحه (با CSS، نه یک Marker واقعی Leaflet که حرکت می‌کند)
- کاربر نقشه را Drag می‌کند؛ وقتی نقشه ساکن شد (`moveend` Event)، مختصات مرکز فعلی نقشه به‌عنوان نقطه انتخاب‌شده ثبت می‌شود
- برای Origin و Destination، همین کامپوننت دوبار استفاده می‌شود (یک بار برای هرکدام، در دو مرحله یا دو نیمه صفحه)

خروجی همیشه:
```js
{ latitude: number, longitude: number }
```

### 7.2 جستجوی آدرس — Nominatim

```
GET https://nominatim.openstreetmap.org/search?q=<query>&format=json&limit=5
```

⚠️ Nominatim برای استفاده عمومی نیاز به Header `User-Agent` مشخص دارد و Rate Limit دارد (حدود ۱ Request در ثانیه) — برای دمو کافی است، برای Production باید Self-hosted شود.

### 7.3 مسیریابی — OSRM

```
GET https://router.project-osrm.org/route/v1/driving/{lng1},{lat1};{lng2},{lat2}?overview=full&geometries=geojson
```

خروجی این Endpoint یک GeoJSON Polyline است که مستقیم با `react-leaflet`'s `<Polyline>` نمایش داده می‌شود.

⚠️ این سرور Demo عمومی OSRM است — فقط برای تست/دمو مجاز است طبق قوانین استفاده‌شان.

---

## 8. Phase 3 — Driver Flow

### 8.1 صفحه پیش‌نمایش قیمت (قبل از ثبت مسیر)

```
POST /api/settlement/fare-preview/
Auth: IsDriver
Body:
{
  "origin": {"latitude": 35.70, "longitude": 51.30},
  "destination": {"latitude": 35.70, "longitude": 51.31}
}

Response:
{
  "distance_km": 8.14,
  "fare_per_km": 50000,
  "base_fare": 407000,
  "max_discount_percent": 30.00
}
```

از `max_discount_percent` برای محدود کردن اسلایدر تخفیف در UI استفاده کن.
اگر `400` برگشت (ساعت/منطقه ممنوع)، پیام خطا را نشان بده و اجازه ادامه نده.

### 8.2 ثبت مسیر + تخفیف (یک Endpoint، کل Flow پشت صحنه)

```
POST /api/intent/create/
Auth: IsDriver
Body:
{
  "origin": {"latitude": ..., "longitude": ...},
  "destination": {"latitude": ..., "longitude": ...},
  "discount_percent": 10,
  "duration_minutes": 10   // اختیاری
}

Response 201: DriverIntent کامل، شامل discount_percent و final_price
```

### 8.3 چک وضعیت Intent فعلی

```
GET /api/intent/me/
Auth: IsDriver

Response 200: DriverIntent فعلی
Response 404: Intent فعالی نیست
```

از این برای صفحه "در انتظار مسافر" استفاده کن؛ بعد از Phase 5 (Realtime)، این صفحه دیگر نیازی به Polling ندارد — با Event `offer.new`/`auction.accepted` آپدیت می‌شود.

### 8.4 لغو Intent

```
POST /api/intent/cancel/
Auth: IsDriver
Body: (خالی)
```

---

## 9. Phase 4 — Passenger Flow

### 9.1 ثبت درخواست سفر

```
POST /api/matching/request/
Auth: IsPassenger
Body:
{
  "origin": {"latitude": ..., "longitude": ...},
  "destination": {"latitude": ..., "longitude": ...}
}

Response 201 (بدون Match):
{
  "id": "...",
  "passenger_id": "...",
  "origin_point": "SRID=4326;POINT (...)",
  "destination_point": "SRID=4326;POINT (...)",
  "status": "no_match",
  "matches": [],
  "created_at": "...",
  "updated_at": "..."
}

Response 201 (با Match):
{
  "id": "...",
  "status": "matched",
  "matches": [
    {
      "id": "<offer_id>",
      "auction_id": "...",
      "driver_id": "...",
      "compatibility_score": 0.94,
      "status": "pending",
      "final_price": 126360,
      "discount_percent": 10,
      "created_at": "...",
      "updated_at": "..."
    }
    // ممکن است چند Match هم‌زمان باشد — لیست را به‌صورت کارت‌های
    // قابل‌مقایسه نمایش بده (نه فقط یکی)
  ],
  "created_at": "...",
  "updated_at": "..."
}
```

⚠️ **نکته معماری مهم:** `matches` یک آرایه است، نه یک Object تکی. مسافر می‌تواند بین چند راننده (که هرکدام `id` جدای خودشان را دارند) یکی را انتخاب کند — دقیقاً مثل اسنپ که چند گزینه نشان می‌دهد.

### 9.2 Accept / Reject یک پیشنهاد مشخص

جزئیات دقیق Body این دو Endpoint (این‌که کدام `id` باید فرستاده شود — `auction_id`) در این سند مشخص نیست. **قبل از این بخش از کاربر بخواه `apps/auction/views.py` را بفرستد.**

```
POST /api/auction/accept/
POST /api/auction/reject/
Auth: IsPassenger
```

### 9.3 لغو درخواست

```
POST /api/matching/cancel/
Auth: IsPassenger
```

---

## 10. Phase 5 — WebSocket / Realtime Integration

### 10.1 اتصال

```
ws://<host>/ws/realtime/?token=<JWT>
```

بعد از هر Login (یا رفرش صفحه با توکن معتبر)، یک اتصال باز کن و نگه‌دار (Singleton، نه یک اتصال جدید در هر کامپوننت).

کد بسته شدن اتصال:
- `4001` → توکن نامعتبر/نبود
- `4003` → نقش کاربر ناشناخته

### 10.2 Eventهای موجود

| Event Type | گیرنده | Payload | چه کاری در UI انجام بده |
|---|---|---|---|
| `offer.new` | Passenger | `{id, auction_id, driver_id, compatibility_score, status, final_price, discount_percent, created_at, updated_at}` | مستقیم به لیست `matches` اضافه کن — **بدون Request جدید** |
| `offer.gone` | Passenger | `{id, auction_id}` | همان آیتم را از لیست `matches` حذف کن |
| `auction.expired` | Driver | `{auction_id}` | نمایش «مسیرت منقضی شد» |
| `auction.accepted` | Driver | `{auction_id, trip_id}` | برو به صفحه Trip، با `trip_id` یک `GET` بزن برای جزئیات کامل |
| `trip.started` | Passenger | `{trip_id}` | با `trip_id` یک `GET` بزن، صفحه را به «سفر در حال انجام» عوض کن |
| `trip.completed` | Driver + Passenger | `{trip_id, final_fare}` (فقط برای Passenger) | صفحه را به «سفر تمام شد» ببر، مبلغ نهایی را نشان بده |
| `sos.activated` | Admin فقط | `{sos_id, trip_id, note}` | (فقط پنل Admin) |
| `sos.resolved` | Passenger که SOS زده + Admin | `{sos_id}` | پیام «وضعیت اضطراری حل شد» |

**قانون مهم:** فقط `offer.new` داده کافی برای نمایش مستقیم دارد. بقیه Eventها فقط یک شناسه می‌فرستند — بعدش باید یک `GET` تکمیلی زد (مثلاً `GET /api/trip/current/`).

⚠️ **محدودیت شناخته‌شده:** اگر کاربر آفلاین باشد (اتصال WebSocket باز نباشد)، پیام گم می‌شود — این لایه فقط برای وضعیت لحظه‌ای است، Persistent نیست. بعد از هر Reconnect یا Refresh، حتماً یک `GET` برای گرفتن وضعیت فعلی بزن (مثلاً `GET /api/intent/me/` یا معادل Passenger).

---

## 11. Phase 6 — Trip Lifecycle + Payment + SOS

### 11.1 Trip

```
GET  /api/trip/current/
POST /api/trip/start/     (Driver)
POST /api/trip/complete/  (Driver)
```

###  لغو درخواست بعد از قبول سفر توسط مسافر( توجه داشته باشید که این لغو توسط مسافر و راننده انجام میشود ولی فقط و فقط درصورتی که سفر هنوز درحالت pending باشد اگر غیر از این حالت بود مثلا ongoing دیگر قابل کنسلی نیست یعنی قبل از کال کردن این ای‌پی‌آی /api/trip/start/ )

```
POST /api/trip/cancel/
Auth: IsDriverOrPassenger

Body: {}
```

### 11.2 Payment

```
POST /api/settlement/trips/<trip_id>/payment/
Body: {"method": "wallet" | "card" | "cash"}
```

⚠️ مبلغ از `trip.final_fare` روی سرور خوانده می‌شود — Frontend مبلغ نمی‌فرستد.

ZarinPal Sandbox فعال است؛ Flow کامل (Authority → StartPay → Callback → Verify) را از کاربر بخواه مستند/کد دقیق آن (Redirect URL، صفحه Callback) را بفرستد چون در این سند نیست.

### 11.3 SOS

```
POST /api/safety/sos/
Body:
{
  "trip_id": "UUID",
  "note": "...",
  "location": {          // اختیاری
    "type": "Point",
    "coordinates": [longitude, latitude]
  }
}
```

---

## 12. Phase 7 — Admin Panel (حداقلی)

فقط برای دمو کافی است:
- لیست SOSهای فعال (`POST /api/safety/admin/sos/list/`) + Resolve
- لیست Tripها (`get_admin_trip_report` — Endpoint دقیقش را از کاربر بخواه)

تمام APIهای لیستی Admin طبق این قرارداد کار می‌کنند:

```
Request:  {"page": 1, "page_size": 20}
Response: {"page": 1, "page_size": 20, "total": 100, "results": [...]}
```

Pagination در Body است، نه Query String.

---

## 13. Phase 8 — Polish

- Loading/Skeleton States برای هر Request
- انیمیشن ورود/خروج کارت‌های `offer.new`/`offer.gone` (چون اینجا افکت "زنده بودن" بیشتر از همه‌جا به چشم می‌آید)
- Responsive (حداقل موبایل، چون کاربر واقعی روی موبایل استفاده می‌کند)
- Dark/Light یا حداقل یک تم رنگی منسجم — برای ارائه به شرکت بزرگ ظاهر مهم است

---

## 14. قوانینی که نباید بشکنند

```text
- Backend را بازنویسی نکن؛ فقط مصرف‌کننده API باش
- مبلغ پرداخت را هیچ‌وقت از Frontend محاسبه/ارسال نکن — همیشه از Backend بخوان
- notify_* Eventها را به‌عنوان تنها منبع Truth استفاده نکن — بعد از هر Event محدود (غیر از offer.new)، حتماً GET تکمیلی بزن
- سرورهای رایگان Nominatim/OSRM را فقط برای دمو/توسعه استفاده کن؛ قبل از هر ادعای Production به کاربر یادآوری کن باید Self-host شوند
- هر فاز را کامل و تست‌شده تحویل بده قبل از رفتن به فاز بعد
```

---

## 15. جمع‌بندی یک‌خطی

```text
Frontend یک اپلیکیشن React با Leaflet/OpenStreetMap (رایگان، مرکز-ثابت مثل اسنپ) است
که روی Backend کامل Hamsuo (Django+DRF+Channels) سوار می‌شود؛ ترتیب کار:
Setup → Auth → Map → Driver Flow → Passenger Flow → WebSocket → Trip/Payment/SOS → Admin → Polish.
هر جا جزئیات دقیق یک API کم بود (Auth، Accept/Reject Body، ZarinPal Callback، Admin Trip Report)،
از کاربر فایل مربوطه را بخواه، حدس نزن.
```