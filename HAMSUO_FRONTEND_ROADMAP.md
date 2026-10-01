# HAMSUO Frontend Roadmap (نسخه‌ی ۳ — بعد از Phase 3)

## Handoff Note

این سند برای یک Agent یا Developer جدید نوشته شده تا بتواند توسعه Frontend را از جایی که متوقف شده ادامه دهد، بدون اینکه کاربر مجبور باشد تصمیمات قبلی را دوباره توضیح دهد.

**Backend کامل است** (Django + DRF + PostGIS + Celery + Django Channels) — این سند فقط Frontend را پوشش می‌دهد. Backend را دوباره نساز و APIهای موجود را تغییر نده مگر با تأیید صریح کاربر.

اگر به جزئیات دقیق یک Endpoint نیاز داشتی که اینجا نیست، به کاربر بگو کدام فایل Backend (مثلاً `apps/<app>/views.py` یا `serializers.py`) را بفرستد — حدس نزن.

---

## 0. وضعیت فعلی (اول این بخش را بخوان)

```text
Phase 0 — Setup پروژه                ✅ انجام شد
Phase 1 — Authentication             ✅ انجام شد
+ Landing Page ساده در مسیر /        ✅ اضافه شد (درخواست کاربر)
Phase 2 — نقشه (Fixed-Center)        ✅ کد تحویل شد، Build کاربر موفق بود
Phase 3 — Driver Flow                ✅ کد تحویل شد؛ کاربر رفتار Policy/سقف تخفیف را در مرورگر امتحان کرد
Phase 4 — Passenger Flow             ⏭️ مرحله‌ی بعدی
Phase 5 تا 8                         ⏳ شروع نشده
```

**چیزهایی که هنوز باید چک شوند (قبل یا حین شروع Phase 4):**
- در `IntentCreateFlow.jsx` سقف تخفیف باید **اعشاری** خوانده شود (نه `Math.floor`): `maxD = Number(preview.max_discount_percent)`، شرط فعال بودن اسلایدر `maxD > 0`، اسلایدر با `min={Math.min(1, maxD)}`، `max={maxD}`، `step={0.5}`. این اصلاح پیشنهاد شد؛ مطمئن شو در کد کاربر اعمال شده.
- صفحه‌ی `/map-test` فقط ابزار تست موقت و عمومی است؛ قبل از تحویل نهایی حذف یا محافظت شود.
- چک‌لیست کامل تست مرورگر Phase 3 (بخش ۸.۷) را کاربر به‌صورت کامل تأیید نکرده است؛ فقط رفتار سقف تخفیف/Policy را امتحان کرد.

**نکات محیط پروژه:**
- پروژه‌ی Frontend در پوشه‌ی `frontend/` داخل مونوریپوی `Hamsuo` است (نه `hamsuo-frontend`).
- Vite نسخه‌ی ۸ (بیلد با rolldown) + React.
- پکیج‌های نصب‌شده: `react-router-dom`, `axios`, `leaflet`, `react-leaflet`, `zustand`. تا الان برای Phase 4 چیز جدیدی لازم نیست.
- `npm audit` یک آسیب‌پذیری با شدت بالا نشان می‌دهد (بررسی نشده؛ حیاتی نیست). هشدار Build درباره‌ی Chunk بزرگ‌تر از ۵۰۰kB فقط هشدار است (در Phase 8 با lazy import صفحه‌های نقشه حل شود).
- **Importها همیشه نسبی باشند** (مثلاً `'../../services/map/geo'`). یک بار Import با مسیر `src/...` باعث خطای Build شد. روی مک حروف بزرگ/کوچک نام فایل هم مهم است (خطای `UNRESOLVED_IMPORT` برای `authStore.js`).
- کاربر Backend را خودش نوشته و برای تست Frontend مجبور است مرورگر را دستی تست کند؛ برای هر فاز یک **چک‌لیست کوتاه تست مرورگر** بده (ساختار و محتوا جدا: اول `npm run build` و مسیرها، بعد رفتار واقعی).
- کاربر پاسخ کوتاه و کد کامل آماده‌ی کپی می‌خواهد؛ وقتی می‌گوید «کوتاه» یا «یه خط»، دقیقاً همان. اگر نصب پکیج لازم نیست، همین را صریح بگو.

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
| فرمت مختصات به Backend | `{"latitude": ..., "longitude": ...}` — دقیقاً همان چیزی که `PointInputSerializer` در `apps/intent` و `apps/matching` و `apps/settlement` قبول می‌کند |
| Auth | JWT (`rest_framework_simplejwt`) — توکن هم برای REST هم برای WebSocket (از Query String) |
| State | **Zustand** (با `persist` برای Auth) — Redux لازم نیست |
| Realtime | WebSocket خام از طریق Django Channels، نه Socket.IO یا سرویس ثالث |
| جهت صفحات | فارسی و RTL (`dir="rtl"`)؛ فیلدهای عددی/شماره‌تلفن/رمز با `dir="ltr"`؛ کانتینر نقشه `dir="ltr"` |
| قوانین تجاری | **هیچ قانونی (سقف تخفیف، ساعت/منطقه‌ی ممنوع، سهمیه، قیمت) در Frontend تکرار نمی‌شود**؛ همه از Backend می‌آید و پیام خطای Backend نمایش داده می‌شود |

