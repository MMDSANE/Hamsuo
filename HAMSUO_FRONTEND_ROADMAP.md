# HAMSUO Frontend Roadmap (نسخه‌ی ۵ — بعد از Phase 6)

## Handoff Note

این سند برای یک Agent یا Developer جدید نوشته شده تا توسعه Frontend را از جایی که متوقف شده ادامه دهد، بدون اینکه کاربر مجبور باشد تصمیمات قبلی را دوباره توضیح دهد.

**Backend کامل است** (Django + DRF + PostGIS + Celery + Django Channels) — این سند فقط Frontend را پوشش می‌دهد. Backend را دوباره نساز و APIهای موجود را تغییر نده مگر با تأیید صریح کاربر (استثنا: پیشنهادهای مشخص‌شده در بخش ۱۲ که کاربر خودش اعمال می‌کند).

اگر به جزئیات دقیق یک Endpoint نیاز داشتی که اینجا نیست، به کاربر بگو کدام فایل Backend (مثلاً `apps/<app>/views.py` یا `serializers.py`) را بفرستد — **حدس نزن**.

---

## 0. وضعیت فعلی (اول این بخش را بخوان)

```text
Phase 0 — Setup پروژه                           ✅
Phase 1 — Authentication (+ Landing)            ✅
Phase 2 — نقشه (Fixed-Center)                   ✅
Phase 3 — Driver Flow                           ✅
Phase 4 — Passenger Flow                        ✅ (تست شد)
Trip (current/start/complete/cancel) + TripGate ✅ (تست شد)
Design System (ui.js + MapShell)                ✅
Phase 5 — WebSocket / Realtime                  ✅ (تست شد)
Phase 6 — Payment (ZarinPal) + SOS              ✅ کد تحویل شد (کاربر در حال تست مرورگر)
Phase 7 — Admin Panel                           ⏭️ مرحله‌ی بعدی
Phase 8 — Polish                                ⏳
```

**باگ‌های حل‌شده:** خطای Accept «PassengerRequest در وضعیت cancelled قابل قبول نیست» را کاربر خودش در بک‌اند رفع کرد (دیگر پیگیری لازم نیست).

**چیزهایی که باید چک شوند (اگر مطمئن نیستی در کد کاربر ببین / بپرس):**
- `IntentCreateFlow.jsx`: سقف تخفیف **اعشاری** — `maxD = Number(preview.max_discount_percent)`، شرط `maxD > 0`، اسلایدر `min={Math.min(1, maxD)} max={maxD} step={0.5}`، مقدار اولیه `Math.min(10, cap)`.
- `OffersStep.jsx`: بعد از Accept موفق `window.dispatchEvent(new Event('hamsuo:refresh-trip'))` + هندلرهای `offer.new` / `offer.gone`.
- `IntentWaiting.jsx`: هندلر `useRealtimeEvent('auction.expired', ...)`.
- Backend: تغییرات `apps/trip/serializers.py` (بخش ۱۲)، و اصلاحات settlement (بخش ۱۱.۱) و ری‌استارت سرور.
- `/map-test` ابزار تست موقت و عمومی است؛ قبل از تحویل حذف شود.
- ماژول settings در ASGI: کیس `Hamsuo` در برابر `hamsuo` روی Linux مشکل می‌سازد (فقط موقع دیپلوی).

**نکات محیط پروژه:**
- پروژه در پوشه‌ی `frontend/` داخل مونوریپوی `Hamsuo` است.
- Vite 8 (rolldown) + React. پکیج‌ها: `react-router-dom`, `axios`, `leaflet`, `react-leaflet`, `zustand`. تا اینجا پکیج جدیدی لازم نشده.
- `npm audit` یک آسیب‌پذیری شدت بالا نشان می‌دهد (بررسی نشده). هشدار Chunk بزرگ‌تر از ۵۰۰kB فقط هشدار است (Phase 8: lazy import).
- **Importها همیشه نسبی** (`'../../services/map/geo'`)؛ مسیر `src/...` باعث خطای Build شد. روی مک حروف بزرگ/کوچک نام فایل مهم است.
- **کاربر (MMDSANE)** بک‌اند‌کار و فارسی‌زبان است؛ جواب مستقیم و کوتاه، کد **کامل و آماده‌ی کپی**، حداقل رفت‌وبرگشت. وقتی می‌گوید «کوتاه» یا «یه خط»، دقیقاً همان. اگر ویرایش‌های تکه‌تکه گیج‌کننده شد، **فایل کامل** جایگزین بده (برای `App.jsx`, `TripGate.jsx`, `TripEnded.jsx` همین‌طور شد). کاربر خودش صفحه‌ها را استایل می‌کند و فایل نهایی را می‌فرستد؛ در این صورت **روی فایل خودش** کار کن، نه نسخه‌ی قبلی خودت.
- روند هر فاز: ۱) فایل‌های Backend مربوطه را بخواه ۲) کد کامل بده ۳) چک‌لیست تست مرورگر **دوبخشی** (اول ساختار: `npm run build` و مسیرها؛ بعد محتوا: رفتار واقعی) ۴) بعد از تأیید فاز بعد.
- اگر نصب پکیج لازم نیست، صریح بگو.
- ⚠️ پیشوند Safety در `urls.py` اصلی پروژه به‌صورت **`api/safty/`** (با همین املا) گفته شد؛ ثابت `BASE` در `safetyApi.js` را در صورت تفاوت تطبیق بده.

