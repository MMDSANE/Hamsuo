"""
AccountService
==============

این سرویس لایه‌ی اصلی منطق کسب‌وکار مربوط به ساخت، دریافت و ویرایش حساب‌های کاربری است.

هدف اصلی این کلاس این است که منطق مربوط به User و Profileهای مختلف
در Viewها پخش نشود و همه‌ی عملیات مربوط به حساب کاربر از یک نقطه مدیریت شود.

این سرویس در حال حاضر وظایف اصلی زیر را دارد:

1. create_user
   ساخت User جدید و ایجاد Profile مناسب بر اساس Role کاربر:
   - DRIVER     -> DriverProfile
   - PASSENGER  -> PassengerProfile
   - ADMIN      -> AdminProfile

2. get_user_by_phone
   پیدا کردن یک کاربر بر اساس شماره تلفن.

3. update_user
   بروزرسانی اطلاعات یک User و ذخیره‌ی تغییرات در دیتابیس.

4. get_user_profile
   بر اساس Role کاربر، Profile مربوط به همان کاربر را برمی‌گرداند.

5. update_driver_profile
   بروزرسانی اطلاعات DriverProfile.

6. update_passenger_profile
   بروزرسانی اطلاعات PassengerProfile.

7. update_admin_profile
   بروزرسانی اطلاعات AdminProfile.

تمام عملیات ساخت و بروزرسانی مهم داخل transaction.atomic انجام می‌شوند
تا اگر بخشی از عملیات با خطا مواجه شد، تغییرات ناقص در دیتابیس باقی نماند.
"""

# ابزار transaction برای اجرای عملیات دیتابیس به صورت اتمیک
from django.db import transaction

# مدل User و Profileهای مربوط به نقش‌های مختلف را وارد می‌کنیم
from .models import (
    User,
    DriverProfile,
    PassengerProfile,
    AdminProfile,
)


