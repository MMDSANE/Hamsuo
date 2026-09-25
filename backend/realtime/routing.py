"""
Realtime Routing
================

نگاشت مسیرهای WebSocket به Consumer مربوطه.

این فایل باید در hamsuo/asgi.py استفاده شود (نمونه در آن فایل هست).
"""

from django.urls import re_path

from . import consumers

websocket_urlpatterns = [
    re_path(r"^ws/realtime/$", consumers.RealtimeConsumer.as_asgi()),
]
