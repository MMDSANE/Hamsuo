"""
Realtime Services
=================

این فایل تنها نقطه‌ای است که بقیه Appها (auction، trip، matching، ...)
باید برای فرستادن یک Event زنده به یک کاربر صدا بزنند.

معماری خیلی خلاصه:

    یک کاربر لاگین‌شده (Driver یا Passenger) وقتی وارد اپ می‌شود،
    یک اتصال WebSocket باز می‌کند. آن اتصال عضو یک "Group" مخصوص
    همان کاربر می‌شود (مثلاً driver_<user_id>).

    وقتی جایی در Backend (مثلاً accept_auction در auction/services.py)
    یک اتفاق مهم برای آن کاربر رخ می‌دهد، notify_user() صدا زده می‌شود.
    این تابع پیام را به همان Group می‌فرستد و Channels آن را به تمام
    اتصال‌های زنده‌ی همان کاربر Push می‌کند — مثل نوتیفیکیشن آنی
    اسنپ/تپسی، بدون نیاز به Polling.

    اگر کاربر آنلاین نباشد (اتصال WebSocket باز نداشته باشد)، پیام
    گم می‌شود — این لایه Notification تاریخی/دائمی نیست، فقط برای
    وضعیت لحظه‌ای است. برای پیام‌های مهمی که نباید گم شوند (رسید
    پرداخت، اعلان رسمی و ...) باید جدا یک مدل Notification نوشت؛
    خارج از دامنه این فاز است.

نام‌گذاری Groupها (باید همه‌جا دقیقاً همین باشد):

    driver_<user_id>
    passenger_<user_id>
    admin_safety          ← یک Group مشترک برای همه Adminهای آنلاین (SOS)
"""

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
import logging

logger = logging.getLogger("realtime")

def driver_group(user_id) -> str:
    return f"driver_{user_id}"


def passenger_group(user_id) -> str:
    return f"passenger_{user_id}"


ADMIN_SAFETY_GROUP = "admin_safety"


def notify_group(group_name: str, event_type: str, payload: dict) -> None:
    """
    فرستادن یک Event به یک Group.

    مهم: این تابع هرگز نباید باعث Fail شدن یک عملیات Business شود.
    اگر Channels/Redis به هر دلیلی در دسترس نباشد یا خطا بدهد،
    فقط لاگ می‌شود — نه Exception پرتاب می‌شود، نه Transaction اصلی
    (مثل ساخت Auction یا تکمیل Trip) Rollback می‌شود.
    """

    try:
        channel_layer = get_channel_layer()

        if channel_layer is None:
            return

        async_to_sync(channel_layer.group_send)(
            group_name,
            {
                "type": "realtime.event",
                "event_type": event_type,
                "payload": payload,
            },
        )
    except Exception:
        logger.exception(
            "Realtime notify failed (group=%s, event_type=%s) — ignored, "
            "business flow continues.",
            group_name,
            event_type,
        )


def notify_driver(user_id, event_type: str, payload: dict) -> None:
    notify_group(driver_group(user_id), event_type, payload)


def notify_passenger(user_id, event_type: str, payload: dict) -> None:
    notify_group(passenger_group(user_id), event_type, payload)


def notify_admins_safety(event_type: str, payload: dict) -> None:
    notify_group(ADMIN_SAFETY_GROUP, event_type, payload)