class AccountService:
    """
    سرویس مرکزی مدیریت حساب‌های کاربران HAMSUO.

    این کلاس مستقیماً با HTTP یا Request کاری ندارد.
    View فقط اطلاعات را می‌گیرد و منطق حساب کاربر را به این Service می‌سپارد.
    """

    # فیلدهایی که کاربر اجازه دارد از طریق Update عمومی تغییر دهد
    ALLOWED_UPDATE_FIELDS = {
        "first_name",
        "last_name",
        "birth_date",
        "gender",
    }

    # فیلدهایی که از طریق DriverProfile قابل ویرایش هستند
    DRIVER_PROFILE_UPDATE_FIELDS = {
        "national_id",
        "license_number",
        "vehicle_plate",
        "vehicle_model",
        "vehicle_color",
    }

    @staticmethod
    @transaction.atomic
    def create_user(
        phone_number,
        role,
        password=None,
        first_name="",
        last_name="",
        birth_date=None,
        gender=None,
    ):
        """
        ساخت User جدید و ایجاد Profile متناسب با Role.

        نکته:
        این متد فعلاً برای استفاده داخلی سیستم طراحی شده است.
        در مرحله‌ی Register باید اجازه‌ی ساخت ADMIN از طریق ثبت‌نام عمومی داده نشود.
        """

        # بررسی می‌کنیم Role ارسال‌شده یکی از Roleهای معتبر سیستم باشد
        valid_roles = {
            User.Role.DRIVER,
            User.Role.PASSENGER,
            User.Role.ADMIN,
        }

        # اگر Role معتبر نباشد، اجازه ساخت User را نمی‌دهیم
        if role not in valid_roles:
            raise ValueError("Role کاربر معتبر نیست.")

        # یک User جدید با استفاده از UserManager ایجاد می‌کنیم
        user = User.objects.create_user(
            # شماره تلفن کاربر
            phone_number=phone_number,

            # رمز عبور کاربر
            password=password,

            # نقش کاربر در سیستم
            role=role,

            # نام کاربر
            first_name=first_name,

            # نام خانوادگی کاربر
            last_name=last_name,

            # تاریخ تولد کاربر
            birth_date=birth_date,

            # جنسیت کاربر
            gender=gender,
        )

        # اگر نقش کاربر Driver باشد
        if role == User.Role.DRIVER:

            # برای User ساخته‌شده یک DriverProfile ایجاد می‌کنیم
            DriverProfile.objects.create(user=user)

        # اگر نقش کاربر Passenger باشد
        elif role == User.Role.PASSENGER:

            # برای User ساخته‌شده یک PassengerProfile ایجاد می‌کنیم
            PassengerProfile.objects.create(user=user)

        # اگر نقش کاربر Admin باشد
        elif role == User.Role.ADMIN:

            # برای User ساخته‌شده یک AdminProfile ایجاد می‌کنیم
            AdminProfile.objects.create(user=user)

        # User ساخته‌شده را برمی‌گردانیم
        return user

    @staticmethod
    def get_user_by_phone(phone_number):
        """
        پیدا کردن User بر اساس شماره تلفن.

        اگر کاربر وجود نداشته باشد، None برگردانده می‌شود.
        """

        # کاربری که شماره تلفنش برابر phone_number است را پیدا می‌کنیم
        return User.objects.filter(
            phone_number=phone_number
        ).first()

    @staticmethod
    @transaction.atomic
    def update_user(user, **validated_data):
        """
        بروزرسانی اطلاعات User.

        validated_data باید شامل فیلدهایی باشد که قبلاً
        توسط Serializer اعتبارسنجی شده‌اند.
        """

        # لیست فیلدهایی که واقعاً تغییر کرده‌اند را نگه می‌داریم
        updated_fields = []

        # تمام فیلدهای دریافت‌شده را یکی‌یکی پردازش می‌کنیم
        for field, value in validated_data.items():

            # بررسی می‌کنیم فیلد موردنظر اجازه‌ی ویرایش دارد یا خیر
            if field not in AccountService.ALLOWED_UPDATE_FIELDS:

                # در صورت ارسال فیلد غیرمجاز، عملیات را متوقف می‌کنیم
                raise ValueError(
                    f"فیلد {field} قابل ویرایش نیست."
                )

            # مقدار جدید را روی فیلد مربوطه قرار می‌دهیم
            setattr(user, field, value)

            # نام فیلد تغییرکرده را به لیست اضافه می‌کنیم
            updated_fields.append(field)

        # اگر حداقل یک فیلد تغییر کرده باشد
        if updated_fields:

            # updated_at را نیز هنگام ذخیره تغییر می‌دهیم
            updated_fields.append("updated_at")

            # فقط فیلدهای تغییرکرده را در دیتابیس ذخیره می‌کنیم
            user.save(update_fields=updated_fields)

        # User بروزشده را برمی‌گردانیم
        return user

    @staticmethod
    def get_user_profile(user):
        """
        Profile مربوط به User را بر اساس Role برمی‌گرداند.

        Driver     -> DriverProfile
        Passenger  -> PassengerProfile
        Admin      -> AdminProfile

        اگر Profile وجود نداشته باشد، None برگردانده می‌شود.
        """

        # اگر User یک Driver باشد
        if user.role == User.Role.DRIVER:

            # DriverProfile مربوط به User را برمی‌گردانیم
            return getattr(user, "driver_profile", None)

        # اگر User یک Passenger باشد
        if user.role == User.Role.PASSENGER:

            # PassengerProfile مربوط به User را برمی‌گردانیم
            return getattr(user, "passenger_profile", None)

        # اگر User یک Admin باشد
        if user.role == User.Role.ADMIN:

            # AdminProfile مربوط به User را برمی‌گردانیم
            return getattr(user, "admin_profile", None)

        # اگر Role ناشناخته باشد، Profileای وجود ندارد
        return None

    @staticmethod
    @transaction.atomic
    def update_driver_profile(user, **validated_data):
        """
        بروزرسانی DriverProfile مربوط به یک Driver.

        فقط اطلاعات مربوط به خودرو و اطلاعات هویتی راننده
        از این مسیر قابل تغییر هستند.

        فیلدهای سیستمی مانند is_verified و is_active_driver
        از این Service قابل تغییر نیستند.
        """

        # بررسی می‌کنیم User واقعاً Driver باشد
        if user.role != User.Role.DRIVER:
            raise ValueError(
                "فقط Driver می‌تواند DriverProfile داشته باشد."
            )

        # Profile موجود راننده را دریافت می‌کنیم
        profile = getattr(user, "driver_profile", None)

        # اگر Profile وجود نداشته باشد، آن را ایجاد می‌کنیم
        if profile is None:
            profile = DriverProfile.objects.create(user=user)

        # لیست فیلدهایی که واقعاً تغییر کرده‌اند را نگه می‌داریم
        updated_fields = []

        # تمام فیلدهای دریافت‌شده را یکی‌یکی پردازش می‌کنیم
        for field, value in validated_data.items():

            # بررسی می‌کنیم فیلد موردنظر اجازه‌ی ویرایش دارد یا خیر
            if field not in AccountService.DRIVER_PROFILE_UPDATE_FIELDS:

                # در صورت ارسال فیلد غیرمجاز، عملیات را متوقف می‌کنیم
                raise ValueError(
                    f"فیلد {field} قابل ویرایش نیست."
                )

            # مقدار جدید را روی فیلد مربوطه قرار می‌دهیم
            setattr(profile, field, value)

            # نام فیلد تغییرکرده را به لیست اضافه می‌کنیم
            updated_fields.append(field)

        # اگر حداقل یک فیلد تغییر کرده باشد
        if updated_fields:

            # updated_at را نیز هنگام ذخیره تغییر می‌دهیم
            updated_fields.append("updated_at")

            # فقط فیلدهای تغییرکرده را در دیتابیس ذخیره می‌کنیم
            profile.save(update_fields=updated_fields)

        # DriverProfile بروزشده را برمی‌گردانیم
        return profile

    @staticmethod
    @transaction.atomic
    def update_passenger_profile(user, **validated_data):
        """
        بروزرسانی PassengerProfile مربوط به یک Passenger.

        در وضعیت فعلی PassengerProfile فیلد قابل ویرایش خاصی ندارد
        و وضعیت Verification فقط توسط سیستم مدیریت می‌شود.
        """

        # بررسی می‌کنیم User واقعاً Passenger باشد
        if user.role != User.Role.PASSENGER:
            raise ValueError(
                "فقط Passenger می‌تواند PassengerProfile داشته باشد."
            )

        # Profile موجود مسافر را دریافت می‌کنیم
        profile = getattr(user, "passenger_profile", None)

        # اگر Profile وجود نداشته باشد، آن را ایجاد می‌کنیم
        if profile is None:
            profile = PassengerProfile.objects.create(user=user)

        # چون فعلاً فیلد قابل ویرایشی برای PassengerProfile نداریم
        # اگر داده‌ای ارسال شده باشد، آن را غیرمجاز اعلام می‌کنیم
        if validated_data:
            raise ValueError(
                "در حال حاضر هیچ فیلدی از PassengerProfile قابل ویرایش نیست."
            )

        # PassengerProfile را برمی‌گردانیم
        return profile

    @staticmethod
    @transaction.atomic
    def update_admin_profile(user, **validated_data):
        """
        بروزرسانی AdminProfile مربوط به یک Admin.

        در وضعیت فعلی AdminProfile فیلد قابل ویرایش خاصی ندارد
        و اطلاعات آن توسط سیستم مدیریت می‌شود.
        """

        # بررسی می‌کنیم User واقعاً Admin باشد
        if user.role != User.Role.ADMIN:
            raise ValueError(
                "فقط Admin می‌تواند AdminProfile داشته باشد."
            )

        # Profile موجود Admin را دریافت می‌کنیم
        profile = getattr(user, "admin_profile", None)

        # اگر Profile وجود نداشته باشد، آن را ایجاد می‌کنیم
        if profile is None:
            profile = AdminProfile.objects.create(user=user)

        # چون فعلاً فیلد قابل ویرایشی برای AdminProfile نداریم
        # اگر داده‌ای ارسال شده باشد، آن را غیرمجاز اعلام می‌کنیم
        if validated_data:
            raise ValueError(
                "در حال حاضر هیچ فیلدی از AdminProfile قابل ویرایش نیست."
            )

        # AdminProfile را برمی‌گردانیم
        return profile