---

## 1. هدف

Frontend **کامل و قابل‌ارائه** (نه MVP سریع) برای ارائه به شرکت‌های حمل‌ونقل بزرگ ایرانی (شبیه اسنپ/تپسی): UI حرفه‌ای، هر دو نقش Driver و Passenger، Realtime واقعی، صفحات Trip، Payment، SOS.

مفهوم محصول: «حراج معکوس» — راننده مقصد خود را قفل می‌کند و صندلی‌های خالی را با تخفیف به مسافران سازگار عرضه می‌کند.

---

## 2. تصمیمات از پیش گرفته‌شده — تغییر نده مگر کاربر بخواهد

| موضوع | تصمیم |
|---|---|
| نقشه | Leaflet + react-leaflet + OpenStreetMap |
| انتخاب مبدأ/مقصد | **مرکز ثابت** (Fixed Center Marker مثل اسنپ). `FixedCenterMapPicker.jsx` مرجع کاربر است؛ **تغییرش نده** |
| Geocoding | Nominatim (Debounce ~۸۰۰ms، `countrycodes=ir`) |
| Routing | OSRM Demo (فقط دمو؛ Production باید Self-host شود). GeoJSON `[lng,lat]` → `[lat,lng]` |
| مختصات به Backend | `{latitude, longitude}` (فقط SOS از GeoJSON `Point` با `[lng,lat]` استفاده می‌کند) |
| Auth | JWT simplejwt؛ برای WebSocket از Query String |
| State | Zustand (+ `persist`) |
| Realtime | WebSocket خام Django Channels (نه Socket.IO) |
| جهت | فارسی/RTL؛ فیلدهای عددی/تلفن/رمز `dir="ltr"`؛ کانتینر نقشه `dir="ltr"` |
| قوانین تجاری | هیچ‌کدام در Frontend تکرار نمی‌شود؛ پیام خطای Backend نمایش داده می‌شود |
| پول | واحد **تومان**؛ Decimalها رشته‌اند → `Number()`؛ نمایش با `toman()` |
| Design System | تیره‌محور (dark-first) با `components/common/ui.js` (کاربر داد؛ توکن‌ها `T.bg, T.surface, T.surface2, T.border, T.text, T.textSecondary, T.primary, T.accent, T.success, T.danger, T.warning`)؛ چیدمان نقشه‌محور تمام‌صفحه + Bottom Sheet (`MapShell`)؛ امضای `btn(bg, color, disabled)` |
| سبک صفحه‌های نتیجه | کاربر صفحه‌های `TripEnded` و `PaymentResultPage` را با انیمیشن (نشان با حلقه، رسید با لبه‌ی دندانه‌دار) استایل کرده؛ صفحه‌های جدید هم‌سبک آن‌ها ساخته شوند |

---

## 3. Stack

```text
React (Vite 8) · React Router · Axios · Leaflet + react-leaflet · Zustand · WebSocket (native)
```

---

## 4. ترتیب فازها

```text
Phase 0 Setup ✅ · 1 Auth ✅ · 2 Map ✅ · 3 Driver ✅ · 4 Passenger ✅ · Trip ✅ · 5 Realtime ✅ · 6 Payment+SOS ✅
Phase 7 — Admin Panel ⏭️
Phase 8 — Polish
```

---

## 5. ساختار فعلی پروژه (`frontend/src`)

```text
src/
├── App.jsx                         ← RealtimeBridge + TripGate دور /passenger و /driver
├── components/
│   ├── common/    ui.js, MapShell.jsx
│   ├── auth/      ProtectedRoute.jsx
│   ├── map/       FixedCenterMapPicker.jsx (export TEHRAN), AddressSearch.jsx, RoutePreviewMap.jsx
│   ├── driver/    DriverApplyForm.jsx, IntentCreateFlow.jsx, IntentWaiting.jsx
│   ├── passenger/ PickStep.jsx, OffersStep.jsx, OfferCard.jsx, AcceptedStep.jsx
│   ├── trip/      TripGate.jsx, TripScreen.jsx, TripEnded.jsx, PayButton.jsx
│   ├── safety/    SosButton.jsx
│   └── realtime/  RealtimeBridge.jsx
├── pages/
│   ├── LandingPage.jsx
│   ├── maptest/MapTestPage.jsx     ← موقت (/map-test)
│   ├── auth/      LoginPage.jsx, AdminLoginPage.jsx
│   ├── driver/    DriverHome.jsx
│   ├── passenger/ PassengerHome.jsx
│   └── payment/   PaymentResultPage.jsx
├── services/
│   ├── api/        client.js
│   ├── auth/       authStore.js, authApi.js
│   ├── driver/     driverApi.js
│   ├── passenger/  passengerApi.js, passengerStore.js
│   ├── trip/       tripApi.js
│   ├── settlement/ paymentApi.js
│   ├── safety/     safetyApi.js
│   ├── map/        geo.js
│   └── realtime/   socket.js
├── hooks/    useTripPolling.js, useRealtime.js
└── utils/    phone.js, roles.js (homePath, isDriverRole), geo.js (parsePoint)
```

