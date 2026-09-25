"""
Celery App
==========

این فایل نقطه ورود Celery برای کل پروژه است.

Celery چیست (خیلی خلاصه):
    یک سیستم برای اجرای کارها در پس‌زمینه، جدا از Request/Response.
    مثال دقیقاً همین پروژه: "هر چند ثانیه یک‌بار برو چک کن کدام
    Auctionها منقضی شده‌اند" — این کار نباید داخل یک View اتفاق بیفتد،
    چون هیچ کاربری چنین Requestی نمی‌زند. Celery Beat این کار را
    زمان‌بندی و Celery Worker آن را واقعاً اجرا می‌کند.

اجزا:
    Broker   → صف پیام (اینجا: Redis) — جایی که Taskها منتظر اجرا می‌مانند.
    Worker   → پردازه‌ای که Taskها را از صف برمی‌دارد و اجرا می‌کند.
    Beat     → زمان‌بند — طبق CELERY_BEAT_SCHEDULE (در settings)
               Taskها را به‌صورت دوره‌ای به صف اضافه می‌کند.

اجرای عملی (سه پردازه جدا، هر کدام در یک ترمینال):
    redis-server
    celery -A hamsuo worker -l info
    celery -A hamsuo beat -l info
"""

import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "Hamsuo.settings")

app = Celery("Hamsuo")

# همه تنظیمات Celery را از settings.py با پیشوند CELERY_ می‌خواند
# (مثلاً CELERY_BROKER_URL, CELERY_BEAT_SCHEDULE).
app.config_from_object("django.conf:settings", namespace="CELERY")

# در هر apps/<name>/tasks.py که وجود داشته باشد، Taskها را خودکار پیدا می‌کند.
app.autodiscover_tasks()
