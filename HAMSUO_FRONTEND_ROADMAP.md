# HAMSUO Frontend Roadmap (نسخه‌ی به‌روزشده)

## Handoff Note

این سند برای یک Agent یا Developer جدید نوشته شده تا بتواند توسعه Frontend را از جایی که متوقف شده ادامه دهد، بدون اینکه کاربر مجبور باشد تصمیمات قبلی را دوباره توضیح دهد.

**Backend کامل است** (Django + DRF + PostGIS + Celery + Django Channels) — این سند فقط Frontend را پوشش می‌دهد. Backend را دوباره نساز و APIهای موجود را تغییر نده مگر با تأیید صریح کاربر.

اگر به جزئیات دقیق یک Endpoint نیاز داشتی که اینجا نیست، به کاربر بگو کدام فایل Backend (مثلاً `apps/<app>/views.py` یا `serializers.py`) را بفرستد — حدس نزن.

---

## 0. وضعیت فعلی (اول این بخش را بخوان)

```text
Phase 0 — Setup پروژه                ✅ انجام شد
Phase 1 — Authentication             ✅ کد تحویل شد (کاربر خودش در مرورگر تست می‌کند)
+ Landing Page ساده در مسیر /        ✅ اضافه شد (درخواست کاربر، خارج از فازهای اولیه)
Phase 2 — نقشه (Fixed-Center)        ⏭️ مرحله‌ی بعدی
Phase 3 تا 8                         ⏳ شروع نشده
```

**نکات محیط پروژه:**
- پروژه‌ی Frontend در پوشه‌ی `frontend/` داخل مونوریپوی `Hamsuo` است (نه `hamsuo-frontend`).
- Vite نسخه‌ی ۸ (بیلد با rolldown) + React.
- پکیج‌های نصب‌شده تا الان: `react-router-dom`, `axios`, `leaflet`, `react-leaflet`, `zustand`.
- `npm audit` یک آسیب‌پذیری با شدت بالا نشان داده (هنوز بررسی نشده؛ حیاتی نیست، فقط یادآوری).
- مسیر `src/utils/roles.js` و مسیرهای Auth وجود دارند (جزئیات در بخش ۶).
- روی مک، حروف بزرگ/کوچک در نام فایل و Import مهم است (یک بار خطای `UNRESOLVED_IMPORT` به‌خاطر فایل نبودن/نام اشتباه `authStore.js` پیش آمد).
- کاربر Backend را خودش نوشته و برای تست Frontend مجبور است مرورگر را دستی تست کند؛ برای هر فاز یک **چک‌لیست کوتاه تست مرورگر** (چند خط، قدم‌به‌قدم) بده.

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
| مسیریابی (Routing) | **OSRM** — سرور Demo عمومی برای این فاز کافی است؛ برای Production واقعی باید خودش Host شود |
| فرمت مختصات به Backend | `{"latitude": ..., "longitude": ...}` — دقیقاً همان چیزی که `PointInputSerializer` در `apps/intent` و `apps/matching` از قبل قبول می‌کند |
| Auth | JWT (`rest_framework_simplejwt`) — توکن هم برای REST هم برای WebSocket (از Query String) |
| State | **Zustand** (با `persist` برای Auth) — Redux لازم نیست |
| Realtime | WebSocket خام از طریق Django Channels، نه Socket.IO یا سرویس ثالث |
| جهت صفحات | فارسی و RTL (`dir="rtl"`)؛ فیلدهای عددی/شماره‌تلفن/رمز با `dir="ltr"` |

یک کامپوننت اولیه (`MapPicker.jsx`، نسخه کلیک‌محور) قبلاً به‌عنوان مرجع نوشته شده؛ باید به الگوی مرکز-ثابت (Fixed Center) تبدیل شود، نه نوشتن از صفر.

---

## 3. Stack

```text
React (Vite)
React Router
Axios
Leaflet + react-leaflet
Zustand
```

---

## 4. ترتیب فازها (به همین ترتیب پیش برو، فاز بعد را شروع نکن تا قبلی کار کند)

```text
Phase 0 — Setup پروژه                                  ✅
Phase 1 — Authentication                               ✅
Phase 2 — نقشه (MapPicker نسخه Fixed-Center + Nominatim + OSRM)
Phase 3 — Driver Flow (شامل فرم «درخواست راننده شدن»، بخش 8.0)
Phase 4 — Passenger Flow
Phase 5 — WebSocket / Realtime Integration
Phase 6 — Trip Lifecycle + Payment + SOS
Phase 7 — Admin Panel (حداقلی، شامل بررسی درخواست‌های راننده)
Phase 8 — Polish نهایی (UI/UX، انیمیشن، Responsive)
```