`.env`: `VITE_API_URL=http://localhost:8000` — **بدون** `/api`. پیشوند `/api/...` در مسیر سرویس‌هاست (در `authApi.js`: `BASE='/api/accounts'` + مسیر نسبی).

Routeها (`App.jsx`):

```text
/                LandingPage
/login           LoginPage (OTP)
/admin/login     AdminLoginPage
/map-test        MapTestPage (موقت)
/payment/result  PaymentResultPage   (عمومی؛ مقصد ریدایرکت بک‌اند بعد از زرین‌پال)
/passenger       TripGate → PassengerHome   (ProtectedRoute roles=['passenger'])
/driver          TripGate → DriverHome      (ProtectedRoute roles=['driver'])
/admin           AdminPlaceholder           (ProtectedRoute roles=['admin'], loginPath='/admin/login')
*                Navigate به /
```

---

## 6. Phase 1 — Authentication

### 6.1 فایل‌ها

`services/api/client.js` (Axios مرکزی + `getErrorMessage`) · `services/auth/authStore.js` · `services/auth/authApi.js` · `components/auth/ProtectedRoute.jsx` · `pages/auth/LoginPage.jsx` · `pages/auth/AdminLoginPage.jsx` · `pages/LandingPage.jsx` · `utils/phone.js` (`normalizePhone`, `isValidPhone ^09\d{9}$`) · `utils/roles.js` (`homePath(role)`, `isDriverRole`).

### 6.2 Auth Store (persist key: `hamsuo-auth`)

```js
{ access, refresh, userId, role, user,
  setSession({access, refresh, user, role}),  // role را lowercase می‌کند
  setUser(user), setRole(role), logout() }
```

### 6.3 Axios Client

- `Authorization: Bearer <access>` روی همه‌ی ریکوئست‌ها **به‌جز** URLهای شامل `/auth/`.
- ۴۰۱ روی مسیرهای غیر `/auth/` → `logout()` + ریدایرکت (`/admin/login` اگر مسیر فعلی با `/admin` شروع شود، وگرنه `/login`). ۴۰۱ روی `/auth/*` یعنی رمز/کد اشتباه (ریدایرکت نمی‌کند).
- `getErrorMessage(error)` → رشته‌ی فارسی از `detail` یا اولین خطای اولین فیلد.

### 6.4 قرارداد Auth (زیر `api/accounts/`)

| Endpoint | Method | Auth | Body | پاسخ |
|---|---|---|---|---|
| `auth/register/` | POST | — | `{phone_number}` | 201 `{message, user}`؛ تکراری → 400 |
| `auth/otp/request/` | POST | — | `{phone_number}` | 200 `{detail}`؛ شکست 400 |
| `auth/otp/verify/` | POST | — | `{phone_number, otp}` (۶ کاراکتر) | 200 `{user:<id>, role, refresh, access}`؛ غلط 401 |
| `auth/password/login/` | POST | — | `{phone_number, password}` | همان؛ اشتباه 401 |
| `me/` | GET/PATCH | JWT | — / first_name,last_name,birth_date,gender | `UserSerializer` |

- JWT payload: `user_id`, `phone_number`, `role`. پاسخ Login فقط ID کاربر می‌دهد؛ جزئیات از `GET me/`.
- Passenger/Driver فقط OTP؛ Admin شماره + رمز.
- `LoginPage`: اگر `otp/request/` با ۴۰۰ شکست بخورد، فرض می‌کند شماره جدید است → `register` → OTP دوباره.
- Endpoint **Refresh Token** دیده نشد؛ ۴۰۱ = خروج کامل.
- `http://localhost:5173` باید در `CORS_ALLOWED_ORIGINS` باشد.

---

## 7. Phase 2 — نقشه

| فایل | کار |
|---|---|
| `services/map/geo.js` | `searchAddress(q, signal)`، `reverseGeocode(point, signal)`، `getRoute(origin, destination, signal)` → `{distanceKm, durationMin, positions}` |
| `FixedCenterMapPicker.jsx` | سنجاق ثابت وسط؛ props: `initialCenter, zoom, target, onChange, height, label, color`؛ خروجی `{latitude, longitude}` (۶ رقم) پس از `moveend` |
| `AddressSearch.jsx` | Debounce ۸۰۰ms، حداقل ۳ حرف؛ `onSelect({label, latitude, longitude})` |
| `RoutePreviewMap.jsx` | `Polyline` + دو `CircleMarker` (سبز مبدأ/قرمز مقصد) + `fitBounds`. عمداً بدون `Marker` پیش‌فرض Leaflet |

نکات: CSS لیفلت در خود کامپوننت‌ها import می‌شود؛ کانتینر `isolation: isolate`؛ Nominatim Rate Limit ~۱/ثانیه؛ OSRM Demo فقط دمو.

