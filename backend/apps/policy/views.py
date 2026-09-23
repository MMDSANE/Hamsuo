"""
Policy Views (Admin Only)
=========================

API مدیریتی Policy — طبق Rule 2 پروژه، هیچ ID‌ای در URL Path نیست.

برای ویرایش یک رکورد مشخص (DiscountCap / TimeWindow / RegionRule)،
همان الگوی `intent_id` در Body (مثل DriverIntentCompleteView) استفاده
شده: شناسه در Body ارسال می‌شود، نه در URL.

PolicySetting نیازی به id ندارد چون `key` خودش یکتا و معنادار است.

جایی که جنریک‌های DRF مستقیم جواب می‌دهند (List / Create) از آن‌ها
استفاده شده؛ برای Update-by-body یک Mixin ساده نوشته شده چون جنریک‌های
پیش‌فرض DRF شناسه را از URL می‌گیرند، نه Body.
"""

from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdmin

from .models import DiscountCap, PolicySetting, RegionRule, TimeWindow
from .serializers import (
    DiscountCapSerializer,
    DiscountCapUpdateSerializer,
    PolicySettingSerializer,
    PolicySettingUpdateSerializer,
    RegionRuleSerializer,
    RegionRuleUpdateSerializer,
    TimeWindowSerializer,
    TimeWindowUpdateSerializer,
)


class PolicyAdminMixin:
    permission_classes = [IsAuthenticated, IsAdmin]


class BodyLookupUpdateMixin(PolicyAdminMixin):
    """
    برای Viewهایی که یک رکورد را با "id" داخل Body پیدا و به‌روزرسانی
    می‌کنند (به‌جای pk در URL).

    Subclass باید model و update_serializer_class را ست کند.
    """

    model = None
    update_serializer_class = None

    def post(self, request):
        record_id = request.data.get("id")

        if not record_id:
            return Response(
                {"detail": "id الزامی است."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            instance = self.model.objects.get(pk=record_id)
        except self.model.DoesNotExist:
            return Response(
                {"detail": "رکورد یافت نشد."},
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = self.update_serializer_class(
            instance,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data, status=status.HTTP_200_OK)


# ---------------------------------------------------------------------------
# PolicySetting
#
# GET  /api/policy/settings/
# POST /api/policy/settings/update/   Body: {key, value, is_active?}
# ---------------------------------------------------------------------------

class PolicySettingListView(PolicyAdminMixin, generics.ListCreateAPIView):
    queryset = PolicySetting.objects.all().order_by("key")

    def get_serializer_class(self):
        if self.request.method == "POST":
            return PolicySettingUpdateSerializer
        return PolicySettingSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        instance = serializer.save()

        return Response(
            PolicySettingSerializer(instance).data,
            status=status.HTTP_201_CREATED,
        )


class PolicySettingUpdateView(PolicyAdminMixin, APIView):

    def post(self, request):
        serializer = PolicySettingUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        instance = serializer.save()

        return Response(
            PolicySettingSerializer(instance).data,
            status=status.HTTP_200_OK,
        )


# ---------------------------------------------------------------------------
# DiscountCap
#
# GET  /api/policy/discount-caps/          لیست
# POST /api/policy/discount-caps/          ساخت رکورد جدید (همان مسیر لیست)
# POST /api/policy/discount-caps/update/   ویرایش — Body: {id, ...}
# ---------------------------------------------------------------------------

class DiscountCapListCreateView(PolicyAdminMixin, generics.ListCreateAPIView):
    queryset = DiscountCap.objects.all().order_by("-created_at")
    serializer_class = DiscountCapSerializer


class DiscountCapUpdateView(BodyLookupUpdateMixin, APIView):
    model = DiscountCap
    update_serializer_class = DiscountCapUpdateSerializer


# ---------------------------------------------------------------------------
# RegionRule
#
# GET  /api/policy/regions/          لیست
# POST /api/policy/regions/          ساخت رکورد جدید (همان مسیر لیست)
# POST /api/policy/regions/update/   ویرایش — Body: {id, ...}
# ---------------------------------------------------------------------------

class RegionRuleListCreateView(PolicyAdminMixin, generics.ListCreateAPIView):
    queryset = RegionRule.objects.all().order_by("name")
    serializer_class = RegionRuleSerializer


class RegionRuleUpdateView(BodyLookupUpdateMixin, APIView):
    model = RegionRule
    update_serializer_class = RegionRuleUpdateSerializer


# ---------------------------------------------------------------------------
# TimeWindow
#
# GET  /api/policy/time-windows/          لیست (?region_rule=<id> اختیاری، Query Param)
# POST /api/policy/time-windows/          ساخت رکورد جدید (همان مسیر لیست)
# POST /api/policy/time-windows/update/   ویرایش — Body: {id, ...}
# ---------------------------------------------------------------------------

class TimeWindowListCreateView(PolicyAdminMixin, generics.ListCreateAPIView):
    serializer_class = TimeWindowSerializer

    def get_queryset(self):
        # region_rule یک Query Param است، نه بخشی از Path — با Rule 2
        # (بدون ID در URL Path) در تناقض نیست و برای فیلتر کردن لیست
        # اختیاری است.
        queryset = TimeWindow.objects.all().order_by("name")
        region_rule_id = self.request.query_params.get("region_rule")

        if region_rule_id:
            queryset = queryset.filter(region_rule_id=region_rule_id)

        return queryset


class TimeWindowUpdateView(BodyLookupUpdateMixin, APIView):
    model = TimeWindow
    update_serializer_class = TimeWindowUpdateSerializer