---

## 5. Phase 0 — Setup (انجام شد)

ساختار فعلی/هدف (پوشه‌ی ریشه: `frontend/`):

```text
src/
├── components/
│   ├── common/
│   ├── auth/          ← ProtectedRoute.jsx (موجود)
│   ├── map/
│   ├── auction/
│   ├── trip/
│   └── safety/
├── pages/
│   ├── LandingPage.jsx            (موجود)
│   ├── auth/                      ← LoginPage.jsx, AdminLoginPage.jsx (موجود)
│   ├── driver/
│   └── passenger/
├── services/
│   ├── api/           ← client.js (موجود)
│   ├── realtime/      ← (Phase 5)
│   └── auth/          ← authStore.js, authApi.js (موجود)
├── hooks/
└── utils/             ← phone.js, roles.js (موجود)
```

`.env` در ریشه‌ی `frontend/`:

```bash
VITE_API_URL=http://localhost:8000
```

⚠️ `VITE_API_URL` فقط آدرس سرور است، **بدون** `/api`. پیشوند `/api/...` در خود مسیرهای سرویس‌ها می‌آید؛ اگر `/api` در `VITE_API_URL` هم باشد دوبار تکرار می‌شود.

---

## 6. Phase 1 — Authentication (انجام شد)

### 6.1 فایل‌های ساخته‌شده

| فایل | کار |
|---|---|
| `src/services/api/client.js` | Axios instance مرکزی + interceptorها + `getErrorMessage(error)` |
| `src/services/auth/authStore.js` | Zustand با `persist` (کلید localStorage: `hamsuo-auth`) |
| `src/services/auth/authApi.js` | توابع `register`, `requestOtp`, `verifyOtp`, `passwordLogin`, `getMe` با `BASE = '/api/accounts'` |
| `src/components/auth/ProtectedRoute.jsx` | گارد مسیر بر اساس `roles` و `loginPath` |
| `src/pages/auth/LoginPage.jsx` | ورود مسافر/راننده با OTP |
| `src/pages/auth/AdminLoginPage.jsx` | ورود ادمین با شماره + رمز |
| `src/pages/LandingPage.jsx` | صفحه‌ی اول با دکمه‌ی ورود |
| `src/utils/phone.js` | `normalizePhone` (تبدیل ارقام فارسی/عربی) و `isValidPhone` (`^09\d{9}$`) |
| `src/utils/roles.js` | `homePath(role)` → `/driver` / `/passenger` / `/admin` |

### 6.2 Routeهای فعلی `App.jsx`

```text
/                → LandingPage
/login           → LoginPage (OTP)
/admin/login     → AdminLoginPage
/passenger       → Placeholder (ProtectedRoute roles=['passenger'])
/driver          → Placeholder (ProtectedRoute roles=['driver'])
/admin           → Placeholder (ProtectedRoute roles=['admin'], loginPath='/admin/login')
*                → Navigate به /
```

صفحه‌های `/passenger` و `/driver` و `/admin` فعلاً فقط Placeholder هستند (نمایش role/user و دکمه‌ی خروج) و باید در فازهای بعد جایگزین شوند.

### 6.3 Auth Store

```js
{ access, refresh, userId, role, user,
  setSession({access, refresh, user, role}),  // role را lowercase می‌کند
  setUser(user),
  logout() }
```

### 6.4 رفتار Axios Client

- `baseURL` از `import.meta.env.VITE_API_URL`.
- هدر `Authorization: Bearer <access>` روی همه‌ی ریکوئست‌ها **به‌جز** مسیرهایی که شامل `/auth/` هستند (توکن قدیمی روی Login/OTP نباید فرستاده شود).
- روی ۴۰۱ در مسیرهای غیر `/auth/`: `logout()` و ریدایرکت به `/login` (یا `/admin/login` اگر مسیر فعلی با `/admin` شروع شود).
- ۴۰۱ روی خود `/auth/*` یعنی رمز/کد اشتباه است و ریدایرکت نمی‌کند.
- `getErrorMessage(error)` → رشته‌ی فارسی قابل‌نمایش از `detail` یا اولین خطای فیلد.

### 6.5 قرارداد Auth بک‌اند (از `views.py` / `serializers.py` / `urls.py` واقعی)