یادداشت: سند قبلی به یک `MapPicker.jsx` اولیه (کلیک‌محور) اشاره می‌کرد؛ چنین فایلی **وجود ندارد** و `FixedCenterMapPicker` از صفر نوشته شد.

---

## 3. Stack

```text
React (Vite 8)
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
Phase 2 — نقشه (Fixed-Center + Nominatim + OSRM)       ✅
Phase 3 — Driver Flow (+ فرم «درخواست راننده شدن»)      ✅
Phase 4 — Passenger Flow                               ⏭️
Phase 5 — WebSocket / Realtime Integration
Phase 6 — Trip Lifecycle + Payment + SOS
Phase 7 — Admin Panel (حداقلی، شامل بررسی درخواست‌های راننده)
Phase 8 — Polish نهایی (UI/UX، انیمیشن، Responsive)
```

---

## 5. ساختار فعلی پروژه (`frontend/`)

```text
src/
├── components/
│   ├── common/
│   │   └── ui.js                    ← استایل‌های مشترک: page, card, field, btn(), toman()
│   ├── auth/
│   │   └── ProtectedRoute.jsx
│   ├── map/
│   │   ├── FixedCenterMapPicker.jsx
│   │   ├── AddressSearch.jsx
│   │   └── RoutePreviewMap.jsx
│   ├── driver/
│   │   ├── DriverApplyForm.jsx
│   │   ├── IntentCreateFlow.jsx
│   │   └── IntentWaiting.jsx
│   ├── auction/    (خالی — Phase 4)
│   ├── trip/       (خالی — Phase 6)
│   └── safety/     (خالی — Phase 6)
├── pages/
│   ├── LandingPage.jsx
│   ├── MapTestPage.jsx              ← موقت (/map-test)
│   ├── auth/       LoginPage.jsx, AdminLoginPage.jsx
│   ├── driver/     DriverHome.jsx
│   └── passenger/  PassengerHome.jsx
├── services/
│   ├── api/        client.js
│   ├── auth/       authStore.js, authApi.js
│   ├── driver/     driverApi.js
│   ├── map/        geo.js
│   └── realtime/   (خالی — Phase 5)
├── hooks/
└── utils/          phone.js, roles.js
```

`.env` در ریشه‌ی `frontend/`:

```bash
VITE_API_URL=http://localhost:8000
```

⚠️ `VITE_API_URL` فقط آدرس سرور است، **بدون** `/api`. پیشوند `/api/...` در خود مسیرهای سرویس‌ها می‌آید؛ اگر `/api` در `VITE_API_URL` هم باشد دوبار تکرار می‌شود. همین‌طور در `authApi.js` از `BASE = '/api/accounts'` + مسیر نسبی استفاده می‌شود (پیشوند را دوبار ننویس).

Routeهای فعلی `App.jsx`:

```text
/              → LandingPage
/login         → LoginPage (OTP)
/admin/login   → AdminLoginPage
/map-test      → MapTestPage (موقت)
/passenger     → PassengerHome   (ProtectedRoute roles=['passenger'])
/driver        → DriverHome      (ProtectedRoute roles=['driver'])
/admin         → AdminPlaceholder (ProtectedRoute roles=['admin'], loginPath='/admin/login')
*              → Navigate به /
```

---

## 6. Phase 1 — Authentication (انجام شد)

### 6.1 فایل‌ها

| فایل | کار |
|---|---|
| `services/api/client.js` | Axios instance مرکزی + interceptorها + `getErrorMessage(error)` |
| `services/auth/authStore.js` | Zustand با `persist` (کلید localStorage: `hamsuo-auth`) |
| `services/auth/authApi.js` | `register`, `requestOtp`, `verifyOtp`, `passwordLogin`, `getMe` |
| `components/auth/ProtectedRoute.jsx` | گارد مسیر بر اساس `roles` و `loginPath` |
| `pages/auth/LoginPage.jsx` | ورود مسافر/راننده با OTP (ثبت‌نام خودکار شماره‌ی جدید) |
| `pages/auth/AdminLoginPage.jsx` | ورود ادمین با شماره + رمز |
| `pages/LandingPage.jsx` | صفحه‌ی اول با دکمه‌ی ورود |
| `utils/phone.js` | `normalizePhone` (ارقام فارسی/عربی → انگلیسی)، `isValidPhone` (`^09\d{9}$`) |
| `utils/roles.js` | `homePath(role)` → `/driver` / `/passenger` / `/admin` |

