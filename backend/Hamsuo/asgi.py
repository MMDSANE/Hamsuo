"""
ASGI Entrypoint
===============

قبل از این تغییر، پروژه احتمالاً یک asgi.py ساده و استاندارد Django
داشته (فقط get_asgi_application()). این نسخه همان HTTP معمولی را
حفظ می‌کند و کنارش یک مسیر جدا برای WebSocket اضافه می‌کند.

اجرای Production (به‌جای runserver/gunicorn معمولی):

    daphne -b 0.0.0.0 -p 8000 hamsuo.asgi:application

    یا با uvicorn:

    uvicorn hamsuo.asgi:application --host 0.0.0.0 --port 8000
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "Hamsuo.settings")

# باید قبل از import کردن هر چیزی که به مدل‌ها وابسته است صدا زده شود.
django_asgi_app = get_asgi_application()

from channels.auth import AuthMiddlewareStack  # noqa: E402
from channels.routing import ProtocolTypeRouter, URLRouter  # noqa: E402

from realtime.routing import websocket_urlpatterns  # noqa: E402

application = ProtocolTypeRouter({
    "http": django_asgi_app,
    "websocket": AuthMiddlewareStack(
        URLRouter(websocket_urlpatterns)
    ),
})
