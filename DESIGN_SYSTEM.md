# Hamsuo Design System

## Overview

این سند مرجع اصلی طراحی رابط کاربری پروژه **Hamsuo | همسو** است.

هدف، ایجاد یک رابط کاربری یکپارچه، مدرن، قابل‌اعتماد و مناسب یک پلتفرم هوشمند حمل‌ونقل است.

هویت بصری همسو بر پایه‌ی یک **Dark UI** با ترکیب **Deep Navy + Blue + Cyan** طراحی می‌شود.

اصول اصلی:

* Dark-first
* Minimal
* Modern
* Trustworthy
* Tech-oriented
* Mobile-first
* Consistent
* بدون استفاده‌ی افراطی از رنگ و Gradient

---

# 1. Color System

## 1.1 Background

| Token        | HEX       | Usage                          |
| ------------ | --------- | ------------------------------ |
| `background` | `#0B0F14` | پس‌زمینه اصلی برنامه           |
| `surface`    | `#151B23` | کارت‌ها، پنل‌ها و بخش‌های اصلی |
| `surface-2`  | `#1C2530` | عناصر برجسته‌تر و Secondary UI |
| `border`     | `#293442` | Border و Divider               |

### Background Rules

* پس‌زمینه اصلی صفحات: `#0B0F14`
* کارت‌ها نباید کاملاً هم‌رنگ Background باشند.
* برای ایجاد عمق از `surface` و `surface-2` استفاده شود.
* از Shadowهای سنگین استفاده نشود.

---

# 2. Brand Colors

| Token           | HEX       | Usage                              |
| --------------- | --------- | ---------------------------------- |
| `primary`       | `#2563EB` | رنگ اصلی برند و CTA                |
| `primary-hover` | `#3B82F6` | Hover و Active                     |
| `accent`        | `#06B6D4` | Accent، اطلاعات مهم و عناصر تعاملی |
| `accent-soft`   | `#164E63` | Backgroundهای ملایم Accent         |

## Brand Direction

رنگ اصلی همسو **Blue** است.

`Cyan` به‌عنوان Accent استفاده می‌شود و نباید جایگزین رنگ اصلی برند شود.

ترکیب اصلی:

```text
Deep Dark
    ↓
Blue
    ↓
Cyan Accent
```

هدف این ترکیب ایجاد حس:

* اعتماد
* تکنولوژی
* سرعت
* حمل‌ونقل هوشمند
* مدرن بودن

است.

---

# 3. Typography Colors

| Token            | HEX       | Usage                          |
| ---------------- | --------- | ------------------------------ |
| `text-primary`   | `#F8FAFC` | متن اصلی                       |
| `text-secondary` | `#94A3B8` | متن توضیحی                     |
| `text-muted`     | `#64748B` | Placeholder و اطلاعات کم‌اهمیت |

## Rules

* متن اصلی همیشه خوانایی بالا داشته باشد.
* برای متن‌های فرعی از `text-secondary` استفاده شود.
* `text-muted` فقط برای اطلاعات کم‌اهمیت استفاده شود.
* از خاکستری‌های متعدد خارج از این سیستم استفاده نشود مگر در موارد ضروری.

---

# 4. Semantic Colors

| Token     | HEX       | Meaning                 |
| --------- | --------- | ----------------------- |
| `success` | `#22C55E` | موفقیت، تأیید، سفر موفق |
| `warning` | `#F59E0B` | انتظار، هشدار           |
| `danger`  | `#EF4444` | خطا، لغو، SOS           |
| `info`    | `#2563EB` | اطلاعات و وضعیت فعال    |

## Status Mapping

```text
SUCCESS  → Green
WARNING  → Amber
ACTIVE   → Blue
INFO     → Blue
ERROR    → Red
CANCELLED → Red
```

---

# 5. Cards

Cardها یکی از عناصر اصلی UI همسو هستند.

### Default

```text
Background: #151B23
Border:     #293442
Radius:     14px
```

### Rules

