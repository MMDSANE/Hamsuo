"""
SMS Service
===========

این سرویس مسئول ارسال SMS در HAMSUO است.

در حال حاضر Provider سیستم:
SMS.ir

است.

این Service فقط مسئول ارتباط با Provider است
و نباید منطق OTP یا Authentication را داخل خودش داشته باشد.

OTP توسط Authentication مدیریت می‌شود
و این Service فقط کد دریافت‌شده را برای کاربر ارسال می‌کند.
"""

# کتابخانه requests برای ارسال HTTP Request
import requests

# ابزار logging برای ثبت خطاهای SMS
import logging

# تنظیمات Django برای دریافت API Key و Template ID
from django.conf import settings


# Logger اختصاصی این سرویس را ایجاد می‌کنیم
logger = logging.getLogger(__name__)


class SmsService:
    """
    سرویس ارسال SMS از طریق SMS.ir.
    """

    # آدرس API ارسال OTP در SMS.ir
    SMS_IR_URL = "https://api.sms.ir/v1/send/verify"

    @staticmethod
    def send_otp(mobile: str, code: str) -> bool:
        """
        ارسال کد OTP به شماره تلفن کاربر.

        در صورت موفقیت True
        و در صورت شکست False
        برمی‌گرداند.
        """

        # Headerهای موردنیاز SMS.ir را آماده می‌کنیم
        headers = {
            "Content-Type": "application/json",
            "Accept": "text/plain",
            "x-api-key": settings.SMS_IR_API_KEY,
        }

        # اطلاعات موردنیاز برای ارسال OTP را آماده می‌کنیم
        payload = {
            "mobile": mobile,
            "templateId": settings.SMS_IR_TEMPLATE_ID,
            "parameters": [
                {
                    "name": "OTP",
                    "value": code,
                }
            ],
        }

        try:
            # درخواست ارسال OTP را به SMS.ir ارسال می‌کنیم
            response = requests.post(
                SmsService.SMS_IR_URL,
                headers=headers,
                json=payload,
                timeout=15,
                verify=False,
            )

            # اگر درخواست موفق نباشد
            if not response.ok:

                # خطای Provider را در Log ثبت می‌کنیم
                logger.error(
                    "SMS.ir OTP send failed",
                    extra={
                        "mobile": mobile,
                        "status": response.status_code,
                        "body": response.text,
                    },
                )

                # ارسال ناموفق بوده است
                return False

            # ارسال با موفقیت انجام شده است
            return True

        except requests.RequestException as exc:

            # خطای ارتباط با SMS.ir را ثبت می‌کنیم
            logger.error(
                "SMS.ir OTP send exception",
                extra={
                    "mobile": mobile,
                    "message": str(exc),
                },
            )

            # ارسال ناموفق بوده است
            return False