همه‌ی مسیرها زیر `api/accounts/` هستند (در URL اصلی پروژه: `path("api/accounts/", include("apps.accounts.urls"))`).

| Endpoint | Method | Auth | Body | پاسخ |
|---|---|---|---|---|
| `auth/register/` | POST | بدون | `{phone_number}` | 201 `{message, user}`؛ اگر شماره قبلاً ثبت شده باشد 400 |
| `auth/otp/request/` | POST | بدون | `{phone_number}` | 200 `{detail}`؛ شکست → 400 `{detail}` |
| `auth/otp/verify/` | POST | بدون | `{phone_number, otp}` (otp دقیقاً ۶ کاراکتر) | 200 `{user: <id>, role, refresh, access}`؛ کد غلط → 401 |
| `auth/password/login/` | POST | بدون | `{phone_number, password}` | همان پاسخ بالا؛ اشتباه → 401 |
| `me/` | GET | JWT | — | `UserSerializer` (id, phone_number, role, first_name, last_name, birth_date, gender, is_phone_verified, is_active, و profileها) |
| `me/` | PATCH | JWT | فیلدهای قابل‌ویرایش (first_name, last_name, birth_date, gender) | `UserSerializer` |

نکات:
- JWT payload شامل `user_id`, `phone_number`, `role` است.
- پاسخ Login فیلد `user` را به‌صورت **ID** برمی‌گرداند (نه آبجکت)؛ اطلاعات کامل کاربر از `GET me/` می‌آید (در `LoginPage` بعد از ورود صدا زده می‌شود).
- Passenger/Driver فقط با OTP وارد می‌شوند (بدون رمز). Admin با شماره + رمز. هر نقشی که از `password/login/` وارد شود و ادمین نباشد، Frontend پیام «فقط برای مدیر» نشان می‌دهد.
- در `LoginPage`، اگر `otp/request/` با ۴۰۰ شکست بخورد، Frontend فرض می‌کند شماره جدید است، `register` را صدا می‌زند و دوباره OTP می‌خواهد (چون `otp.py` برای شماره‌ی ثبت‌نام‌نشده رفتارش دیده نشده). **اگر `apps/accounts/authentication/otp.py` را کاربر بدهد، این منطق باید با رفتار واقعی تطبیق داده شود.**
- هیچ Endpoint برای **Refresh Token** در `urls.py` اکانت‌ها دیده نشد؛ فعلاً ۴۰۱ = خروج کامل. اگر جایی دیگر (مثلاً `token/refresh/`) وجود دارد، از کاربر بپرس و interceptor را به رفرش خودکار ارتقا بده.
- **CORS:** `http://localhost:5173` باید در `CORS_ALLOWED_ORIGINS` بک‌اند باشد.

### 6.6 تست مرورگر Phase 1 (چک‌لیست مرجع)

1. `/passenger` بدون لاگین → `/login`؛ `/admin` بدون لاگین → `/admin/login`.
2. ورود با OTP (کد از لاگ/کنسول بک‌اند) → رفتن به `/passenger` با JSON کاربر.
3. کد غلط → فقط پیام خطا، بدون ریدایرکت.
4. F5 → همچنان لاگین.
5. تب Network: `GET me/` هدر `Authorization` دارد، `/auth/*` ندارد.
6. مسافر روی `/admin` یا `/driver` → برگشت به `/passenger`.
7. خراب کردن `access` در localStorage و رفرش → خروج و رفتن به `/login`.
8. ورود ادمین در `/admin/login` → `/admin`؛ ورود با شماره‌ی مسافر → پیام «فقط برای مدیر».
9. دکمه‌ی خروج → `/login`.

### 6.7 اتصال WebSocket (برای Phase 5)

```
ws://<host>/ws/realtime/?token=<JWT>
```

---

## 7. Phase 2 — نقشه (مرحله‌ی بعدی)

### 7.1 کامپوننت اصلی: `FixedCenterMapPicker`

رفتار مثل اسنپ:
- یک Marker ثابت وسط صفحه (با CSS، نه یک Marker واقعی Leaflet که حرکت می‌کند)
- کاربر نقشه را Drag می‌کند؛ وقتی نقشه ساکن شد (`moveend` Event)، مختصات مرکز فعلی نقشه به‌عنوان نقطه انتخاب‌شده ثبت می‌شود
- برای Origin و Destination، همین کامپوننت دوبار استفاده می‌شود (یک بار برای هرکدام، در دو مرحله یا دو نیمه صفحه)

خروجی همیشه:
```js
{ latitude: number, longitude: number }
```