---

## 8. Phase 3 — Driver Flow

### 8.0 درخواست راننده شدن

همه‌ی کاربران جدید Passenger‌اند.

```
POST /api/accounts/driver/apply/   (IsPassenger)
Body: { national_id (۱۰ رقم), license_number, vehicle_plate, vehicle_model, vehicle_color }
201: { id, ..., status, rejection_reason, created_at, updated_at }
```

- `status`: `pending` / `approved` / `rejected`.
- **Endpoint «وضعیت درخواست خودم» وجود ندارد** → بعد از رفرش وضعیت pending/rejected قابل نمایش نیست.
- `PassengerHome` موقع mount: `GET me/` → `setUser` + `setRole`؛ اگر role شد `driver`، `ProtectedRoute` خودکار به `/driver` می‌برد.
- ⚠️ JWT قدیمی با Claim نقش `passenger` می‌ماند. WebSocket نقش را از **DB** می‌خواند نه توکن، پس مشکلی نیست؛ `RealtimeBridge` روی تغییر role دوباره وصل می‌شود.

### 8.1 پیش‌نمایش قیمت

```
POST /api/settlement/fare-preview/   (IsDriverOrPassenger)
Body: { origin, destination }
200: { distance_km, fare_per_km, base_fare, max_discount_percent }
400: { detail }   // EligibilityError (ساعت/منطقه‌ی ممنوع و ...)
```

### 8.2 ثبت مسیر

```
POST /api/intent/create/   (IsDriver)
Body: { origin, destination, discount_percent (>0), duration_minutes? }
201: DriverIntent
```

پشت صحنه: Create → Lock → Eligibility → Activate → Create Auction → `offer.new` برای مسافران.

### 8.3 Intent فعلی

```
GET  /api/intent/me/         → 200 | 404 «Intent فعالی یافت نشد.»
POST /api/intent/cancel/     → Body خالی؛ 200 | 404
POST /api/intent/complete/   → {intent_id} (در Frontend استفاده نشده)
POST /api/intent/admin/list/ → Admin؛ {page, page_size} → {count, page, page_size, results}
```

### 8.4 ساختار `DriverIntent`

```json
{ "id","driver_id","origin_point":"SRID=4326;POINT (...)","destination_point":"...",
  "status":"...","locked_at":"...","locked_destination":{"locked_point":"...","locked_at":"..."},
  "discount_percent": null|"10.00", "final_price": null|"126360.00","created_at","updated_at" }
```

### 8.5 Policy (فقط Backend)

`PolicySetting`، `DiscountCap` (کمترین فعال برنده)، `RegionRule` (free/limited/blocked، GeoJSON `[lng,lat]`)، `TimeWindow` (allowed/blocked؛ blocked همیشه غالب؛ اگر allowed فعال وجود داشته باشد فقط داخل آن‌ها)، سهمیه‌ی روزانه. سقف نهایی = کمینه‌ی DiscountCapها و سقف منطقه‌ی limited. خطا هم در `fare-preview` هم موقع ثبت. Frontend پیام را نشان می‌دهد و دکمه را غیرفعال می‌کند. یک بار «سقف تخفیف تغییر نمی‌کند» علتش `DiscountCap` فعال ۳۰٪ در دیتابیس کاربر بود (نه باگ کد).

### 8.6 فایل‌ها

`driverApi.js` (`applyForDriver, farePreview, createIntent, getMyIntent, cancelIntent`) · `DriverApplyForm.jsx` · `IntentCreateFlow.jsx` · `IntentWaiting.jsx` (+ `auction.expired`) · `DriverHome.jsx` · `PassengerHome.jsx`.

---

## 9. Phase 4 — Passenger Flow

### 9.1 API

```
POST /api/matching/request/   (IsPassenger)
Body: { origin, destination }
201: { id, passenger_id, origin_point, destination_point, status: "no_match"|"matched",
       matches: [ { id (offer id), auction_id, driver_id, compatibility_score, status,
                    final_price, discount_percent, created_at, updated_at } ], ... }

POST /api/matching/cancel/    Body: { request_id }        ← خالی نیست
POST /api/auction/accept/     Body: { auction_id }
POST /api/auction/reject/     Body: { auction_id }
```

- `matches` آرایه است (چند پیشنهاد هم‌زمان؛ کارت‌های قابل‌مقایسه).
- View‌های accept/reject در `matching` وجود دارند ولی روت نشده‌اند (استفاده نمی‌شوند).
- **Endpoint «درخواست فعلی مسافر» (GET) وجود ندارد.** فعلاً state با Zustand persist نگه داشته می‌شود.

### 9.2 فایل‌ها

