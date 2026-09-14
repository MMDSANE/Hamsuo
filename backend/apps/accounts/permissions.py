"""
Account Permissions
===================

این فایل Permissionهای مربوط به Role کاربران HAMSUO را مدیریت می‌کند.

Roleهای اصلی:
- DRIVER
- PASSENGER
- ADMIN
"""

# کلاس پایه Permission در DRF
from rest_framework.permissions import BasePermission

# مدل User پروژه
from apps.accounts.models import User


class IsDriver(BasePermission):
    """
    فقط Driverها اجازه دسترسی دارند.
    """

    # بررسی Permission کاربر
    def has_permission(self, request, view):

        # بررسی می‌کنیم کاربر احراز هویت شده و Driver باشد
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.DRIVER
        )


class IsPassenger(BasePermission):
    """
    فقط Passengerها اجازه دسترسی دارند.
    """

    # بررسی Permission کاربر
    def has_permission(self, request, view):

        # بررسی می‌کنیم کاربر احراز هویت شده و Passenger باشد
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.PASSENGER
        )


class IsAdmin(BasePermission):
    """
    فقط Adminها اجازه دسترسی دارند.
    """

    # بررسی Permission کاربر
    def has_permission(self, request, view):

        # بررسی می‌کنیم کاربر احراز هویت شده و Admin باشد
        return (
            request.user
            and request.user.is_authenticated
            and request.user.role == User.Role.ADMIN
        )


class IsDriverOrPassenger(BasePermission):
    """
    Driver و Passenger هر دو اجازه دسترسی دارند.
    """

    # بررسی Permission کاربر
    def has_permission(self, request, view):

        # بررسی می‌کنیم کاربر احراز هویت شده باشد
        if not request.user or not request.user.is_authenticated:
            return False

        # Roleهای مجاز را بررسی می‌کنیم
        return request.user.role in {
            User.Role.DRIVER,
            User.Role.PASSENGER,
        }