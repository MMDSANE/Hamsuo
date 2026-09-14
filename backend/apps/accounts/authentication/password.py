"""
Password Authentication
=======================

این فایل منطق احراز هویت با شماره تلفن و رمز عبور را مدیریت می‌کند.

این فایل مستقیماً با HTTP یا View کاری ندارد.
"""

# مدل User پروژه را وارد می‌کنیم
from apps.accounts.models import User


class PasswordAuthentication:
    """
    مدیریت احراز هویت کاربران با Password.
    """

    @staticmethod
    def authenticate(phone_number, password):
        """
        احراز هویت User با شماره تلفن و رمز عبور.

        در صورت موفقیت User را برمی‌گرداند.
        در صورت نامعتبر بودن اطلاعات None برمی‌گرداند.
        """

        # کاربر را بر اساس شماره تلفن پیدا می‌کنیم
        user = User.objects.filter(
            phone_number=phone_number,
        ).first()

        # اگر کاربر وجود نداشته باشد، احراز هویت ناموفق است
        if user is None:
            return None

        # اگر حساب کاربر غیرفعال باشد، اجازه ورود نمی‌دهیم
        if not user.is_active:
            return None

        # اگر شماره تلفن تأیید نشده باشد، اجازه ورود نمی‌دهیم
        if not user.is_phone_verified:
            return None

        # رمز عبور را با Password Hash ذخیره‌شده مقایسه می‌کنیم
        if not user.check_password(password):
            return None

        # اگر تمام بررسی‌ها موفق باشند، User را برمی‌گردانیم
        return user