### 6.2 Auth Store

```js
{ access, refresh, userId, role, user,
  setSession({access, refresh, user, role}),  // role را lowercase می‌کند
  setUser(user),
  setRole(role),                               // برای بروزرسانی نقش بعد از تأیید راننده
  logout() }
```

### 6.3 رفتار Axios Client

- `baseURL` از `import.meta.env.VITE_API_URL`.
- هدر `Authorization: Bearer <access>` روی همه‌ی ریکوئست‌ها **به‌جز** مسیرهای شامل `/auth/`.
- روی ۴۰۱ در مسیرهای غیر `/auth/`: `logout()` و ریدایرکت به `/login` (یا `/admin/login` اگر مسیر فعلی با `/admin` شروع شود).
- ۴۰۱ روی خود `/auth/*` یعنی رمز/کد اشتباه است و ریدایرکت نمی‌کند.
- `getErrorMessage(error)` → رشته‌ی فارسی قابل‌نمایش از `detail` یا اولین خطای اولین فیلد (برای `non_field_errors` هم درست کار می‌کند).

### 6.4 قرارداد Auth بک‌اند

همه‌ی مسیرها زیر `api/accounts/` هستند (`path("api/accounts/", include("apps.accounts.urls"))`).

| Endpoint | Method | Auth | Body | پاسخ |
|---|---|---|---|---|
| `auth/register/` | POST | بدون | `{phone_number}` | 201 `{message, user}`؛ شماره‌ی تکراری → 400 |
| `auth/otp/request/` | POST | بدون | `{phone_number}` | 200 `{detail}`؛ شکست → 400 `{detail}` |
| `auth/otp/verify/` | POST | بدون | `{phone_number, otp}` (دقیقاً ۶ کاراکتر) | 200 `{user: <id>, role, refresh, access}`؛ کد غلط → 401 |
| `auth/password/login/` | POST | بدون | `{phone_number, password}` | همان پاسخ بالا؛ اشتباه → 401 |
| `me/` | GET | JWT | — | `UserSerializer` (id, phone_number, role, first_name, last_name, birth_date, gender, is_phone_verified, is_active, profileها) |
| `me/` | PATCH | JWT | first_name, last_name, birth_date, gender | `UserSerializer` |

نکات:
- JWT payload شامل `user_id`, `phone_number`, `role` است.
- پاسخ Login فیلد `user` را به‌صورت **ID** برمی‌گرداند؛ اطلاعات کامل از `GET me/` می‌آید.
- Passenger/Driver فقط با OTP؛ Admin با شماره + رمز (اگر نقش ادمین نباشد، «فقط برای مدیر»).
- در `LoginPage` اگر `otp/request/` با ۴۰۰ شکست بخورد، Frontend فرض می‌کند شماره جدید است، `register` و دوباره OTP. **اگر کاربر `apps/accounts/authentication/otp.py` را بدهد، این منطق باید با رفتار واقعی تطبیق داده شود.**
- Endpoint **Refresh Token** در `urls.py` اکانت‌ها دیده نشد؛ فعلاً ۴۰۱ = خروج کامل.
- **CORS:** `http://localhost:5173` باید در `CORS_ALLOWED_ORIGINS` بک‌اند باشد.

### 6.5 اتصال WebSocket (برای Phase 5)

```
ws://<host>/ws/realtime/?token=<JWT>
```

---

## 7. Phase 2 — نقشه (انجام شد)

### 7.1 فایل‌ها

| فایل | کار |
|---|---|
| `services/map/geo.js` | `searchAddress(q, signal)` (Nominatim، `accept-language=fa`، `countrycodes=ir` — ثابت `COUNTRY`)، `reverseGeocode(point, signal)`، `getRoute(origin, destination, signal)` → `{distanceKm, durationMin, positions: [[lat,lng],...]}` (ترتیب GeoJSON برعکس شده) |
| `components/map/FixedCenterMapPicker.jsx` | نقشه با سنجاق ثابت CSS وسط؛ پراپ‌ها: `initialCenter`, `zoom`, `target` (با تغییر آبجکت، `flyTo`)، `onChange`، `height`، `label`، `color`. خروجی `{latitude, longitude}` (۶ رقم اعشار) بعد از `moveend` و یک بار موقع mount. آدرس نقطه با Reverse Geocode و Debounce حدود ۸۰۰ms در پایین نشان داده می‌شود. ثابت export‌شده‌ی `TEHRAN` مرکز پیش‌فرض است. |
| `components/map/AddressSearch.jsx` | جستجوی آدرس با Debounce ۸۰۰ms (حداقل ۳ حرف) و Dropdown نتایج؛ `onSelect({label, latitude, longitude})` |
| `components/map/RoutePreviewMap.jsx` | نمایش مسیر با `Polyline` + دو `CircleMarker` (سبز مبدأ، قرمز مقصد) و `fitBounds`. عمداً از `Marker` پیش‌فرض Leaflet استفاده نمی‌شود (آیکن‌هایش با Bundler مشکل دارد). |
| `pages/MapTestPage.jsx` | صفحه‌ی تست موقت `/map-test` (مبدأ → مقصد → مسیر + JSON بدنه‌ی Backend) |