| فایل | کار |
|---|---|
| `services/passenger/passengerApi.js` | `requestRide, cancelRequest(request_id), acceptOffer(auction_id), rejectOffer(auction_id), cancelTrip` |
| `services/passenger/passengerStore.js` | Zustand persist (`hamsuo-passenger`): `phase` (pick/offers/accepted)، origin، destination، offers، accepted؛ `claim(userId)`، `addMatch/removeMatch/removeMatchByAuction`، `reset()` |
| `components/common/MapShell.jsx` | چیدمان نقشه تمام‌صفحه + Bottom Sheet + نشانگر وضعیت اتصال (LiveDot) |
| `PickStep.jsx` / `OffersStep.jsx` / `OfferCard.jsx` / `AcceptedStep.jsx` | انتخاب مبدأ/مقصد، لیست پیشنهادها (+ `offer.new/gone`)، کارت پیشنهاد، «پذیرفته شد، منتظر راننده» |

---

## 10. Trip + Realtime

### 10.1 Trip API

```
GET  /api/trip/current/     → 200 Trip | 404 = سفر فعال ندارد (tripApi.getCurrentTrip → null)
POST /api/trip/start/       (Driver)
POST /api/trip/complete/    (Driver)
POST /api/trip/cancel/      (IsDriverOrPassenger؛ Body {})  ← فقط وقتی status=pending
POST /api/trip/admin/list/  (Admin) Body {page,page_size}
     → {count, page, page_size, total_pages, has_next, has_previous, results}
```

- خطاهای Trip انگلیسی‌اند؛ `tripApi.js` با `tripErrorText` به فارسی نگاشت می‌کند.
- لغو بعد از `ongoing` ممکن نیست؛ دکمه فقط در `pending` نمایش داده می‌شود.

### 10.2 فایل‌های Trip

| فایل | کار |
|---|---|
| `utils/geo.js` | `parsePoint` (EWKT / GeoJSON / `{latitude,longitude}`) |
| `services/trip/tripApi.js` | getCurrentTrip/start/complete/cancel + نگاشت خطا |
| `hooks/useTripPolling.js` | GET اولیه + Polling (۴ثانیه وقتی WS قطع است، ۱۰ثانیه وقتی وصل است) + `hamsuo:refresh-trip` + Eventهای WS؛ خروجی `{trip, setTrip, ready, offline}` |
| `TripScreen.jsx` | مسیر روی نقشه، آدرس‌ها، کرایه + چیپ تخفیف، مسافت، تایمر، تعداد مسافر، دکمه‌های شروع/پایان/لغو |
| `TripEnded.jsx` | صفحه‌ی پایان/لغو (استایل کاربر)؛ برای مسافرِ سفر تکمیل‌شده: کرایه + کارت **امتیازدهی نمایشی** (فقط state محلی، هیچ‌جا ذخیره/ارسال نمی‌شود) + `PayButton` + «بعداً»؛ برای راننده فقط کرایه/امتیاز نمایشی و «بستن» |
| `TripGate.jsx` | سفر فعال → `TripScreen` (+ `SosButton` برای مسافر)؛ بعد از پایان → `TripEnded`؛ وگرنه `children`. پایان سفر از ۳ راه تشخیص داده می‌شود: دکمه‌ی خود کاربر، Event `trip.completed`/`trip.cancelled`، یا ناپدید شدن سفر از Polling |

### 10.3 Realtime

```
ws://<host>/ws/realtime/?token=<JWT>
Message: { event_type, payload }
```

- گروه کاربر **هنگام اتصال از نقش DB** انتخاب می‌شود؛ بعد از تغییر نقش باید دوباره وصل شد (انجام می‌شود).
- Close codes: `4001` توکن نامعتبر، `4003` نقش ناشناخته → **Retry نکن**.
- Eventهای آفلاین گم می‌شوند → بعد از هر Open/Reconnect حتماً GET وضعیت فعلی.

| Event | گیرنده | Payload | رفتار UI |
|---|---|---|---|
| `offer.new` | Passenger | `{id, auction_id, driver_id, compatibility_score, status, final_price, discount_percent, ...}` | مستقیم اضافه به `matches` |
| `offer.gone` | Passenger | `{id, auction_id}` | حذف از `matches` |
| `auction.expired` | Driver | `{auction_id}` | پیام «منقضی شد» + بازگشت |
| `auction.accepted` | Driver | `{auction_id, trip_id}` | `refresh-trip` → GET `trip/current` |
| `trip.started` | Passenger | `{trip_id}` | GET trip |
| `trip.completed` | هر دو | `{trip_id, final_fare}` | `TripEnded` |
| `sos.activated` | **فقط Admin** (عمداً به راننده/مسافر نمی‌رود) | `{sos_id, trip_id, note}` | پنل Admin |
| `sos.resolved` | مسافرِ صاحب SOS + Admin | `{sos_id}` | `SosButton` به حالت «بسته شد» می‌رود |
| `trip.cancelled` | — | **در Backend وجود ندارد**؛ Frontend آماده‌ی دریافتش است |

قانون: فقط `offer.new` داده‌ی کافی دارد؛ بقیه فقط شناسه‌اند → GET تکمیلی.

### 10.4 فایل‌های Realtime

| فایل | کار |
|---|---|
| `services/realtime/socket.js` | Singleton: `connect(token, tag)`, `disconnect`, `subscribe(type, fn)`, `onStatus`, `getStatus`؛ Backoff نمایی تا ۱۵ثانیه؛ بدون Retry روی ۴۰۰۱/۴۰۰۳ |
| `hooks/useRealtime.js` | `useRealtimeStatus()`, `useRealtimeEvent(type, handler)` |
| `components/realtime/RealtimeBridge.jsx` | وصل با `access` + `role`؛ قطع با logout؛ اتصال مجدد با تغییر role |

Polling به‌عنوان **شبکه‌ی ایمنی** باقی مانده؛ حذفش نکن.

---

## 11. Phase 6 — Payment + SOS (انجام شد)

### 11.1 Payment (ZarinPal)

**تنها روش پیاده‌شده: `card` (زرین‌پال).** `wallet` و `cash` در Backend پیاده نشده‌اند.

```
POST /api/settlement/trips/<trip_id>/payment/     (IsAuthenticated؛ سرور عضویت مسافر را چک می‌کند)
Body: {}   ← بدون بدنه؛ مبلغ را سرور از trip.final_fare می‌خواند
200: { payment_id, authority, payment_url }
400: { detail }   // مثلاً «این Trip قبلاً پرداخت شده است.»، «برای این Trip امکان پرداخت وجود ندارد.»
404: { detail: "Trip یافت نشد." }

GET /api/settlement/payment/callback/?Authority=...&Status=OK|NOK     (عمومی؛ زرین‌پال مرورگر کاربر را به اینجا برمی‌گرداند)
→ Backend Verify می‌کند و **ریدایرکت (302)** می‌کند به:
  {FRONTEND_URL}/payment/result?status=success|failed&message=...&ref_id=...&amount=...&trip_id=...
```

**Flow در Frontend:**
1. `TripEnded` (مسافر، سفر تکمیل‌شده، `final_fare` موجود) → `PayButton` → `startPayment(tripId)` → `sessionStorage['hamsuo:payTrip']=tripId` → `window.location.assign(payment_url)`.
2. زرین‌پال → کال‌بک Backend → ریدایرکت به `/payment/result` (`PaymentResultPage`).
3. `PaymentResultPage`: موفق → رسید (مبلغ، تاریخ، کد پیگیری با دکمه‌ی کپی)؛ ناموفق → پیام + دکمه‌ی **«تلاش مجدد برای پرداخت»** (همان `PayButton` با `label`) که `tripId` را از `trip_id` در URL یا `sessionStorage` می‌گیرد؛ بعد از موفقیت `sessionStorage` پاک می‌شود.
4. تلاش مجدد امن است: فقط Paymentهای `PENDING` دوباره استفاده می‌شوند؛ بعد از شکست Payment قبلی `FAILED` است و تراکنش جدید ساخته می‌شود.

**اصلاحات Backend لازم (کاربر اعمال کرد/باید اعمال شود):**
- `settings.py`: `FRONTEND_URL` (از env: `os.environ.get("FRONTEND_URL", "http://localhost:5173")`).
- `ZarinPalCallbackView` به‌جای JSON، با `_front_redirect(...)` ریدایرکت کند (و `amount`, `trip_id` را در query بگذارد).
- `create_zarinpal_payment`: `Trip.Status.COMPLETED` هم مجاز باشد (قبلاً فقط PENDING/ONGOING → مسافر بعد از پایان سفر نمی‌توانست پرداخت کند) و چک «قبلاً PAID شده» اضافه شود.
- Production: `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS` (دامین فرانت)، `VITE_API_URL` به دامین بک‌اند، `wss://`، پروکسی با `X-Forwarded-Proto/Host` (چون `callback_url` با `build_absolute_uri` ساخته می‌شود)، و `ZARINPAL_*` از Sandbox به مقادیر واقعی.

**محدودیت‌های شناخته‌شده:**
- صفحه‌ی `TripEnded` فقط در همان نشست دیده می‌شود؛ بعد از رفرش `trip/current` = 404 و راهی برای پرداخت سفر پرداخت‌نشده نیست (نیاز به Endpoint `GET /api/trip/unpaid/`).
- `Payment` به ازای Trip است، نه مسافر (سفر چندمسافره بعداً مسئله می‌شود).

### 11.2 SOS

```
POST /api/safty/sos/       (IsAuthenticated؛ سرویس: فقط مسافرِ عضو Trip)
Body: { trip_id, note?, location?: { type: "Point", coordinates: [longitude, latitude] } }
201: SOSEvent { id, trip, triggered_by_user, triggered_by_role, location, status, note,
                passenger_name, passenger_phone, driver_name, driver_phone, resolved_at, created_at }
400: { detail }  // سفر نه pending/ongoing باشد، مسافر عضو نباشد، location نامعتبر
```

- **فقط مسافر می‌تواند SOS بزند.** راننده خطای «عضو این Trip نیست» می‌گیرد؛ پس دکمه فقط برای مسافر نمایش داده می‌شود (اگر راننده هم باید SOS داشته باشد باید Backend عوض شود).
- راننده‌ی همان سفر **عمداً** هرگز خبردار نمی‌شود.
- اگر SOS فعال (`active`/`acknowledged`) برای همان کاربر و Trip وجود داشته باشد، همان برگردانده می‌شود (idempotent).
- فقط وقتی Trip در `PENDING`/`ONGOING` است مجاز است.
- `SOSEvent.Status`: `active`, `acknowledged`, `resolved`, `false_alarm` (فقط `resolve` Endpoint دارد).

