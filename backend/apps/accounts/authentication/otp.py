"""
OTP Authentication
==================

این فایل منطق احراز هویت با OTP را مدیریت می‌کند.

فرآیند OTP به این صورت است:

1. دریافت شماره تلفن
2. تولید OTP
3. ذخیره Hash کد در دیتابیس
4. ارسال OTP از طریق SmsService
5. دریافت OTP از کاربر
6. بررسی Hash
7. بررسی انقضا
8. محدودیت تعداد تلاش
9. مصرف یک‌باره OTP
10. برگرداندن User در صورت موفقیت

این فایل مستقیماً مسئول ارتباط با Provider پیامک نیست.
ارسال SMS توسط SmsService انجام می‌شود.
"""

# ابزار تولید عدد تصادفی امن
import secrets

# برای محاسبه زمان انقضای OTP
from datetime import timedelta

# ابزار بررسی و ساخت Password Hash
from django.contrib.auth.hashers import check_password, make_password

# ابزار مدیریت زمان فعلی Django
from django.utils import timezone

# مدل User و OTP
from apps.accounts.models import User, OTPCode

# سرویس ارسال SMS
from services.sms.sms_service import SmsService

# تنظیم برای ارسال در بله
from django.conf import settings
from services.bale.bale_service import BaleService