* Cardها Border ظریف داشته باشند.
* Shadow سنگین استفاده نشود.
* اطلاعات مهم باید از طریق Typography و Spacing برجسته شوند، نه Shadow.
* Cardهای مهم می‌توانند از `surface-2` استفاده کنند.

---

# 6. Border Radius

سیستم Radius پیشنهادی:

| Element        |    Radius |
| -------------- | --------: |
| Small elements |     `8px` |
| Buttons        | `10–12px` |
| Inputs         | `10–12px` |
| Cards          |    `14px` |
| Large Panels   |    `16px` |
| Bottom Sheets  |    `20px` |

از Radiusهای بسیار بزرگ و غیرضروری استفاده نشود.

---

# 7. Buttons

## Primary Button

```text
Background: #2563EB
Hover:      #3B82F6
Text:       #FFFFFF
Radius:     10–12px
Height:     44–48px
```

مناسب برای:

* درخواست سفر
* تأیید
* Accept
* ادامه
* پرداخت

## Secondary Button

```text
Background: #1C2530
Border:     #293442
Text:       #F8FAFC
```

## Danger Button

```text
Background: #EF4444
Text:       #FFFFFF
```

برای:

* لغو
* Reject
* اقدامات حساس
* SOS

---

# 8. Inputs

```text
Background: #151B23
Border:     #293442
Text:       #F8FAFC
Placeholder:#64748B
Focus:      #2563EB / #06B6D4
```

### Rules

* Inputها باید واضح و قابل تشخیص باشند.
* Focus State باید همیشه قابل مشاهده باشد.
* Placeholder نباید از متن اصلی پررنگ‌تر باشد.
* Error State از `danger` استفاده کند.

---

# 9. Trip UI

سفر مهم‌ترین بخش محصول است و باید بیشترین تمرکز بصری روی آن باشد.

## Trip Information

اطلاعات اصلی:

```text
Origin
Destination
Distance
Estimated Time
Fare
Driver
Trip Status
```

اطلاعات مهم باید با Typography برجسته شوند.

---

# 10. Driver Offer Card

Offer Card یکی از مهم‌ترین Components اختصاصی همسو است.

ساختار پیشنهادی:

```text
┌──────────────────────────────┐
│ Driver                       │
│ ★ 4.85                       │
│                              │
│ 25% Discount                 │
│                              │
│ 180,000 تومان                │
│                              │
│ [ Accept ]   [ Reject ]      │
└──────────────────────────────┘
```

### Color Rules

```text
Fare       → text-primary
Discount   → accent
Rating     → warning
Accept     → primary
Reject     → danger / secondary
```

---

# 11. Trip Status

وضعیت‌های سفر باید با رنگ و متن مشخص باشند.

| Status    | Color |
| --------- | ----- |
| Matching  | Blue  |
| Waiting   | Amber |
| Active    | Blue  |
| Completed | Green |
| Cancelled | Red   |
| Failed    | Red   |

رنگ به‌تنهایی نباید تنها روش تشخیص وضعیت باشد؛ متن یا Icon نیز استفاده شود.

---

# 12. Map

نقشه بخش مرکزی تجربه همسو است.

## Map Style

استفاده از **Dark Map** ترجیح داده می‌شود تا با UI اصلی هماهنگ باشد.

### Map Elements

```text
User Location    → Cyan
Driver Location  → Blue
Main Route       → Blue / Cyan
Secondary Route  → Muted
Destination      → Primary
```

نقشه نباید بیش از حد رنگارنگ باشد.

هدف این است که:

> Map اطلاعات را نمایش دهد، نه اینکه از UI اصلی توجه را بدزدد.

---

# 13. Layout

ساختار کلی صفحات:

```text
┌─────────────────────────────┐
│ Header                      │
│                             │
│ Main Content / Map          │
│                             │
│                             │
├─────────────────────────────┤
│ Bottom Sheet / Action Area  │
│                             │
│ Primary Action              │
└─────────────────────────────┘
```

در صفحات موبایل، Bottom Sheet و Floating Cardها می‌توانند نقش مهمی داشته باشند.

---

# 14. Navigation

Navigation باید ساده و قابل پیش‌بینی باشد.

صفحات اصلی:

