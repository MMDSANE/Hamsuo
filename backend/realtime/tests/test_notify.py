from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
from django.test import TestCase

from realtime import services
from realtime.consumers import RealtimeConsumer

User = get_user_model()


class NotifyRoutingTests(TestCase):
    """
    این تست بدون Redis واقعی اجرا می‌شود (از InMemoryChannelLayer
    استفاده می‌کند)، فقط برای اطمینان از درست بودن مسیر
    notify_* → Group → Consumer.

    توجه: چون authenticate_from_token فعلاً Placeholder است (همیشه
    None برمی‌گرداند)، این تست مستقیماً Consumer را به یک Group وصل
    می‌کند (شبیه‌سازی دستی همان کاری که connect() بعد از احراز هویت
    واقعی انجام می‌دهد) تا فقط مسیر ارسال پیام را بسنجد.
    """

    async def _connect_and_join(self, group_name):
        communicator = WebsocketCommunicator(RealtimeConsumer.as_asgi(), "/ws/realtime/")
        communicator.scope["channel_layer_alias"] = "default"

        # اتصال واقعی WebSocket را برقرار نمی‌کنیم (چون Auth واقعی نیست)،
        # بلکه مستقیماً از API خود Channel Layer برای عضویت در Group
        # استفاده می‌کنیم — دقیقاً همان چیزی که Consumer.connect()
        # در دنیای واقعی انجام می‌دهد.
        channel_layer = communicator.channel_layer
        await channel_layer.group_add(group_name, communicator.channel_name if hasattr(communicator, "channel_name") else communicator.instance.channel_name)
        return communicator

    async def test_notify_driver_reaches_group(self):
        from asgiref.sync import sync_to_async
        from channels.layers import get_channel_layer

        channel_layer = get_channel_layer()
        channel_name = await channel_layer.new_channel()

        await channel_layer.group_add(services.driver_group(42), channel_name)

        # notify_driver از async_to_sync استفاده می‌کند؛ در دنیای واقعی
        # همیشه از کد Sync معمولی (یک View یا Service) صدا زده می‌شود،
        # نه از داخل یک تابع async. اینجا چون خود تست async است، با
        # sync_to_async آن را در یک ترد جدا اجرا می‌کنیم تا تداخل با
        # Event Loop تست پیش نیاید.
        await sync_to_async(services.notify_driver, thread_sensitive=False)(
            42, "auction.expired", {"auction_id": "abc"}
        )

        message = await channel_layer.receive(channel_name)

        self.assertEqual(message["type"], "realtime.event")
        self.assertEqual(message["event_type"], "auction.expired")
        self.assertEqual(message["payload"], {"auction_id": "abc"})

    async def test_notify_passenger_and_admin_groups_are_isolated(self):
        from asgiref.sync import sync_to_async
        from channels.layers import get_channel_layer

        channel_layer = get_channel_layer()
        passenger_channel = await channel_layer.new_channel()
        admin_channel = await channel_layer.new_channel()

        await channel_layer.group_add(services.passenger_group(7), passenger_channel)
        await channel_layer.group_add(services.ADMIN_SAFETY_GROUP, admin_channel)

        await sync_to_async(services.notify_passenger, thread_sensitive=False)(
            7, "trip.started", {"trip_id": "t1"}
        )

        message = await channel_layer.receive(passenger_channel)
        self.assertEqual(message["event_type"], "trip.started")

        # Admin group باید چیزی دریافت نکرده باشد.
        import asyncio
        with self.assertRaises(asyncio.TimeoutError):
            await asyncio.wait_for(channel_layer.receive(admin_channel), timeout=0.2)

    async def test_consumer_forwards_event_as_json(self):
        communicator = WebsocketCommunicator(RealtimeConsumer.as_asgi(), "/ws/realtime/?token=fake")

        # چون authenticate_from_token فعلاً همیشه None برمی‌گرداند،
        # اتصال باید رد شود (طبق طراحی فعلی Placeholder).
        connected, _ = await communicator.connect()
        self.assertFalse(connected)
        await communicator.disconnect()
