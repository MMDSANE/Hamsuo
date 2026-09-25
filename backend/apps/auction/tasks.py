"""
Auction Tasks
=============

اولین Task پس‌زمینه پروژه.

apps.auction.services.expire_due_auctions() از قبل نوشته و تست شده
بود؛ فقط هیچ‌کس آن را به‌صورت خودکار صدا نمی‌زد. این فایل همان تابع
را هر چند ثانیه (طبق CELERY_BEAT_SCHEDULE در settings.py) اجرا می‌کند.
"""

from celery import shared_task


@shared_task(name="auction.expire_due_auctions")
def expire_due_auctions_task():
    """
    Wrapper نازک روی expire_due_auctions().

    Import تابع اصلی داخل خود Task است (نه بالای فایل) تا در لحظه
    بارگذاری Celery، وابستگی چرخه‌ای با تنظیمات Django پیش نیاید.

    خروجی: تعداد Auctionهایی که در این اجرا Expire شدند
    (برای دیدن در لاگ Celery Worker مفید است).
    """

    from apps.auction.services import expire_due_auctions

    count = expire_due_auctions()

    return count
