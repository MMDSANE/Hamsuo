from django.core.management.base import BaseCommand

from apps.policy.defaults import DEFAULT_MAX_DISCOUNT_PERCENT, SETTING_SPECS
from apps.policy.models import DiscountCap, PolicySetting


class Command(BaseCommand):
    help = (
        "ساخت رکوردهای پیش‌فرض PolicySetting و DiscountCap "
        "تا مدیر سیستم بتواند آن‌ها را از ادمین ویرایش کند. "
        "چندبار اجرا کردن آن امن است و رکوردهای موجود را تغییر نمی‌دهد."
    )

    def handle(self, *args, **options):
        created_settings = 0

        for key, spec in SETTING_SPECS.items():
            _obj, created = PolicySetting.objects.get_or_create(
                key=key,
                defaults={"value": spec.default},
            )
            created_settings += int(created)

        cap_created = False

        if not DiscountCap.objects.exists():
            DiscountCap.objects.create(
                name="Global discount cap",
                max_percent=DEFAULT_MAX_DISCOUNT_PERCENT,
            )
            cap_created = True

        self.stdout.write(
            self.style.SUCCESS(
                f"PolicySetting ساخته‌شده: {created_settings} | "
                f"DiscountCap ساخته‌شده: {int(cap_created)}"
            )
        )