یادآوری Leaflet: CSS آن (`leaflet/dist/leaflet.css`) باید Import شود و ارتفاع کانتینر نقشه صریح تعریف شود.

### 7.2 جستجوی آدرس — Nominatim

```
GET https://nominatim.openstreetmap.org/search?q=<query>&format=json&limit=5
```

⚠️ Nominatim نیاز به شناسایی کلاینت و Rate Limit (حدود ۱ Request در ثانیه) دارد — برای دمو کافی است، برای Production باید Self-hosted شود. جستجو را Debounce کن.

### 7.3 مسیریابی — OSRM

```
GET https://router.project-osrm.org/route/v1/driving/{lng1},{lat1};{lng2},{lat2}?overview=full&geometries=geojson
```

خروجی GeoJSON است؛ توجه: ترتیب مختصات در GeoJSON/OSRM به‌صورت `[lng, lat]` است ولی `<Polyline>` در Leaflet `[lat, lng]` می‌خواهد (باید برعکس شود).

⚠️ سرور Demo عمومی OSRM فقط برای تست/دمو مجاز است.

---

## 8. Phase 3 — Driver Flow

### 8.0 پیش‌نیاز: درخواست راننده شدن (جدید — از `views.py` واقعی)

همه‌ی کاربران جدید **Passenger** هستند. برای راننده شدن باید فرم زیر پر شود و Admin تأیید کند. تا قبل از تأیید، Role عوض نمی‌شود، پس صفحه‌ی `/driver` برای او قابل‌دسترسی نیست.

```
POST /api/accounts/driver/apply/
Auth: JWT, IsPassenger
Body:
{
  "national_id": "1234567890",      // دقیقاً ۱۰ رقم
  "license_number": "...",
  "vehicle_plate": "...",
  "vehicle_model": "...",
  "vehicle_color": "..."
}

Response 201:
{ "id": "<uuid>", "national_id", "license_number", "vehicle_plate", "vehicle_model",
  "vehicle_color", "status", "rejection_reason", "created_at", "updated_at" }
// 400 {detail} در خطاهای Service (مثلاً درخواست تکراری)
```

- `status` فقط خواندنی است؛ مقادیر قابل‌برسی در Admin: `approved` / `rejected`.
- در صفحه‌ی مسافر یک بخش/دکمه‌ی «درخواست راننده شدن» بگذار و وضعیت/دلیل رد را نشان بده (Endpoint «وضعیت درخواست خودم» در `urls.py` دیده نشد؛ در صورت نیاز از کاربر بپرس).
- ⚠️ **بعد از تأیید Admin، Role در JWT و Auth Store قدیمی می‌ماند.** کاربر باید دوباره وارد شود تا توکن با نقش `driver` گرفته شود (یا اگر Refresh وجود دارد، توکن را رفرش کن). این را در UI صریح بگو («درخواست شما تأیید شد؛ دوباره وارد شوید»).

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

از `max_discount_percent` برای محدود کردن اسلایدر تخفیف در UI استفاده کن (راننده قیمت پایه قبل از تخفیف را می‌بیند و تخفیف را تا سقف Policy انتخاب می‌کند؛ مسافر قیمت نهایی را می‌بیند).
اگر `400` برگشت (ساعت/منطقه ممنوع)، پیام خطا را نشان بده و اجازه ادامه نده.
واحد پول: **تومان**.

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

بعد از Phase 5 (Realtime)، این صفحه دیگر نیازی به Polling ندارد — با Event `offer.new`/`auction.accepted` آپدیت می‌شود.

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

⚠️ **نکته معماری مهم:** `matches` یک آرایه است، نه یک Object تکی. مسافر می‌تواند بین چند راننده یکی را انتخاب کند — دقیقاً مثل اسنپ که چند گزینه نشان می‌دهد.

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

### لغو سفر بعد از قبول

لغو توسط **مسافر و راننده** هر دو ممکن است، ولی **فقط وقتی سفر هنوز در حالت `pending` است**. اگر سفر در حالت دیگری باشد (مثلاً `ongoing`) دیگر قابل لغو نیست؛ یعنی لغو فقط **قبل از** صدا زدن `/api/trip/start/` مجاز است. دکمه‌ی لغو را بعد از شروع سفر مخفی/غیرفعال کن.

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
- بررسی درخواست‌های راننده شدن (جدید، از `views.py` اکانت‌ها):

