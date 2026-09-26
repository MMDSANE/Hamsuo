from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import DriverProfile, PassengerProfile, User, DriverApplication


class DriverProfileInline(admin.StackedInline):
    model = DriverProfile
    extra = 0
    can_delete = False

    fields = (
        "rating",
        "national_id",
        "license_number",
        "vehicle_plate",
        "vehicle_model",
        "vehicle_color",
        "is_verified",
        "is_active_driver",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )


class PassengerProfileInline(admin.StackedInline):
    model = PassengerProfile
    extra = 0
    can_delete = False

    fields = (
        "is_verified",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    model = User

    list_display = (
        "phone_number",
        "full_name",
        "role",
        "is_phone_verified",
        "is_active",
        "is_staff",
        "created_at",
    )

    list_display_links = (
        "phone_number",
        "full_name",
    )

    list_filter = (
        "role",
        "gender",
        "is_phone_verified",
        "is_active",
        "is_staff",
        "created_at",
    )

    search_fields = (
        "phone_number",
        "first_name",
        "last_name",
    )

    ordering = (
        "-created_at",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
        "last_login",
    )

    fieldsets = (
        (
            "اطلاعات حساب",
            {
                "fields": (
                    "phone_number",
                    "password",
                    "role",
                )
            },
        ),
        (
            "اطلاعات شخصی",
            {
                "fields": (
                    "first_name",
                    "last_name",
                    "birth_date",
                    "gender",
                )
            },
        ),
        (
            "وضعیت حساب",
            {
                "fields": (
                    "is_phone_verified",
                    "is_active",
                    "is_staff",
                    "is_superuser",
                )
            },
        ),
        (
            "دسترسی‌ها",
            {
                "fields": (
                    "groups",
                    "user_permissions",
                )
            },
        ),
        (
            "اطلاعات سیستمی",
            {
                "fields": (
                    "id",
                    "last_login",
                    "created_at",
                    "updated_at",
                )
            },
        ),
    )

    add_fieldsets = (
        (
            "ایجاد کاربر",
            {
                "classes": ("wide",),
                "fields": (
                    "phone_number",
                    "password1",
                    "password2",
                    "role",
                    "is_phone_verified",
                    "is_active",
                    "is_staff",
                ),
            },
        ),
    )

    filter_horizontal = (
        "groups",
        "user_permissions",
    )

    def get_inline_instances(self, request, obj=None):
        if not obj:
            return []

        inlines = []

        if obj.role == User.Role.DRIVER:
            inlines.append(DriverProfileInline(self.model, self.admin_site))

        elif obj.role == User.Role.PASSENGER:
            inlines.append(PassengerProfileInline(self.model, self.admin_site))

        return inlines


@admin.register(DriverProfile)
class DriverProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "national_id",
        "license_number",
        "vehicle_plate",
        "vehicle_model",
        "is_verified",
        "is_active_driver",
        "created_at",
    )

    list_filter = (
        "is_verified",
        "is_active_driver",
        "created_at",
    )

    search_fields = (
        "user__phone_number",
        "user__first_name",
        "user__last_name",
        "national_id",
        "license_number",
        "vehicle_plate",
        "vehicle_model",
    )

    autocomplete_fields = (
        "user",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = (
        "-created_at",
    )


@admin.register(PassengerProfile)
class PassengerProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "is_verified",
        "created_at",
    )

    list_filter = (
        "is_verified",
        "created_at",
    )

    search_fields = (
        "user__phone_number",
        "user__first_name",
        "user__last_name",
    )

    autocomplete_fields = (
        "user",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = (
        "-created_at",
    )


@admin.register(DriverApplication)
class DriverApplicationAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "national_id",
        "license_number",
        "vehicle_plate",
        "vehicle_model",
        "status",
        "created_at",
        "updated_at",
    )

    list_filter = (
        "status",
        "created_at",
        "updated_at",
    )

    search_fields = (
        "user__phone_number",
        "national_id",
        "license_number",
        "vehicle_plate",
        "vehicle_model",
    )

    readonly_fields = (
        "id",
        "created_at",
        "updated_at",
    )

    ordering = ("-created_at",)

    list_per_page = 25
