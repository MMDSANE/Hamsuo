"""
Account Authentication Views
============================

این فایل Endpointهای مربوط به Authentication حساب‌های HAMSUO را مدیریت می‌کند.

Endpointهای این فایل:

1. POST /auth/password/login/
   ورود با شماره تلفن و رمز عبور.

2. POST /auth/otp/request/
   درخواست ارسال OTP.

3. POST /auth/otp/verify/
   تأیید OTP و دریافت JWT.
"""

# Response برای برگرداندن پاسخ HTTP
from rest_framework.response import Response

# statusهای استاندارد HTTP
from rest_framework import status

# APIView پایه DRF
from rest_framework.views import APIView

# Serializerهای Authentication
from .serializers import (
    PasswordLoginSerializer,
    RequestOTPSerializer,
    VerifyOTPSerializer,
    UserSerializer,
)

from .services import AccountService

# Authenticationهای مختلف سیستم
from .authentication.password import PasswordAuthentication
from .authentication.otp import OTPAuthentication

# سرویس ساخت JWT
from .authentication.jwt import HamsuoTokenSerializer


class PasswordLoginView(APIView):
    """
    ورود کاربر با شماره تلفن و رمز عبور.
    """

    # این Endpoint قبل از Login نیازی به Authentication ندارد
    authentication_classes = []

    # این Endpoint برای همه قابل دسترسی است
    permission_classes = []

    def post(self, request):
        """
        پردازش درخواست Login با Password.
        """

        # اطلاعات ورودی را با Serializer اعتبارسنجی می‌کنیم
        serializer = PasswordLoginSerializer(
            data=request.data,
        )

        # اگر اطلاعات نامعتبر باشند خطای Validation برمی‌گردانیم
        serializer.is_valid(raise_exception=True)

        # اطلاعات معتبرشده را دریافت می‌کنیم
        phone_number = serializer.validated_data["phone_number"]
        password = serializer.validated_data["password"]

        # احراز هویت کاربر را به Authentication Service می‌سپاریم
        user = PasswordAuthentication.authenticate(
            phone_number=phone_number,
            password=password,
        )

        # اگر Authentication ناموفق باشد
        if user is None:

            # پاسخ خطای احراز هویت را برمی‌گردانیم
            return Response(
                {
                    "detail": "شماره تلفن یا رمز عبور صحیح نیست.",
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )

        # برای User احراز هویت‌شده JWT ایجاد می‌کنیم
        tokens = HamsuoTokenSerializer.get_tokens_for_user(
            user,
        )

        # Tokenها و اطلاعات کاربر را برمی‌گردانیم
        return Response(
            {
                "user": user.id,
                "role": user.role,
                **tokens,
            },
            status=status.HTTP_200_OK,
        )


class RequestOTPView(APIView):
    """
    درخواست ارسال OTP به شماره تلفن.
    """

    # برای درخواست OTP نیازی به JWT نداریم
    authentication_classes = []

    # این Endpoint برای کاربران احرازنشده نیز قابل دسترسی است
    permission_classes = []

    def post(self, request):
        """
        ارسال OTP برای کاربر.
        """

        # اطلاعات ورودی را با Serializer اعتبارسنجی می‌کنیم
        serializer = RequestOTPSerializer(
            data=request.data,
        )

        # اعتبارسنجی اطلاعات ورودی
        serializer.is_valid(raise_exception=True)

        # شماره تلفن را دریافت می‌کنیم
        phone_number = serializer.validated_data["phone_number"]

        # درخواست OTP را به Authentication Service می‌سپاریم
        success = OTPAuthentication.request_otp(
            phone_number=phone_number,
        )

        # اگر ارسال OTP ناموفق باشد
        if not success:

            # پاسخ خطای عمومی برمی‌گردانیم
            return Response(
                {
                    "detail": "امکان ارسال کد تأیید وجود ندارد.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # پاسخ موفقیت را برمی‌گردانیم
        return Response(
            {
                "detail": "کد تأیید ارسال شد.",
            },
            status=status.HTTP_200_OK,
        )


class VerifyOTPView(APIView):
    """
    تأیید OTP و دریافت JWT.
    """

    # قبل از تأیید OTP هنوز JWT نداریم
    authentication_classes = []

    # این Endpoint عمومی است
    permission_classes = []

    def post(self, request):
        """
        بررسی OTP و صدور JWT.
        """

        # اطلاعات ورودی را با Serializer اعتبارسنجی می‌کنیم
        serializer = VerifyOTPSerializer(
            data=request.data,
        )

        # اعتبارسنجی اطلاعات ورودی
        serializer.is_valid(raise_exception=True)

        # شماره تلفن را دریافت می‌کنیم
        phone_number = serializer.validated_data["phone_number"]

        # OTP را دریافت می‌کنیم
        otp = serializer.validated_data["otp"]

        # OTP را به Authentication Service می‌فرستیم
        user = OTPAuthentication.verify_otp(
            phone_number=phone_number,
            otp=otp,
        )

        # اگر OTP نامعتبر باشد
        if user is None:

            # پاسخ خطای احراز هویت را برمی‌گردانیم
            return Response(
                {
                    "detail": "کد تأیید نامعتبر یا منقضی شده است.",
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )

        # برای User تأییدشده JWT ایجاد می‌کنیم
        tokens = HamsuoTokenSerializer.get_tokens_for_user(
            user,
        )

        # Tokenها و اطلاعات User را برمی‌گردانیم
        return Response(
            {
                "user": user.id,
                "role": user.role,
                **tokens,
            },
            status=status.HTTP_200_OK,
        )


class MeView(APIView):
    """
    نمایش و ویرایش اطلاعات پروفایل کاربر فعلی.

    GET:
        اطلاعات کاربر احراز هویت‌شده را برمی‌گرداند.

    PATCH:
        اطلاعات قابل ویرایش کاربر احراز هویت‌شده را بروزرسانی می‌کند.
    """

    def get(self, request):
        """
        دریافت اطلاعات پروفایل کاربر فعلی.
        """

        serializer = UserSerializer(
            request.user,
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )

    def patch(self, request):
        """
        بروزرسانی اطلاعات قابل ویرایش کاربر فعلی.
        """

        serializer = UserSerializer(
            request.user,
            data=request.data,
            partial=True,
        )

        serializer.is_valid(raise_exception=True)

        AccountService.update_user(
            request.user,
            **serializer.validated_data,
        )

        return Response(
            UserSerializer(request.user).data,
            status=status.HTTP_200_OK,
        )