**Frontend:** `services/safety/safetyApi.js` (`activateSos({tripId, note, location})`) + `components/safety/SosButton.jsx` (دکمه‌ی شناور قرمز بالا-چپ → کارت تأیید با توضیح اختیاری → موقعیت از `navigator.geolocation` با timeout ۴ثانیه، در صورت رد/خطا بدون موقعیت ارسال می‌شود → نوار «SOS فعال است»؛ `sosId` در `localStorage['hamsuo:sos:<tripId>']` تا بعد از رفرش بماند؛ Event `sos.resolved` → نوار سبز ۶ ثانیه‌ای) که در `TripGate` فقط برای `role==='passenger'` رندر می‌شود (با `key={trip.id}`).

**Admin Endpoints (برای Phase 7):**

```
POST /api/safty/admin/sos/list/      Body {page, page_size}
     → { page, page_size, total, results: [SOSEvent...] }          ⚠️ فیلد total (نه count)
POST /api/safty/admin/sos/resolve/   Body { sos_id } → SOSEvent (status=resolved)
```

---

## 12. Backend پیشنهادی (کد داده شد؛ کاربر اعمال می‌کند)

1. `apps/trip/serializers.py`: `_point()`؛ `TripPassengerSerializer` با `pickup`/`dropoff` (fallback به origin/destination درخواست مسافر در offer)؛ `TripSerializer` با `origin`, `destination`, `discount_percent`.
2. اختیاری: پر کردن `pickup_point`/`dropoff_point` در `create_trip_from_accepted_offer`.
3. اختیاری: notify `trip.cancelled` در `cancel_trip`.
4. پیشنهادهای بازِ بک‌اند (تأییدنشده): `GET /api/matching/me/`، `GET /api/trip/unpaid/`، وضعیت درخواست راننده‌شدن، SOS برای راننده، `wallet`/`cash`.

---

## 13. Phase 7 — Admin Panel (مرحله‌ی بعدی)

**پیش از شروع از کاربر بخواه** (برای ساخت جدول‌ها): یک نمونه JSON واقعی از `POST /api/accounts/admin/driver-applications/`، `GET /api/accounts/admin/users/`، یک آیتم `results` از `POST /api/trip/admin/list/`، و `apps/accounts/urls.py`. (SOS قبلاً مشخص است.)

بخش‌ها:
- **SOSها:** `POST /api/safty/admin/sos/list/` + Resolve (+ Event `sos.activated` برای بروزرسانی زنده و Toast)
- **Tripها:** `POST /api/trip/admin/list/` (پاسخ در ۱۰.۱)
- **درخواست‌های راننده:**

```
POST /api/accounts/admin/driver-applications/          {page, page_size} → {count, page, page_size, results}
POST /api/accounts/admin/driver-applications/review/   {application_id, status: approved|rejected, rejection_reason}
// rejection_reason برای rejected اجباری؛ 404 اگر پیدا نشد
```

- **کاربران:** `GET /api/accounts/admin/users/?role=&search=&page=&page_size=` (**Query String**) و `POST .../admin/users/detail/ {user_id}`
- **Intentها:** `POST /api/intent/admin/list/`

⚠️ Pagination: اکانت/Intent/Trip فیلد **`count`** برمی‌گردانند، ولی **SOS فیلد `total`**. قبل از فرض، پاسخ واقعی هر Endpoint را چک کن.

---

## 14. Phase 8 — Polish

Skeleton/Loading، انیمیشن کارت‌های `offer.new/gone`، Responsive موبایل، یکپارچگی Design System در همه‌ی صفحه‌ها (Landing/Login/PassengerHome پایه هنوز ساده‌ترند)، صفحه‌ی پروفایل (`GET/PATCH me/` — ساخته نشده)، تاریخچه‌ی سفرها (نیاز به Endpoint)، Lazy import صفحه‌های نقشه، حذف `/map-test`، `npm audit`، (Production) Self-host کردن Nominatim/OSRM.

---

## 15. چک‌لیست تست مرورگر — مرجع

**ساختار:** `npm run build` بدون خطا؛ `/passenger` و `/driver` بدون لاگین → `/login`.

