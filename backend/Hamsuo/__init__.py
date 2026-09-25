"""
این import باعث می‌شود Celery همزمان با بالا آمدن Django لود شود،
تا shared_task ها (مثل apps/auction/tasks.py) به app اصلی وصل شوند.

⚠️ اگر hamsuo/__init__.py از قبل محتوای دیگری دارد (مثلاً برای
Django-environ یا چیز دیگر)، این دو خط را به‌جای Overwrite کردن،
به انتهای فایل موجود اضافه کن.
"""

from .celery import app as celery_app

__all__ = ("celery_app",)