### 7.2 نکات فنی

- CSS لیفلت (`leaflet/dist/leaflet.css`) در خود کامپوننت‌ها Import می‌شود و ارتفاع کانتینر صریح است. کانتینر نقشه `isolation: isolate` دارد تا z-indexهای Leaflet روی Dropdown و بقیه‌ی UI نیفتد.
- Nominatim: مرورگر اجازه‌ی ست کردن `User-Agent` نمی‌دهد؛ برای دمو `Referer` خودکار کافی است. Rate Limit حدود ۱ ریکوئست در ثانیه (به همین دلیل Debounce). برای Production باید Self-host شود.
- OSRM Demo عمومی فقط برای تست/دمو مجاز است.
- مرکز پیش‌فرض تهران است و جستجو روی ایران محدود شده (برای تغییر، `TEHRAN` و `COUNTRY` را عوض کن).

---

## 8. Phase 3 — Driver Flow (انجام شد)

### 8.0 درخواست راننده شدن

همه‌ی کاربران جدید **Passenger** هستند. برای راننده شدن فرم زیر پر می‌شود و Admin تأیید می‌کند. تا قبل از تأیید، Role عوض نمی‌شود.

```
POST /api/accounts/driver/apply/
Auth: JWT, IsPassenger
Body: { national_id (دقیقاً ۱۰ رقم), license_number, vehicle_plate, vehicle_model, vehicle_color }

Response 201: { id, national_id, license_number, vehicle_plate, vehicle_model,
                vehicle_color, status, rejection_reason, created_at, updated_at }
// 400 {detail} در خطاهای Service؛ DriverApplication رابطه‌ی OneToOne با User دارد (درخواست تکراری خطا می‌دهد)
```

- `DriverApplication.Status`: `pending` (در انتظار بررسی) / `approved` (تأیید شده) / `rejected` (رد شده)؛ `rejection_reason` متن اختیاری.
- **Endpoint «وضعیت درخواست خودم» وجود ندارد** (در `urls.py` نیست)، پس بعد از رفرش وضعیت `pending/rejected` در UI قابل نمایش نیست؛ فقط تأیید نهایی با تغییر نقش مشخص می‌شود. اگر کاربر چنین Endpointی دارد یا بساز، فرم را به آن وصل کن.
- در `PassengerHome` هنگام mount، `GET me/` صدا زده می‌شود و `setUser` + `setRole(me.role)`؛ اگر ادمین درخواست را تأیید کرده باشد، نقش `driver` می‌شود و `ProtectedRoute` خودکار به `/driver` می‌برد.
- ⚠️ JWT قدیمی (با Claim نقش `passenger`) می‌ماند. برای REST مشکلی ندارد (کاربر از DB خوانده می‌شود)، ولی اگر در Phase 5 اتصال WebSocket نقش را از توکن بخواند و رد کند، باید یک بار خروج و ورود مجدد انجام شود (یا Refresh اگر موجود باشد).

### 8.1 پیش‌نمایش قیمت

```
POST /api/settlement/fare-preview/
Auth: JWT, IsDriverOrPassenger        ← هر دو نقش می‌توانند صدا بزنند (نه فقط Driver)
Body: { origin: {latitude, longitude}, destination: {latitude, longitude} }

Response 200: { distance_km, fare_per_km, base_fare, max_discount_percent }
Response 400: { detail: "<پیام فارسی>" }   // EligibilityError: ساعت/منطقه‌ی ممنوع و ...
```

- `max_discount_percent` = سقف نهایی تخفیف؛ اسلایدر UI فقط تا همین مقدار (اعشاری) می‌رود.
- `PointInputSerializer` در settlement اعتبارسنجی بازه‌ی lat/lng ندارد؛ در `intent` دارد.
- پیش‌نمایش فقط یک بار موقع ورود به مرحله‌ی جزئیات گرفته می‌شود. بعد از تغییر Policy در بک‌اند، کاربر باید صفحه را رفرش کند و مسیر را دوباره تأیید کند.
- «قیمت تقریبی برای مسافر» در UI فقط یک تخمین است (`base_fare × (1 − discount/100)`)؛ قیمت واقعی را Backend (`calculate_fare`) حساب می‌کند و بعد از ثبت در `final_price` می‌آید.
- واحد پول: **تومان**. مقادیر Decimal (`discount_percent`, `final_price`, ...) ممکن است به‌صورت **رشته** برسند؛ همیشه `Number(...)` بزن. نمایش با `toman()` (`toLocaleString('fa-IR')`).