```
POST /api/accounts/admin/driver-applications/
Body: {"page": 1, "page_size": 20}
Response: {"count": N, "page": 1, "page_size": 20, "results": [DriverApplication...]}

POST /api/accounts/admin/driver-applications/review/
Body: {"application_id": "<uuid>", "status": "approved" | "rejected", "rejection_reason": "..."}
// rejection_reason برای rejected اجباری است
Response 200: DriverApplication به‌روزشده | 404 اگر پیدا نشد
```

- کاربران (اختیاری برای دمو):

```
GET  /api/accounts/admin/users/?role=driver&search=0939&page=1&page_size=20   (Query String!)
POST /api/accounts/admin/users/detail/   Body: {"user_id": "<uuid>"}
```

قرارداد Pagination لیست‌های Admin (اکثر Endpointها):

```
Request:  {"page": 1, "page_size": 20}
Response: {"page": 1, "page_size": 20, "total": 100, "results": [...]}
```

⚠️ **ناسازگاری‌های شناخته‌شده در اکانت‌ها (بک‌اند را تغییر نده، فقط در Frontend هندل کن):**
- Pagination اکانت‌ها فیلد **`count`** برمی‌گرداند، نه `total`.
- `admin/users/` با **Query String** (GET) کار می‌کند، نه Body.

---

## 13. Phase 8 — Polish

- Loading/Skeleton States برای هر Request
- انیمیشن ورود/خروج کارت‌های `offer.new`/`offer.gone` (چون اینجا افکت "زنده بودن" بیشتر از همه‌جا به چشم می‌آید)
- Responsive (حداقل موبایل، چون کاربر واقعی روی موبایل استفاده می‌کند)
- Dark/Light یا حداقل یک تم رنگی منسجم — برای ارائه به شرکت بزرگ ظاهر مهم است
- ظاهر فعلی Login/Landing عمداً ساده (استایل inline) است و باید در این فاز با یک سیستم طراحی یکپارچه جایگزین شود

---

## 14. قوانینی که نباید بشکنند

```text
- Backend را بازنویسی نکن؛ فقط مصرف‌کننده API باش
- مبلغ پرداخت را هیچ‌وقت از Frontend محاسبه/ارسال نکن — همیشه از Backend بخوان
- notify_* Eventها را به‌عنوان تنها منبع Truth استفاده نکن — بعد از هر Event محدود (غیر از offer.new)، حتماً GET تکمیلی بزن
- سرورهای رایگان Nominatim/OSRM را فقط برای دمو/توسعه استفاده کن؛ قبل از هر ادعای Production به کاربر یادآوری کن باید Self-host شوند
- هر فاز را کامل و تست‌شده تحویل بده قبل از رفتن به فاز بعد
- مسیرهای API را در authApi-مانند فایل‌ها با BASE + مسیر نسبی بنویس؛ پیشوند را دوبار تکرار نکن
- خروجی کوتاه و آماده‌ی استفاده بده؛ کاربر ترجیح می‌دهد کد کامل و قابل‌کپی بگیرد و بک‌اند خودش را می‌داند
- برای هر فاز، ساختار (Build/مسیرها) و محتوا (رفتار واقعی) را جدا تست کن (روند Validation-first کاربر)
```

---

## 15. چه چیزهایی را باید از کاربر بپرسی (حدس نزن)

```text
- apps/auction/views.py              → Body دقیق Accept/Reject (Phase 4)
- apps/accounts/authentication/otp.py → رفتار OTP برای شماره‌ی ثبت‌نام‌نشده؛ Refresh Token هست یا نه
- ZarinPal Flow / Callback            → Phase 6
- Endpoint گزارش Trip برای Admin      → Phase 7
- Endpoint «Trip/درخواست فعلی مسافر»   → برای بازیابی وضعیت بعد از Refresh
- Endpoint وضعیت درخواست راننده شدن توسط خود کاربر (اگر وجود دارد)
```

---

## 16. جمع‌بندی یک‌خطی

```text
Frontend یک اپلیکیشن React (پوشه‌ی frontend/) با Leaflet/OpenStreetMap (رایگان، مرکز-ثابت مثل اسنپ) است
که روی Backend کامل Hamsuo (Django+DRF+Channels) سوار می‌شود.
Phase 0 و 1 (Auth با OTP/Password + Landing) انجام شده؛ مرحله‌ی بعد Phase 2 (MapPicker).
ترتیب: Map → Driver Flow → Passenger Flow → WebSocket → Trip/Payment/SOS → Admin → Polish.
هر جا جزئیات دقیق یک API کم بود، از کاربر فایل مربوطه را بخواه، حدس نزن.
```