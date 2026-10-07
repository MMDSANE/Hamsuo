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
    RegisterView,
    DriverApplicationView,
    DriverApplicationListView,
    DriverApplicationReviewView,
    MeView,
    AdminUserListView,
    AdminUserDetailView,
    AdminUserExportView,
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

    # ثبت نام
    path(
        "auth/register/",
        RegisterView.as_view(),
        name="register",
    ),

    # درخواست یوزر برای تبدیل از مسافر به راننده
    path(
        "driver/apply/",
        DriverApplicationView.as_view(),
        name="driver-application",
    ),

    path(
        "admin/driver-applications/",
        DriverApplicationListView.as_view(),
        name="admin-driver-applications",
    ),

    path(
        "admin/driver-applications/review/",
        DriverApplicationReviewView.as_view(),
        name="admin-driver-application-review",
    ),

    # دریافت اطلاعات شخص و ارسال برای رفتن به پروفایل
    path(
        "me/",
        MeView.as_view(),
        name="me",
    ),

    # لیست کاربران
    # GET /api/accounts/admin/users/
    # GET /api/accounts/admin/users/?role=passenger
    # GET /api/accounts/admin/users/?role=driver
    # GET /api/accounts/admin/users/?role=admin
    path(
        "admin/users/",
        AdminUserListView.as_view(),
        name="admin-user-list",
    ),

    path(
        "admin/users/detail/",
        AdminUserDetailView.as_view(),
        name="admin-user-detail",
    ),

    path(
        "admin/users/export/",
        AdminUserExportView.as_view(),
        name="admin-user-export",
    ),
]
