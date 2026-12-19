"""
Django settings for Hamsuo project.
"""

from pathlib import Path
from datetime import timedelta
import os
from decouple import config


# =========================================================
# Base
# =========================================================

BASE_DIR = Path(__file__).resolve().parent.parent


# =========================================================
# Security
# =========================================================

SECRET_KEY = config("SECRET_KEY")

DEBUG = config("DEBUG", default=True, cast=bool)

ALLOWED_HOSTS = config(
    "ALLOWED_HOSTS",
    default="localhost,127.0.0.1",
    cast=lambda value: [host.strip() for host in value.split(",")]
)

# ALLOWED_HOSTS = [
#     "localhost",
#     "127.0.0.1",
#     "192.168.1.101",
# ]


# =========================================================
# Applications
# =========================================================

INSTALLED_APPS = [
    # Django
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.gis",

    # Third-party
    "rest_framework",
    "django_filters",
    "corsheaders",
    "channels",

    # Hamsuo apps
    "apps.accounts",
    "apps.intent",
    "apps.matching",
    "apps.auction",
    "apps.trip",
    "apps.safety",
    "apps.trust",
    "apps.settlement",
    "apps.anomaly",
    "apps.policy",

    "realtime",
]


# =========================================================
# Middleware
# =========================================================

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",

    # CORS
    "corsheaders.middleware.CorsMiddleware",

    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]


# =========================================================
# URLs / ASGI / WSGI
# =========================================================

ROOT_URLCONF = "Hamsuo.urls"

WSGI_APPLICATION = "Hamsuo.wsgi.application"

ASGI_APPLICATION = "Hamsuo.asgi.application"


# =========================================================
# Templates
# =========================================================

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [
            BASE_DIR / "templates",
        ],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]


# =========================================================
# Database - PostgreSQL
# =========================================================

DATABASES = {
    "default": {
        "ENGINE": "django.contrib.gis.db.backends.postgis",
        "NAME": config("DB_NAME"),
        "USER": config("DB_USER"),
        "PASSWORD": config("DB_PASSWORD"),
        "HOST": config("DB_HOST", default="localhost"),
        "PORT": config("DB_PORT", default="5432"),
    },
}


# =========================================================
# Django REST Framework
# =========================================================

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],

    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],

    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
    ],

    "DEFAULT_PAGINATION_CLASS": (
        "rest_framework.pagination.PageNumberPagination"
    ),

    "PAGE_SIZE": 20,
}


# =========================================================
# JWT
# =========================================================

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(days=120),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=365),

    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": False,

    "AUTH_HEADER_TYPES": ("Bearer",),
}


# =========================================================
# CORS
# =========================================================

CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:5173",
    # "http://192.168.1.101:5173",
]


# =========================================================
# Channels / Redis
# =========================================================

CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels_redis.core.RedisChannelLayer",
        "CONFIG": {
            "hosts": [
                (
                    config("REDIS_HOST", default="localhost"),
                    config("REDIS_PORT", default=6379, cast=int),
                )
            ],
        },
    },
}

# ---------------------------------------------------------------------------
# Redis — یک آدرس، برای هر سه استفاده (Celery Broker، Celery Result، Channels)
# ---------------------------------------------------------------------------
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

# =========================================================
# Celery
# =========================================================

CELERY_BROKER_URL = REDIS_URL

CELERY_RESULT_BACKEND = config(
    "CELERY_RESULT_BACKEND",
    default="redis://localhost:6379/1",
)

CELERY_ACCEPT_CONTENT = ["json"]

CELERY_TASK_SERIALIZER = "json"

CELERY_RESULT_SERIALIZER = "json"

CELERY_TIMEZONE = "Asia/Tehran"

CELERY_ENABLE_UTC = True


# فقط این یک Task فعلاً زمان‌بندی شده — بعداً هر Task دوره‌ای دیگری
# را همین‌جا اضافه کن.
CELERY_BEAT_SCHEDULE = {
    "expire-due-auctions-every-30-seconds": {
        "task": "auction.expire_due_auctions",
        "schedule": 30.0,  # ثانیه
    },

    "close-due-additional-windows": {
        "task": "auction.close_due_additional_windows",
        "schedule": 30.0,
    },
}



# =========================================================
# Redis Cache
# =========================================================

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": config(
            "REDIS_CACHE_URL",
            default="redis://localhost:6379/2",
        ),
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        },
    },
}


# =========================================================
# Password Validation
# =========================================================

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "MinimumLengthValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        ),
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator"
        ),
    },
]


# =========================================================
# Internationalization
# =========================================================

LANGUAGE_CODE = "fa-ir"

TIME_ZONE = "Asia/Tehran"

USE_I18N = True

USE_TZ = True


# =========================================================
# Static Files
# =========================================================

STATIC_URL = "/static/"

STATIC_ROOT = BASE_DIR / "staticfiles"


# =========================================================
# Email
# =========================================================

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"


# =========================================================
# AUTH USER MODEL
# =========================================================

AUTH_USER_MODEL = "accounts.User"

# =========================================================
# Default Primary Key
# =========================================================

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# =========================================================
# GDAL & GEOS LIBRARY PATH
# =========================================================

# On Linux let GeoDjango discover the system libraries.
if Path("/opt/homebrew/opt/gdal/lib/libgdal.dylib").exists():
    GDAL_LIBRARY_PATH = "/opt/homebrew/opt/gdal/lib/libgdal.dylib"
if Path("/opt/homebrew/opt/geos/lib/libgeos_c.dylib").exists():
    GEOS_LIBRARY_PATH = "/opt/homebrew/opt/geos/lib/libgeos_c.dylib"


# =========================================================
# SMS.IR Service
# =========================================================
SMS_IR_API_KEY = config("SMS_IR_API_KEY")
SMS_IR_TEMPLATE_ID = config("SMS_IR_TEMPLATE_ID")

# =========================================================
# BALE.IR Service
# =========================================================
BALE_BOT_TOKEN = config("BALE_BOT_TOKEN", "")
BALE_OWNER_CHAT_ID = config("BALE_OWNER_CHAT_ID", "")

# =========================================================
# ZARINPAL Service
# =========================================================
ZARINPAL_MERCHANT_ID = config("ZARINPAL_MERCHANT_ID")
ZARINPAL_SANDBOX = config(
    "ZARINPAL_SANDBOX",
    "false",
).lower() == "true"

if ZARINPAL_SANDBOX:
    ZARINPAL_PAYMENT_URL = (
        "https://sandbox.zarinpal.com/pg/v4/payment/request.json"
    )
    ZARINPAL_VERIFY_URL = (
        "https://sandbox.zarinpal.com/pg/v4/payment/verify.json"
    )
    ZARINPAL_START_PAY_URL = (
        "https://sandbox.zarinpal.com/pg/StartPay/"
    )
else:
    ZARINPAL_PAYMENT_URL = (
        "https://payment.zarinpal.com/pg/v4/payment/request.json"
    )
    ZARINPAL_VERIFY_URL = (
        "https://payment.zarinpal.com/pg/v4/payment/verify.json"
    )
    ZARINPAL_START_PAY_URL = (
        "https://payment.zarinpal.com/pg/StartPay/"
    )

# این برا وقتیه که از زرین‌پال میخایم فال بک بخوریم به سایت بعدا توی انو باید با دامین باشه یا ای‌پی اصلی
FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:5173")