### 8.2 ثبت مسیر + تخفیف

```
POST /api/intent/create/
Auth: JWT, IsDriver
Body: { origin, destination, discount_percent (float, >0), duration_minutes (اختیاری، int ≥ 1) }

Response 201: DriverIntent (ساختار در 8.4)
```

پشت صحنه: Create → Lock Destination → Eligibility → Activate Intent → Create Auction (`create_and_activate_intent`). خطاها `BusinessLogicError` (زیرکلاس APIException) هستند و DRF پاسخ مناسب می‌دهد. مبدأ = مقصد → خطای Serializer (`non_field_errors`).

### 8.3 Intent فعلی و لغو

```
GET  /api/intent/me/       → 200 DriverIntent | 404 {detail: "Intent فعالی یافت نشد."}
POST /api/intent/cancel/   → Body خالی؛ 200 DriverIntent لغوشده | 404 {detail: "Intent فعالی برای لغو کردن یافت نشد."}
POST /api/intent/complete/ → Body {intent_id}؛ (Endpoint موجود، فعلاً در Frontend استفاده نشده)
POST /api/intent/admin/list/ → فقط Admin؛ Body {page, page_size}؛ پاسخ {count, page, page_size, results}
```

### 8.4 ساختار `DriverIntent` (خروجی `DriverIntentSerializer`)

```json
{
  "id": "<uuid>", "driver_id": "<uuid>",
  "origin_point": "SRID=4326;POINT (...)", "destination_point": "SRID=4326;POINT (...)",
  "status": "<مقدار خام — برچسب فارسی/مقادیر Status مدل Intent هنوز دیده نشده>",
  "locked_at": "...", "locked_destination": {"locked_point": "...", "locked_at": "..."},
  "discount_percent": null | "10.00", "final_price": null | "126360.00",
  "created_at": "...", "updated_at": "..."
}
```

`discount_percent` و `final_price` فقط وقتی Auction ساخته شده پر هستند، وگرنه `null`. `final_price` = فاصله × `fare_per_km` × (1 − تخفیف)، گردشده به ۲ رقم.

### 8.5 موتور Policy (فقط Backend — Frontend فقط نتیجه را نشان می‌دهد)

- **`PolicySetting`**: کلید/مقدار عددی (حداقل امتیاز راننده، سهمیه‌ی روزانه، آستانه‌های Matching، `fare_per_km` و ...) با پیش‌فرض‌ها در `defaults.py`.
- **`DiscountCap`**: سقف تخفیف سراسری؛ اگر چند تا فعال باشد کمترین اعمال می‌شود.
- **`RegionRule`**: `free` / `limited` (با `max_discount_percent`) / `blocked`؛ `boundary` به‌صورت GeoJSON با مختصات `[lng, lat]`.
- **`TimeWindow`**: `allowed` / `blocked`، `days_of_week` (0=دوشنبه … 6=یکشنبه؛ خالی = همه‌ی روزها)، می‌تواند از نیمه‌شب رد شود، می‌تواند سراسری یا وابسته به یک RegionRule باشد. `blocked` همیشه بر `allowed` غلبه دارد و اگر حتی یک `allowed` فعال وجود داشته باشد، حراج فقط داخل آن‌ها مجاز است.
- **سقف نهایی تخفیف** = کمترین مقدار بین `DiscountCap`های فعال و سقف منطقه‌ی `limited`.
- موقع `create_auction`: Intent باید `ACTIVE` باشد و Auction قبلی نداشته باشد؛ تخفیف نباید از سقف بیشتر یا ≤ ۰ باشد (پیام فارسی «تخفیف نمی‌تواند بیشتر از X٪ باشد.»)؛ سهمیه‌ی روزانه‌ی راننده چک و مصرف می‌شود؛ مدت پیش‌فرض Auction از Policy می‌آید؛ سپس `_broadcast_new_offer` (Event `offer.new` برای مسافران).
- ساعت یا منطقه‌ی ممنوع: هم در `fare-preview` (400) و هم موقع ثبت چک می‌شود. فرانت پیام را نشان می‌دهد و دکمه‌ی «ثبت مسیر» غیرفعال می‌ماند.
- Frontend فعلاً مناطق ممنوع را روی نقشه نشان نمی‌دهد (Endpoint لیست مناطق دیده نشده).
- یک بار «سقف تخفیف تغییر نمی‌کند» گزارش شد؛ علت: `DiscountCap` فعالِ سراسری ۳۰٪ بود و ویرایش روی آن ذخیره نشده بود. اگر دوباره پیش آمد، اول `DiscountCap` و `RegionRule` فعال را در Django shell ببین.

### 8.6 فایل‌های Phase 3

