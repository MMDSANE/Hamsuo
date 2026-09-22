"""
Policy URLs (Admin Only)

طبق Rule 2 پروژه، هیچ ID‌ای در Path نیست. برای ویرایش یک رکورد مشخص،
"id" در Body ارسال می‌شود (به همان endpoint .../update/).

این urls.py باید در urls.py اصلی پروژه include شود، مثلاً:

    path("api/policy/", include("apps.policy.urls")),
"""

from django.urls import path

from . import views

app_name = "policy"

urlpatterns = [
    path("settings/", views.PolicySettingListView.as_view(), name="settings-list"),
    path("settings/update/", views.PolicySettingUpdateView.as_view(), name="settings-update"),

    # GET لیست، POST ساخت رکورد جدید — هر دو روی همین یک مسیر.
    path("discount-caps/", views.DiscountCapListCreateView.as_view(), name="discount-caps-list-create"),
    path("discount-caps/update/", views.DiscountCapUpdateView.as_view(), name="discount-caps-update"),

    path("regions/", views.RegionRuleListCreateView.as_view(), name="regions-list-create"),
    path("regions/update/", views.RegionRuleUpdateView.as_view(), name="regions-update"),

    path("time-windows/", views.TimeWindowListCreateView.as_view(), name="time-windows-list-create"),
    path("time-windows/update/", views.TimeWindowUpdateView.as_view(), name="time-windows-update"),
]
