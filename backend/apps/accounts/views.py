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
from rest_framework.permissions import IsAuthenticated
# statusهای استاندارد HTTP
from rest_framework import status
from django.db.models import Q
from django.core.paginator import Paginator
# APIView پایه DRF
from rest_framework.views import APIView
from rest_framework.permissions import AllowAny
from apps.accounts.permissions import IsPassenger, IsAdmin
from .exports import MAX_EXPORT_ROWS, build_users_csv_response
# Serializerهای Authentication
from .serializers import (
    PasswordLoginSerializer,
    RequestOTPSerializer,
    VerifyOTPSerializer,
    UserSerializer,
    RegisterSerializer,
    DriverApplicationSerializer,
    DriverApplicationReviewSerializer,
    AdminUserListSerializer,
    AdminUserDetailSerializer,
    AdminUserDetailRequestSerializer,
    AdminUserFilterSerializer,
    DriverApplicationListRequestSerializer,
    DriverApplicationAdminSerializer,
)
from .models import User, DriverApplication

from .services import AccountService, get_admin_user_queryset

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


class RegisterView(APIView):
    """
    ثبت‌نام اولیه کاربر جدید.

    Registration فقط با شماره تلفن انجام می‌شود.

    کاربر جدید به‌صورت پیش‌فرض Passenger ساخته می‌شود
    و بعداً می‌تواند اطلاعات پروفایل خود را تکمیل کند
    و در صورت نیاز درخواست Driver شدن بدهد.
    """

    permission_classes = [AllowAny]

    def post(self, request):
        """
        ایجاد حساب کاربری جدید.
        """

        # اعتبارسنجی شماره تلفن.
        serializer = RegisterSerializer(
            data=request.data,
        )

        serializer.is_valid(
            raise_exception=True,
        )

        try:
            # ایجاد User و PassengerProfile.
            user = AccountService.register_user(
                **serializer.validated_data,
            )

        except ValueError as exc:
            return Response(
                {
                    "detail": str(exc),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "message": "حساب کاربری با موفقیت ایجاد شد.",
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class DriverApplicationView(APIView):
    """
    ثبت درخواست Driver شدن توسط Passenger.

    کاربر باید ابتدا وارد حساب خود شده باشد.
    اطلاعات درخواست توسط Serializer اعتبارسنجی می‌شود
    و ایجاد درخواست توسط AccountService انجام می‌شود.

    توجه:
    ثبت درخواست باعث تغییر Role نمی‌شود.
    تا زمان تأیید Admin، کاربر همچنان Passenger است.
    """

    permission_classes = [
        IsAuthenticated,
        IsPassenger,
    ]

    def post(self, request):
        """
        ایجاد درخواست Driver شدن.
        """

        # اعتبارسنجی اطلاعات درخواست.
        serializer = DriverApplicationSerializer(
            data=request.data,
        )

        serializer.is_valid(
            raise_exception=True,
        )

        try:
            # ایجاد درخواست توسط Service.
            application = AccountService.apply_for_driver(
                user=request.user,
                **serializer.validated_data,
            )

        except ValueError as exc:
            return Response(
                {
                    "detail": str(exc),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            DriverApplicationSerializer(application).data,
            status=status.HTTP_201_CREATED,
        )


class DriverApplicationListView(APIView):
    """
    نمایش لیست درخواست‌های Driver برای Admin.

    فقط Admin اجازه مشاهده درخواست‌ها را دارد.

    Pagination از طریق Body انجام می‌شود
    و هیچ Query Parameterای در URL استفاده نمی‌شود.
    """

    permission_classes = [
        IsAuthenticated,
        IsAdmin,
    ]

    def post(self, request):
        """
        دریافت تنظیمات Pagination و
        برگرداندن لیست درخواست‌های Driver.
        """

        request_serializer = DriverApplicationListRequestSerializer(
            data=request.data,
        )

        request_serializer.is_valid(
            raise_exception=True,
        )

        page = request_serializer.validated_data["page"]
        page_size = request_serializer.validated_data["page_size"]

        applications = (
            DriverApplication.objects
            .select_related("user")
            .order_by("-created_at")
        )

        total_count = applications.count()

        start = (page - 1) * page_size
        end = start + page_size

        paginated_applications = applications[
            start:end
        ]

        serializer = DriverApplicationAdminSerializer(
            paginated_applications,
            many=True,
        )

        return Response(
            {
                "count": total_count,
                "page": page,
                "page_size": page_size,
                "results": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

class DriverApplicationReviewView(APIView):
    """
    بررسی درخواست Driver توسط Admin.

    Admin می‌تواند با یک Endpoint درخواست را
    تأیید یا رد کند.

    application_id و تصمیم Admin
    هر دو از داخل Body دریافت می‌شوند.
    """

    permission_classes = [
        IsAuthenticated,
        IsAdmin,
    ]

    def post(self, request):
        serializer = DriverApplicationReviewSerializer(
            data=request.data,
        )

        serializer.is_valid(
            raise_exception=True,
        )

        application_id = serializer.validated_data.pop(
            "application_id"
        )

        try:
            application = (
                DriverApplication.objects
                .select_related("user")
                .get(id=application_id)
            )

        except DriverApplication.DoesNotExist:
            return Response(
                {
                    "detail": "درخواست پیدا نشد.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            application = AccountService.review_driver_application(
                application=application,
                **serializer.validated_data,
            )

        except ValueError as exc:
            return Response(
                {
                    "detail": str(exc),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            DriverApplicationAdminSerializer(application).data,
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


class AdminUserListView(APIView):
    """
    نمایش لیست کاربران برای Admin.

    قابلیت‌ها:
        - فیلتر بر اساس Role
        - جستجو بر اساس شماره تلفن
        - جستجو بر اساس نام و نام خانوادگی
        - Pagination

    مثال:

        GET /api/accounts/admin/users/

        GET /api/accounts/admin/users/?role=driver

        GET /api/accounts/admin/users/?search=0939

        GET /api/accounts/admin/users/?role=driver&search=mohammad

        GET /api/accounts/admin/users/?page=2&page_size=20
    """

    permission_classes = [
        IsAuthenticated,
        IsAdmin,
    ]

    def get(self, request):
        """
        دریافت لیست کاربران و اعمال فیلترهای درخواست.
        """

        users = User.objects.all()

        # -------------------------
        # Role Filter
        # -------------------------

        role = request.query_params.get("role")

        if role:
            if role not in User.Role.values:
                return Response(
                    {
                        "detail": "Role نامعتبر است."
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            users = users.filter(
                role=role,
            )

        # -------------------------
        # Search
        # -------------------------

        search = request.query_params.get("search")

        if search:
            users = users.filter(
                Q(phone_number__icontains=search)
                | Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
            )

        # -------------------------
        # Ordering
        # -------------------------

        users = users.order_by(
            "-created_at",
        )

        # -------------------------
        # Pagination
        # -------------------------

        page = request.query_params.get(
            "page",
            1,
        )

        page_size = request.query_params.get(
            "page_size",
            20,
        )

        try:
            page = int(page)
            page_size = int(page_size)

        except ValueError:
            return Response(
                {
                    "detail": (
                        "page و page_size باید عدد باشند."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if page < 1:
            return Response(
                {
                    "detail": (
                        "page باید بزرگ‌تر از صفر باشد."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if page_size < 1 or page_size > 100:
            return Response(
                {
                    "detail": (
                        "page_size باید بین 1 تا 100 باشد."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        total_count = users.count()

        start = (page - 1) * page_size
        end = start + page_size

        paginated_users = users[start:end]

        serializer = AdminUserListSerializer(
            paginated_users,
            many=True,
        )

        return Response(
            {
                "count": total_count,
                "page": page,
                "page_size": page_size,
                "results": serializer.data,
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        """
        POST /api/accounts/admin/users/

        بدنه: page, page_size, search, role[], is_active, is_phone_verified,
        driver_verified, driver_active, created_from/to, ordering
        """

        params = AdminUserFilterSerializer(data=request.data)
        params.is_valid(raise_exception=True)

        filters = dict(params.validated_data)
        page = filters.pop("page")
        page_size = filters.pop("page_size")

        queryset = get_admin_user_queryset(**filters)

        paginator = Paginator(queryset, page_size)
        page_object = paginator.get_page(page)  # صفحهٔ خارج از محدوده → آخرین صفحه

        data = AdminUserListSerializer(
            page_object.object_list, many=True
        ).data

        return Response(
            {
                "count": paginator.count,
                "page": page_object.number,
                "page_size": page_size,
                "total_pages": paginator.num_pages,
                "results": data,
            },
            status=status.HTTP_200_OK,
        )

class AdminUserExportView(APIView):
    """
    POST /api/accounts/admin/users/export/

    همان بدنه‌ی list (page و page_size نادیده گرفته می‌شوند)،
    پس CSV دقیقاً همان فیلتر و مرتب‌سازی جدول را دارد.
    """

    permission_classes = [
        IsAuthenticated,
        IsAdmin,
    ]

    def post(self, request):
        params = AdminUserFilterSerializer(data=request.data)
        params.is_valid(raise_exception=True)

        filters = dict(params.validated_data)
        filters.pop("page", None)
        filters.pop("page_size", None)

        queryset = get_admin_user_queryset(**filters)
        total = queryset.count()

        if total == 0:
            return Response(
                {"detail": "نتیجه‌ای برای خروجی گرفتن وجود ندارد."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if total > MAX_EXPORT_ROWS:
            return Response(
                {
                    "detail": (
                        f"تعداد نتایج ({total}) بیشتر از سقف خروجی "
                        f"({MAX_EXPORT_ROWS}) است. فیلتر را محدودتر کنید."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return build_users_csv_response(queryset, total)

class AdminUserDetailView(APIView):
    """
    نمایش جزئیات کامل یک User برای Admin.

    شناسه User از داخل Body دریافت می‌شود
    تا ID در URL قرار نگیرد.
    """

    permission_classes = [
        IsAuthenticated,
        IsAdmin,
    ]

    def post(self, request):
        """
        دریافت User ID و برگرداندن اطلاعات کامل User.
        """

        serializer = AdminUserDetailRequestSerializer(
            data=request.data,
        )

        serializer.is_valid(
            raise_exception=True,
        )

        user_id = serializer.validated_data["user_id"]

        try:
            user = (
                User.objects
                .prefetch_related(
                    "passenger_profile",
                    "driver_profile",
                    "admin_profile",
                )
                .get(id=user_id)
            )

        except User.DoesNotExist:
            return Response(
                {
                    "detail": "کاربر پیدا نشد."
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = AdminUserDetailSerializer(
            user,
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK,
        )