| فایل | کار |
|---|---|
| `services/driver/driverApi.js` | `applyForDriver`, `farePreview`, `createIntent`, `getMyIntent`, `cancelIntent` |
| `components/driver/DriverApplyForm.jsx` | فرم درخواست راننده شدن؛ کد ملی ۱۰ رقمی سمت کلاینت چک می‌شود (ارقام فارسی نرمال می‌شوند) |
| `pages/passenger/PassengerHome.jsx` | پنل مسافر (فعلاً فقط اطلاعات پایه + فرم راننده شدن + خروج) |
| `components/driver/IntentCreateFlow.jsx` | مبدأ → مقصد (نقشه Fixed-Center + جستجو) → جزئیات: مسیر، مسافت، کرایه‌ی پایه، اسلایدر تخفیف، مدت اعتبار اختیاری، «ثبت مسیر» |
| `components/driver/IntentWaiting.jsx` | «در انتظار مسافر»: وضعیت، تخفیف، قیمت نهایی، دکمه‌ی «بروزرسانی وضعیت» (دستی) و «لغو مسیر» |
| `pages/driver/DriverHome.jsx` | `GET intent/me/` موقع mount: 404 → فرم ثبت، وگرنه صفحه‌ی انتظار؛ پیام‌های لغو/منقضی بالای صفحه |
| `components/common/ui.js` | استایل‌ها و `toman()` |

در Phase 5 دکمه‌ی «بروزرسانی وضعیت» با Eventهای `auction.expired` / `auction.accepted` جایگزین (یا تکمیل) شود. مقدار خام `status` را اگر کاربر `models.py` اپ intent را بدهد با برچسب فارسی نشان بده.

### 8.7 چک‌لیست تست مرورگر (Phase 2 و 3)

**ساختار:** `npm run build` بدون خطا؛ `/passenger` و `/driver` بدون لاگین → `/login`.

**محتوا:**
1. `/map-test`: کشیدن نقشه → سنجاق بالا می‌آید و مختصات/آدرس بعد از ساکن شدن عوض می‌شود؛ جستجوی آدرس و پرواز؛ مبدأ → مقصد → مسیر با مسافت/زمان و JSON `{origin, destination}`؛ در Network فقط یک ریکوئست Nominatim بعد از هر مکث.
2. مسافر جدید → `/passenger` → کد ملی ۹ رقمی خطای کلاینت می‌دهد؛ فرم درست «ثبت شد»؛ ثبت دوباره خطای بک‌اند.
3. تأیید ادمین (با curl، چون پنل در Phase 7 است):
```bash
BASE=http://localhost:8000/api/accounts
H='Content-Type: application/json'
curl -s -X POST $BASE/auth/password/login/ -H "$H" -d '{"phone_number":"<admin>","password":"<pass>"}'
curl -s -X POST $BASE/admin/driver-applications/ -H "$H" -H "Authorization: Bearer <access>" -d '{}'
curl -s -X POST $BASE/admin/driver-applications/review/ -H "$H" -H "Authorization: Bearer <access>" -d '{"application_id":"<id>","status":"approved"}'
```
بعد رفرش `/passenger` → خودکار `/driver`.
4. راننده: مبدأ/مقصد → مرحله‌ی جزئیات با مسافت، کرایه و اسلایدر (سقف = `max_discount_percent`). در Network: `fare-preview` و `intent/create` با `discount_percent` عددی.
5. «ثبت مسیر» → «در انتظار مسافر»؛ رفرش صفحه همچنان همان صفحه؛ «لغو مسیر» → برگشت به انتخاب مسیر با پیام.
6. Policy: `TimeWindow` بلاک‌شده (سراسری) یا `RegionRule` با `blocked` دور مبدأ → پیام خطا و دکمه‌ی غیرفعال؛ سهمیه‌ی روزانه روی ۱ → ثبت دوم خطا.

---

## 9. Phase 4 — Passenger Flow (مرحله‌ی بعدی)

**پیش از شروع از کاربر بخواه:** `apps/auction/views.py` و `apps/matching/views.py` (و در صورت نیاز `serializers.py` هرکدام) — برای Body دقیق Accept/Reject، خطاها و اینکه آیا Endpointی برای «درخواست فعلی مسافر» (بازیابی وضعیت بعد از Refresh) وجود دارد.

قابل استفاده‌ی مجدد: `FixedCenterMapPicker`, `AddressSearch`, `RoutePreviewMap`, `ui.js`, `getRoute`. `fare-preview` برای مسافر هم مجاز است (`IsDriverOrPassenger`) اگر نمایش کرایه‌ی تقریبی لازم شد. `PassengerHome` فعلاً فقط شامل اطلاعات پایه و فرم راننده شدن است و باید جریان درخواست سفر به آن اضافه شود.

### 9.1 ثبت درخواست سفر

```
POST /api/matching/request/
Auth: IsPassenger
Body: { origin: {latitude, longitude}, destination: {latitude, longitude} }

Response 201 (بدون Match):
{ "id", "passenger_id", "origin_point": "SRID=4326;POINT (...)", "destination_point": "...",
  "status": "no_match", "matches": [], "created_at", "updated_at" }

Response 201 (با Match):
{ "id", "status": "matched",
  "matches": [
    { "id": "<offer_id>", "auction_id", "driver_id", "compatibility_score": 0.94,
      "status": "pending", "final_price": 126360, "discount_percent": 10,
      "created_at", "updated_at" }
    // ممکن است چند Match هم‌زمان باشد — کارت‌های قابل‌مقایسه (نه فقط یکی)
  ],
  "created_at", "updated_at" }
```

⚠️ `matches` یک آرایه است؛ مسافر می‌تواند بین چند راننده یکی را انتخاب کند (مثل اسنپ).

### 9.2 Accept / Reject یک پیشنهاد

Body دقیق (کدام `id` — احتمالاً `auction_id`) مشخص نیست؛ از `apps/auction/views.py` بخوان، حدس نزن.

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
| `auction.accepted` | Driver | `{auction_id, trip_id}` | برو به صفحه Trip، با `trip_id` یک `GET` بزن |
| `trip.started` | Passenger | `{trip_id}` | با `trip_id` یک `GET` بزن، صفحه را به «سفر در حال انجام» عوض کن |
| `trip.completed` | Driver + Passenger | `{trip_id, final_fare}` (فقط برای Passenger) | صفحه را به «سفر تمام شد» ببر، مبلغ نهایی را نشان بده |
| `sos.activated` | Admin فقط | `{sos_id, trip_id, note}` | (فقط پنل Admin) |
| `sos.resolved` | Passenger که SOS زده + Admin | `{sos_id}` | پیام «وضعیت اضطراری حل شد» |

**قانون مهم:** فقط `offer.new` داده کافی برای نمایش مستقیم دارد. بقیه Eventها فقط شناسه می‌فرستند — بعدش یک `GET` تکمیلی بزن (مثلاً `GET /api/trip/current/`).

⚠️ **محدودیت:** اگر کاربر آفلاین باشد، پیام گم می‌شود (Persistent نیست). بعد از هر Reconnect یا Refresh حتماً `GET` وضعیت فعلی بزن (`GET /api/intent/me/` برای راننده یا معادل مسافر).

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

ZarinPal Sandbox فعال است؛ Flow کامل (Authority → StartPay → Callback → Verify) را از کاربر بخواه مستند/کد دقیق آن (Redirect URL، صفحه Callback) را بفرستد.

### 11.3 SOS

```
POST /api/safety/sos/
Body: { "trip_id": "UUID", "note": "...",
        "location": { "type": "Point", "coordinates": [longitude, latitude] }  // اختیاری }
```

---

## 12. Phase 7 — Admin Panel (حداقلی)

فقط برای دمو کافی است:
- لیست SOSهای فعال (`POST /api/safety/admin/sos/list/`) + Resolve
- لیست Tripها (`get_admin_trip_report` — Endpoint دقیقش را از کاربر بخواه)
- بررسی درخواست‌های راننده شدن:

```
POST /api/accounts/admin/driver-applications/
Body: {"page": 1, "page_size": 20}
Response: {"count": N, "page": 1, "page_size": 20, "results": [DriverApplication...]}

POST /api/accounts/admin/driver-applications/review/
Body: {"application_id": "<uuid>", "status": "approved" | "rejected", "rejection_reason": "..."}
// rejection_reason برای rejected اجباری است
Response 200: DriverApplication به‌روزشده | 404 اگر پیدا نشد
```

- کاربران (اختیاری):

```
GET  /api/accounts/admin/users/?role=driver&search=0939&page=1&page_size=20   (Query String!)
POST /api/accounts/admin/users/detail/   Body: {"user_id": "<uuid>"}
```

- لیست Intentها (اختیاری): `POST /api/intent/admin/list/` با Body `{page, page_size}`؛ هر آیتم شامل `driver_phone_number`, `driver_full_name`, `origin`/`destination` به‌صورت `{latitude, longitude}`, `status`, `discount_percent`, `final_price`.

قرارداد Pagination لیست‌های Admin در سند اولیه:

```
Request:  {"page": 1, "page_size": 20}
Response: {"page": 1, "page_size": 20, "total": 100, "results": [...]}
```

⚠️ **ناسازگاری‌های شناخته‌شده (بک‌اند را تغییر نده، فقط در Frontend هندل کن):**
- Pagination اکانت‌ها (`driver-applications`, `admin/users`) و Intent (`intent/admin/list`) فیلد **`count`** برمی‌گردانند، نه `total`. برای هر Endpoint جدید قبل از فرض، پاسخ واقعی را چک کن.
- `admin/users/` با **Query String** (GET) کار می‌کند، نه Body.