class OTPAuthentication:
    """
    مدیریت احراز هویت کاربران با OTP.
    """

    # مدت اعتبار هر OTP بر حسب دقیقه
    OTP_EXPIRATION_MINUTES = 2

    # حداکثر تعداد تلاش برای وارد کردن OTP
    MAX_ATTEMPTS = 5

    # حداقل فاصله بین درخواست‌های OTP بر حسب ثانیه
    REQUEST_COOLDOWN_SECONDS = 60

    @staticmethod
    def generate_code():
        """
        تولید یک کد OTP شش رقمی.
        """

        # یک عدد تصادفی امن شش رقمی تولید می‌کنیم
        return f"{secrets.randbelow(1_000_000):06d}"

    @staticmethod
    def request_otp(phone_number):
        """
        تولید و ارسال OTP برای شماره تلفن.

        در صورت موفقیت OTPCode ساخته می‌شود
        و True برگردانده می‌شود.
        """

        # User را بر اساس شماره تلفن پیدا می‌کنیم
        user = User.objects.filter(
            phone_number=phone_number,
        ).first()

        # اگر User وجود نداشته باشد، درخواست OTP نامعتبر است
        if user is None:
            return False

        # اگر حساب کاربر غیرفعال باشد، اجازه ارسال OTP نمی‌دهیم
        if not user.is_active:
            return False

        # زمان فعلی سیستم را دریافت می‌کنیم
        now = timezone.now()

        # آخرین OTP این شماره را دریافت می‌کنیم
        last_otp = (
            OTPCode.objects
            .filter(
                phone_number=phone_number,
            )
            .order_by("-created_at")
            .first()
        )

        # اگر اخیراً OTP ارسال شده باشد
        if last_otp:

            # فاصله زمانی از آخرین درخواست را محاسبه می‌کنیم
            elapsed_seconds = (
                now - last_otp.created_at
            ).total_seconds()

            # اگر هنوز زمان Cooldown تمام نشده باشد
            if elapsed_seconds < OTPAuthentication.REQUEST_COOLDOWN_SECONDS:

                # درخواست جدید را رد می‌کنیم
                return False

        # کد شش رقمی جدید تولید می‌کنیم
        code = OTPAuthentication.generate_code()

        print(f"\n[OTP DEBUG] {phone_number} -> {code}\n")

        # Hash کد را ایجاد می‌کنیم تا خود OTP در دیتابیس ذخیره نشود
        code_hash = make_password(code)

        # زمان انقضای OTP را محاسبه می‌کنیم
        expires_at = now + timedelta(
            minutes=OTPAuthentication.OTP_EXPIRATION_MINUTES
        )

        # OTP جدید را در دیتابیس ذخیره می‌کنیم
        OTPCode.objects.create(
            phone_number=phone_number,
            code_hash=code_hash,
            expires_at=expires_at,
        )

        # # OTP را از طریق SMS.ir برای کاربر ارسال می‌کنیم
        # sms_sent = SmsService.send_otp(
        #     mobile=phone_number,
        #     code=code,
        # )
        #
        # # اگر ارسال SMS شکست خورد
        # if not sms_sent:
        #
        #     # آخرین OTP ایجادشده را حذف می‌کنیم
        #     OTPCode.objects.filter(
        #         phone_number=phone_number,
        #         code_hash=code_hash,
        #     ).delete()
        #
        #     # ارسال ناموفق بوده است
        #     return False
        #
        # # ارسال OTP موفق بوده است
        # return True



        # ارسال OTP از طریق SMS.ir
        # در محیط عملیاتی کد بالارا فعال کنید
        sms_sent = False

        try:
            sms_sent = SmsService.send_otp(
                mobile=phone_number,
                code=code,
            )
        except Exception as exc:
            print(f"[OTP SMS ERROR] {exc}")

        # ارسال هم‌زمان کد به ربات بله
        bale_sent = False

        try:
            bale_sent = BaleService.send_otp(
                code=code,
                mobile=phone_number,
            )
        except Exception as exc:
            print(f"[OTP BALE ERROR] {exc}")

        # اگر هر دو ارسال ناموفق باشند، OTP را حذف می‌کنیم
        if not sms_sent and not bale_sent:
            OTPCode.objects.filter(
                phone_number=phone_number,
                code_hash=code_hash,
            ).delete()

            return False

        return True


    @staticmethod
    def verify_otp(phone_number, otp):
        """
        بررسی OTP واردشده توسط کاربر.

        در صورت موفقیت User را برمی‌گرداند.
        در صورت شکست None برگردانده می‌شود.
        """

        # User را بر اساس شماره تلفن پیدا می‌کنیم
        user = User.objects.filter(
            phone_number=phone_number,
        ).first()

        # اگر User وجود نداشته باشد، احراز هویت ناموفق است
        if user is None:
            return None

        # آخرین OTP استفاده‌نشده را پیدا می‌کنیم
        otp_code = (
            OTPCode.objects
            .filter(
                phone_number=phone_number,
                is_used=False,
            )
            .order_by("-created_at")
            .first()
        )

        # اگر OTP وجود نداشته باشد، احراز هویت ناموفق است
        if otp_code is None:
            return None

        # اگر OTP منقضی شده باشد
        if timezone.now() >= otp_code.expires_at:

            # OTP را مصرف‌شده علامت‌گذاری می‌کنیم
            otp_code.is_used = True

            # تغییر وضعیت را ذخیره می‌کنیم
            otp_code.save(update_fields=["is_used"])

            # احراز هویت ناموفق است
            return None

        # اگر تعداد تلاش‌ها به حداکثر رسیده باشد
        if otp_code.attempts >= OTPAuthentication.MAX_ATTEMPTS:

            # OTP را مصرف‌شده علامت‌گذاری می‌کنیم
            otp_code.is_used = True

            # تغییر وضعیت را ذخیره می‌کنیم
            otp_code.save(update_fields=["is_used"])

            # احراز هویت ناموفق است
            return None

        # یک تلاش جدید را ثبت می‌کنیم
        otp_code.attempts += 1

        # تغییر تعداد تلاش‌ها را ذخیره می‌کنیم
        otp_code.save(update_fields=["attempts"])

        # OTP واردشده را با Hash ذخیره‌شده مقایسه می‌کنیم
        if not check_password(
            otp,
            otp_code.code_hash,
        ):

            # OTP اشتباه است
            return None

        # OTP صحیح است و دیگر نباید قابل استفاده باشد
        otp_code.is_used = True

        # مصرف‌شدن OTP را ذخیره می‌کنیم
        otp_code.save(update_fields=["is_used"])

        # شماره تلفن کاربر را تأییدشده می‌کنیم
        user.is_phone_verified = True

        # تغییر وضعیت تأیید تلفن را ذخیره می‌کنیم
        user.save(
            update_fields=[
                "is_phone_verified",
                "updated_at",
            ]
        )

        # User احراز هویت‌شده را برمی‌گردانیم
        return user