```text
Home
Trips
Requests / Offers
Wallet
Profile
```

Navigation نباید با تعداد زیادی آیتم شلوغ شود.

---

# 15. Spacing

سیستم Spacing مبتنی بر مضرب 4:

```text
4px
8px
12px
16px
20px
24px
32px
40px
48px
64px
```

### توصیه

* داخل Componentها: `8–16px`
* فاصله بین Sections: `24–32px`
* فاصله بین Sections اصلی: `32–48px`

---

# 16. Shadows

Shadow باید بسیار محدود استفاده شود.

### Default

ترجیحاً:

```text
Border + Surface
```

به‌جای:

```text
Heavy Shadow
```

Shadow فقط برای مواردی مثل:

* Bottom Sheet
* Modal
* Floating Action
* Dropdown

استفاده شود.

---

# 17. Icons

Iconها باید:

* ساده
* مدرن
* یکپارچه
* دارای Stroke مشابه

باشند.

در یک Component نباید Iconهای با سبک‌های متفاوت استفاده شوند.

برای وضعیت‌های مهم می‌توان از Icon + Color + Label استفاده کرد.

---

# 18. Motion & Animation

Animation باید کاربردی باشد، نه تزئینی.

مناسب برای:

* تغییر وضعیت سفر
* پیدا شدن Driver
* نمایش Offer
* باز و بسته شدن Bottom Sheet
* Loading
* Map Updates

Animationها باید کوتاه و Smooth باشند.

از Animationهای طولانی و شلوغ پرهیز شود.

---

# 19. Responsive Design

اولویت:

```text
Mobile
↓
Tablet
↓
Desktop
```

همسو باید روی موبایل بهترین تجربه را داشته باشد، اما UI دسکتاپ نیز باید کامل و قابل استفاده باشد.

Breakpointها باید بر اساس نیاز Layout تعیین شوند، نه صرفاً بر اساس مدل دستگاه.

---

# 20. Dark Mode Policy

Dark Mode حالت اصلی و پیش‌فرض همسو است.

تمام Components باید ابتدا برای Dark Theme طراحی شوند.

نباید Componentی وجود داشته باشد که فقط به دلیل Dark Theme خوانایی خود را از دست بدهد.

---

# 21. Design Principles

تمام UI همسو باید این اصول را رعایت کند:

### 1. Clarity

کاربر باید در هر لحظه بداند:

* کجاست
* چه اتفاقی در حال رخ دادن است
* قدم بعدی چیست

### 2. Familiarity

الگوهای رایج اپلیکیشن‌های حمل‌ونقل حفظ شوند.

### 3. Identity

همسو نباید کپی Snapp، Tapsi، Uber یا BiTaksi باشد.

### 4. Trust

اطلاعات راننده، قیمت، وضعیت سفر و مسیر باید واضح باشند.

### 5. Focus

هر صفحه باید یک Primary Action مشخص داشته باشد.

### 6. Consistency

رنگ، Typography، Spacing، Radius و Components باید در کل پروژه یکسان باشند.

---

# 22. Core Palette

برای استفاده سریع:

```css
--color-background: #0B0F14;
--color-surface: #151B23;
--color-surface-2: #1C2530;
--color-border: #293442;

--color-primary: #2563EB;
--color-primary-hover: #3B82F6;

--color-accent: #06B6D4;
--color-accent-soft: #164E63;

--color-text-primary: #F8FAFC;
--color-text-secondary: #94A3B8;
--color-text-muted: #64748B;

--color-success: #22C55E;
--color-warning: #F59E0B;
--color-danger: #EF4444;
--color-info: #2563EB;
```

---

# 23. Final Visual Direction

هویت بصری نهایی همسو:

```text
Dark
+
Deep Navy
+
Blue
+
Cyan Accent
+
Clean Cards
+
Dark Map
+
Minimal Shadows
+
Clear Actions
```

هدف نهایی:

**Hamsuo باید در نگاه اول یک پلتفرم حمل‌ونقل مدرن و قابل‌اعتماد به نظر برسد، اما هویت بصری مستقل خودش را داشته باشد.**
