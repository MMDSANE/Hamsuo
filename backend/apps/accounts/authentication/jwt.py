"""
JWT Authentication
==================

این فایل مسئول ساخت JWT Tokenهای اختصاصی HAMSUO است.

احراز هویت واقعی در PasswordAuthentication و OTPAuthentication
انجام می‌شود و این فایل فقط مسئول صدور Token است.
"""

# Serializer پایه SimpleJWT
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

# مدل User پروژه
from apps.accounts.models import User


class HamsuoTokenSerializer(TokenObtainPairSerializer):
    """
    Serializer اختصاصی JWT برای HAMSUO.
    """

    @classmethod
    def get_token(cls, user):
        """
        ساخت JWT Token برای User.
        """

        # Token پایه را از SimpleJWT دریافت می‌کنیم
        token = super().get_token(user)

        # شناسه User را داخل Token قرار می‌دهیم
        token["user_id"] = str(user.id)

        # شماره تلفن User را داخل Token قرار می‌دهیم
        token["phone_number"] = user.phone_number

        # Role User را داخل Token قرار می‌دهیم
        token["role"] = user.role

        # Token نهایی را برمی‌گردانیم
        return token

    @classmethod
    def get_tokens_for_user(cls, user):
        """
        ساخت Access و Refresh Token برای User.

        این متد برای Login با Password و OTP استفاده می‌شود.
        """

        # Token پایه را برای User ایجاد می‌کنیم
        refresh = cls.get_token(user)

        # اطلاعات Refresh و Access Token را برمی‌گردانیم
        return {
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }