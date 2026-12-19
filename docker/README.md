# اجرای محلی همسو با Docker Compose

از ریشهٔ مخزن با Docker Compose v2 اجرا کنید. پورت‌های ۵۱۷۳ و ۸۰۰۰ باید آزاد باشند.

```sh
docker compose up -d --build
docker compose ps -a
docker compose exec backend python manage.py createsuperuser
```

- [اپلیکیشن](http://localhost:5173) و [پنل همسو](http://localhost:5173/admin/login) را با نام میزبان localhost باز کنید.
- [مدیریت Django](http://localhost:8000/admin/) و API و WebSocket روی پورت ۸۰۰۰ هستند.
- سرویس init پس از آماده شدن PostGIS و Redis، migrationها و seed_policy را اجرا می‌کند. خروج با کد صفر برای این سرویس طبیعی است.
- دیتابیس جدید و مستقل است. داده‌ها و حساب‌های قبلی دستگاه منتقل نمی‌شوند. PostgreSQL و Redis فقط از شبکهٔ داخلی Compose در دسترس‌اند.

## تنظیمات اختیاری

Compose فایل backend/.env را نمی‌خواند. در صورت نیاز مقادیر زیر را در فایل .env کنار compose.yaml قرار دهید و دوباره docker compose up -d را اجرا کنید. کلیدها را در گیت ثبت نکنید.

```dotenv
SECRET_KEY=
DB_PASSWORD=
SMS_IR_API_KEY=
SMS_IR_TEMPLATE_ID=
BALE_BOT_TOKEN=
BALE_OWNER_CHAT_ID=
ZARINPAL_MERCHANT_ID=
```

مقادیر پیش‌فرض فقط برای توسعهٔ محلی هستند. رمز دیتابیس را پیش از اولین اجرا تعیین کنید. تغییر متغیر پس از ایجاد volume رمز کاربر موجود را تغییر نمی‌دهد. ارسال پیامک و اعلان بله به اعتبارنامهٔ سرویس مربوط نیاز دارند. زرین‌پال در حالت آزمایشی است.

## نگهداری

پس از تغییر کد دوباره با --build اجرا کنید. دستور down داده‌های volumeها را حفظ می‌کند.

```sh
docker compose logs --tail=80 init backend worker beat
docker compose exec backend python manage.py check
docker compose down
```
