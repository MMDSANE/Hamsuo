# core/exceptions.py

from rest_framework import status
from rest_framework.views import exception_handler as drf_exception_handler
from rest_framework.exceptions import APIException


class BusinessLogicError(APIException):
    """
    خطای عمومی برای نقض قوانین Business Logic.
    مثال: تلاش برای Lock کردن Intent‌ای که قبلاً Lock شده.
    """
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "امکان انجام این عملیات وجود ندارد."
    default_code = "business_logic_error"


class ResourceLockedError(BusinessLogicError):
    """
    خطای اختصاصی برای زمانی که یک منبع (مثل Destination) قفل شده
    و اجازه تغییر ندارد.
    """
    status_code = status.HTTP_409_CONFLICT
    default_detail = "این منبع قفل شده و قابل تغییر نیست."
    default_code = "resource_locked"


class EligibilityError(BusinessLogicError):
    """
    خطای اختصاصی برای رد شدن در Eligibility Check.
    مثال: راننده TrustScore کافی ندارد یا Intent فعال دیگری دارد.
    """
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "شرایط لازم برای این عملیات فراهم نیست."
    default_code = "eligibility_failed"


class InvalidStateTransitionError(BusinessLogicError):
    """
    خطای اختصاصی برای تلاش برای تغییر وضعیت نامعتبر
    (مثال: Lock کردن Intent‌ای که در وضعیت pending نیست).
    """
    status_code = status.HTTP_409_CONFLICT
    default_detail = "تغییر وضعیت درخواستی معتبر نیست."
    default_code = "invalid_state_transition"


def custom_exception_handler(exc, context):
    """
    Exception Handler سراسری DRF.
    فرمت یکنواخت خطا برای همه APIهای Hamsuo فراهم می‌کند:
    {
        "error": true,
        "code": "...",
        "detail": "..."
    }
    این تابع باید در settings.py زیر REST_FRAMEWORK ثبت شود:

    REST_FRAMEWORK = {
        "EXCEPTION_HANDLER": "core.exceptions.custom_exception_handler",
        ...
    }
    """
    response = drf_exception_handler(exc, context)

    if response is not None:
        code = getattr(exc, "default_code", "error")
        response.data = {
            "error": True,
            "code": code,
            "detail": response.data.get("detail", response.data)
            if isinstance(response.data, dict)
            else response.data,
        }

    return response