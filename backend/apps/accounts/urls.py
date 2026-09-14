"""
Account URLs
============

مسیرهای مربوط به Authentication و Account.
"""

# ابزار ساخت URL
from django.urls import path

# Viewهای Authentication
from .views import (
    PasswordLoginView,
    RequestOTPView,
    VerifyOTPView,
    MeView,
)


urlpatterns = [
    # ورود با شماره تلفن و Password
    path(
        "auth/password/login/",
        PasswordLoginView.as_view(),
        name="password-login",
    ),

    # درخواست OTP
    path(
        "auth/otp/request/",
        RequestOTPView.as_view(),
        name="request-otp",
    ),

    # تأیید OTP
    path(
        "auth/otp/verify/",
        VerifyOTPView.as_view(),
        name="verify-otp",
    ),

    # دریافت اطلاعات شخص و ارسال برای رفتن به پروفایل
    path(
        "me/",
        MeView.as_view(),
        name="me",
    ),
]