**محتوا (جریان کامل):**
1. مسافر جدید → فرم راننده‌شدن → تأیید ادمین (curl یا پنل) → رفرش → `/driver`.
2. راننده: مسیر → جزئیات (سقف تخفیف از Backend) → ثبت → «در انتظار مسافر».
3. مسافر (پنجره‌ی ناشناس): مبدأ/مقصد → درخواست → کارت پیشنهاد (و `offer.new` زنده) → Accept.
4. هر دو: `TripScreen` با مسیر و آدرس؛ راننده Start → مسافر `trip.started` را می‌بیند؛ Complete → `TripEnded` با مبلغ و کارت امتیاز نمایشی.
5. لغو در `pending`؛ دکمه‌ی لغو بعد از شروع مخفی.
6. پرداخت: مسافر «پرداخت آنلاین» → Sandbox زرین‌پال → موفق: `/payment/result?status=success` + `Payment.status=paid` و `Settlement.status=settled`؛ انصراف: صفحه‌ی ناموفق با «تلاش مجدد» → Payment جدید.
7. SOS: مسافر در سفر `pending/ongoing` دکمه‌ی قرمز → تأیید → `SOSEvent(active)`؛ رفرش → نوار می‌ماند؛ ادمین Resolve (curl زیر) → نوار سبز. راننده هیچ‌وقت دکمه‌ی SOS نمی‌بیند.
8. Realtime: خاموش کردن سرور Channels → نشانگر قطع + Polling ۴ثانیه‌ای؛ برگشت → اتصال مجدد و همگام‌سازی.

دستورهای ادمین (curl):

```bash
BASE=http://localhost:8000/api/accounts
H='Content-Type: application/json'
curl -s -X POST $BASE/auth/password/login/ -H "$H" -d '{"phone_number":"<admin>","password":"<pass>"}'
curl -s -X POST $BASE/admin/driver-applications/ -H "$H" -H "Authorization: Bearer <access>" -d '{}'
curl -s -X POST $BASE/admin/driver-applications/review/ -H "$H" -H "Authorization: Bearer <access>" -d '{"application_id":"<id>","status":"approved"}'
curl -s -X POST http://localhost:8000/api/safty/admin/sos/resolve/ -H "$H" -H "Authorization: Bearer <access>" -d '{"sos_id":"<id>"}'
```

---

## 16. قوانینی که نباید بشکنند

```text
- Backend را بازنویسی نکن؛ فقط مصرف‌کننده‌ی API باش
- قوانین تجاری را در Frontend تکرار نکن؛ پیام خطای Backend را نشان بده
- مبلغ پرداخت را هرگز از Frontend محاسبه/ارسال نکن
- Eventهای WebSocket تنها منبع حقیقت نیستند؛ بعد از Event (غیر از offer.new) و بعد از هر Reconnect، GET تکمیلی بزن؛ Polling را حذف نکن
- Nominatim/OSRM فقط دمو؛ قبل از هر ادعای Production یادآوری کن Self-host لازم است
- هر فاز را کامل و تست‌شده تحویل بده قبل از فاز بعد
- مسیرهای API: BASE + مسیر نسبی؛ Importها نسبی
- Decimalها ممکن است رشته باشند → Number()
- Body لغو درخواست matching: {request_id}؛ Body Accept/Reject: {auction_id}
- FixedCenterMapPicker.jsx را تغییر نده (مرجع کاربر)
- SOS را برای راننده نمایش نده و به راننده اطلاع نده (طراحی عمدی Backend)
- روی فایل‌هایی که کاربر خودش استایل/ویرایش کرده، تغییر را به‌صورت تکه‌ی دقیق یا فایل کامل بر پایه‌ی نسخه‌ی خودِ او بده
- خروجی کوتاه، کامل و آماده‌ی کپی؛ جزئیات ناشناخته‌ی API را حدس نزن، فایل را از کاربر بخواه
- هر فاز: ساختار و محتوا را جدا تست کن (Validation-first)
```

---

## 17. چه چیزهایی را باید از کاربر بپرسی (حدس نزن)

```text
- Phase 7: نمونه JSON واقعی driver-applications، admin/users، یک آیتم trip/admin/list، و apps/accounts/urls.py
- create_trip_from_accepted_offer → اگر pickup/dropoff در TripPassenger پر نمی‌شود
- apps/intent/models.py → برچسب فارسی Status (اختیاری)
- apps/accounts/authentication/otp.py → رفتار OTP شماره‌ی ثبت‌نام‌نشده؛ Refresh Token
- Endpoint وضعیت درخواست راننده‌شدن توسط خود کاربر؛ لیست مناطق/پنجره‌های ممنوع؛ تاریخچه‌ی سفرها؛ سفرهای پرداخت‌نشده (اختیاری)
- پیشوند دقیق مسیر Safety در urls.py اصلی (safty یا safety)
```

---

## 18. جمع‌بندی یک‌خطی

```text
Frontend = React (frontend/) با Leaflet/OSM (مرکز-ثابت مثل اسنپ) روی Backend کامل Hamsuo.
Phase 0–6 انجام شده: Auth، Driver، Passenger، Trip، Realtime (با Polling ایمنی)، پرداخت زرین‌پال
(ریدایرکت به /payment/result + تلاش مجدد)، SOS مسافر (api/safty/)، Design System تیره و صفحه‌های نتیجه‌ی استایل‌شده.
مرحله‌ی بعد Phase 7 (پنل ادمین: SOS، درخواست‌های راننده، کاربران، سفرها)؛ نمونه JSON پاسخ‌ها را از کاربر بگیر.
ترتیب: Admin → Polish. قانون تجاری را در Frontend تکرار نکن و API ناشناخته را حدس نزن.
```