---

## 13. Phase 8 — Polish

- Loading/Skeleton States برای هر Request
- انیمیشن ورود/خروج کارت‌های `offer.new`/`offer.gone` (افکت «زنده بودن»)
- Responsive (حداقل موبایل، چون کاربر واقعی روی موبایل استفاده می‌کند)
- Dark/Light یا حداقل یک تم رنگی منسجم — برای ارائه به شرکت بزرگ ظاهر مهم است
- ظاهر فعلی همه‌ی صفحه‌ها عمداً ساده (استایل inline و `components/common/ui.js`) است و باید با یک سیستم طراحی یکپارچه جایگزین شود
- Code-splitting (lazy import) صفحه‌های نقشه برای رفع هشدار حجم Bundle
- حذف `/map-test` و بازبینی `npm audit`

---

## 14. قوانینی که نباید بشکنند

```text
- Backend را بازنویسی نکن؛ فقط مصرف‌کننده API باش
- قوانین تجاری (سقف تخفیف، ساعت/منطقه ممنوع، سهمیه، قیمت) را در Frontend تکرار نکن؛ از Backend بخوان و پیام خطایش را نشان بده
- مبلغ پرداخت را هیچ‌وقت از Frontend محاسبه/ارسال نکن — همیشه از Backend بخوان
- notify_* Eventها را به‌عنوان تنها منبع Truth استفاده نکن — بعد از هر Event محدود (غیر از offer.new)، حتماً GET تکمیلی بزن
- سرورهای رایگان Nominatim/OSRM را فقط برای دمو/توسعه استفاده کن؛ قبل از هر ادعای Production به کاربر یادآوری کن باید Self-host شوند
- هر فاز را کامل و تست‌شده تحویل بده قبل از رفتن به فاز بعد
- مسیرهای API را با BASE + مسیر نسبی بنویس؛ پیشوند را دوبار تکرار نکن؛ Importها نسبی باشند
- مقادیر Decimal بک‌اند ممکن است رشته باشند؛ قبل از محاسبه/نمایش Number() بزن
- خروجی کوتاه و آماده‌ی استفاده بده؛ کاربر ترجیح می‌دهد کد کامل و قابل‌کپی بگیرد و بک‌اند خودش را می‌داند
- برای هر فاز، ساختار (Build/مسیرها) و محتوا (رفتار واقعی) را جدا تست کن (روند Validation-first کاربر)
- هر جا جزئیات دقیق یک API کم بود، از کاربر فایل مربوطه را بخواه؛ حدس نزن و فرض‌هایت را صریح اعلام کن
```

---

## 15. چه چیزهایی را باید از کاربر بپرسی (حدس نزن)

```text
- apps/auction/views.py (+ serializers)  → Body دقیق Accept/Reject (Phase 4)
- apps/matching/views.py (+ serializers) → خطاها، لغو، و Endpoint «درخواست فعلی مسافر» برای بازیابی بعد از Refresh (Phase 4)
- apps/intent/models.py                  → مقادیر Status برای برچسب فارسی (اختیاری)
- apps/accounts/authentication/otp.py    → رفتار OTP برای شماره‌ی ثبت‌نام‌نشده؛ Refresh Token هست یا نه
- ZarinPal Flow / Callback               → Phase 6
- Endpoint گزارش Trip برای Admin         → Phase 7
- Endpoint وضعیت درخواست راننده شدن توسط خود کاربر (اگر وجود دارد)
- Endpoint لیست مناطق/پنجره‌های ممنوع (اگر بخواهیم روی نقشه نشان دهیم)
- preview_fare و check_auction_allowed (settlement/auction services) و defaults.py → فقط اگر لازم شد قوانین Policy را دقیق‌تر توی UI توضیح بدهیم
```

---

## 16. جمع‌بندی یک‌خطی

```text
Frontend یک اپلیکیشن React (پوشه‌ی frontend/) با Leaflet/OpenStreetMap (رایگان، مرکز-ثابت مثل اسنپ) است
که روی Backend کامل Hamsuo (Django+DRF+Channels) سوار می‌شود.
Phase 0 تا 3 انجام شده (Auth با OTP/Password، Landing، نقشه، جریان راننده شامل درخواست راننده شدن،
پیش‌نمایش قیمت، ثبت/لغو Intent با Policy از Backend). مرحله‌ی بعد Phase 4 (Passenger Flow)؛ ابتدا
apps/auction/views.py و apps/matching/views.py را از کاربر بگیر.
ترتیب: Passenger Flow → WebSocket → Trip/Payment/SOS → Admin → Polish.
هیچ قانون تجاری‌ای را در Frontend تکرار نکن و جزئیات ناشناخته‌ی API را حدس نزن.
```