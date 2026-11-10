from decimal import Decimal

from django.core.management.base import BaseCommand

from apps.policy import defaults
from apps.policy.models import PolicySetting

# مقدار اولیه فقط برای ساخت رکورد؛ بعد از آن از پنل ادمین تغییر می‌کند.
INITIAL_VALUES = {
    defaults.MAX_PASSENGERS_PER_TRIP: Decimal("4"),
    defaults.ADDITIONAL_PASSENGER_WINDOW_SECONDS: Decimal("60"),
    defaults.MULTI_PASSENGER_ENABLED: Decimal("1"),
}


class Command(BaseCommand):
    help = (
        "ساخت رکوردهای گمشده‌ی PolicySetting (فعلاً تنظیمات چندمسافره). "
        "چندبار اجرا کردن امن است و رکوردهای موجود را تغییر نمی‌دهد."
    )

    def handle(self, *args, **options):
        created = 0

        for key, value in INITIAL_VALUES.items():
            _obj, was_created = PolicySetting.objects.get_or_create(
                key=key,
                defaults={"value": value},
            )
            created += int(was_created)

        self.stdout.write(
            self.style.SUCCESS(f"PolicySetting ساخته‌شده: {created}")
        )