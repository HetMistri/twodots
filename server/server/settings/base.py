"""
Base Django settings for Twodots.

Environment-driven configuration using django-environ.
"""

from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent

env = environ.Env(
    DEBUG=(bool, False),
    ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1"]),
    CORS_ALLOWED_ORIGINS=(list, []),
    CSRF_TRUSTED_ORIGINS=(list, []),
    DATABASE_URL=(str, "sqlite:///db.sqlite3"),
    REDIS_URL=(str, "redis://localhost:6379/0"),
    CELERY_BROKER_URL=(str, "redis://localhost:6379/0"),
    CELERY_RESULT_BACKEND=(str, "redis://localhost:6379/1"),
    MINIO_ENDPOINT=(str, "http://localhost:9000"),
    MINIO_ACCESS_KEY=(str, ""),
    MINIO_SECRET_KEY=(str, ""),
    MINIO_BUCKET=(str, "twodots"),
    MINIO_USE_SSL=(bool, False),
    AWS_S3_REGION_NAME=(str, ""),
    AWS_REGION=(str, ""),
    DJANGO_SECRET_KEY=(str, ""),
    RAZORPAY_KEY_ID=(str, ""),
    RAZORPAY_KEY_SECRET=(str, ""),
    RAZORPAY_WEBHOOK_SECRET=(str, ""),
    ML_MODEL_NAME=(str, "sentence-transformers/all-MiniLM-L6-v2"),
    ML_MODEL_CACHE_DIR=(str, "/tmp/opencode/huggingface"),
    FRONTEND_URL=(str, "http://localhost:5173"),
    VERCEL_ORIGIN=(str, ""),
    EMAIL_URL=(str, "console://"),
    SUPPORT_EMAIL=(str, "support@twodots.com"),
    PROFILE_PICTURE_MAX_SIZE_BYTES=(int, 5 * 1024 * 1024),
    PROFILE_PICTURE_ALLOWED_MIME_TYPES=(
        list,
        ["image/jpeg", "image/png", "image/webp"],
    ),
)

# Read .env from server/ or project root if present.
environ.Env.read_env(BASE_DIR / ".env")
environ.Env.read_env(BASE_DIR.parent / ".env")

SECRET_KEY = env("DJANGO_SECRET_KEY")
DEBUG = env("DEBUG")
ALLOWED_HOSTS = env("ALLOWED_HOSTS")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third party
    "rest_framework",
    "corsheaders",
    "django_filters",
    "django_celery_results",
    "axes",
    # Local
    "apps.core",
    "apps.audit",
    "apps.accounts",
    "apps.catalog",
    "apps.pricing",
    "apps.employees",
    "apps.employers",
    "apps.discovery",
    "apps.payments",
    "apps.tickets",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",
    "apps.core.middleware.IdleTimeoutMiddleware",
]

ROOT_URLCONF = "server.urls"
WSGI_APPLICATION = "server.wsgi.application"
ASGI_APPLICATION = "server.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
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

DATABASES = {"default": env.db("DATABASE_URL")}
_default_db = DATABASES["default"]
if _default_db["ENGINE"] == "django.db.backends.postgresql":
    _default_db.setdefault("CONN_MAX_AGE", 60)
    _default_db.setdefault("OPTIONS", {}).setdefault("connect_timeout", 10)

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_PAGINATION_CLASS": "apps.core.pagination.TwodotsPagination",
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": [
        "rest_framework.parsers.JSONParser",
        "rest_framework.parsers.MultiPartParser",
        "rest_framework.parsers.FormParser",
    ],
    "EXCEPTION_HANDLER": "apps.core.exceptions.custom_exception_handler",
    "DEFAULT_THROTTLE_RATES": {"anon": "5/min", "user": "100/min"},
}

# CORS/CSRF are same-origin by default (Vercel rewrites /api/*). Enable only when
# explicitly configured. VERCEL_ORIGIN is appended to both CORS_ALLOWED_ORIGINS and
# CSRF_TRUSTED_ORIGINS when set, so the Vercel frontend can reach the EC2 backend.
CORS_ALLOWED_ORIGINS = list(env("CORS_ALLOWED_ORIGINS"))
_vercel_origin = env("VERCEL_ORIGIN")
if _vercel_origin and _vercel_origin not in CORS_ALLOWED_ORIGINS:
    CORS_ALLOWED_ORIGINS.append(_vercel_origin)
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = [
    "accept",
    "accept-encoding",
    "authorization",
    "content-type",
    "dnt",
    "origin",
    "user-agent",
    "x-csrftoken",
    "x-requested-with",
    "x-idempotency-key",
]
CSRF_TRUSTED_ORIGINS = env("CSRF_TRUSTED_ORIGINS") or CORS_ALLOWED_ORIGINS
CSRF_COOKIE_SECURE = not DEBUG
# The CSRF cookie is intentionally not HttpOnly: the React SPA reads it to
# send the X-CSRFToken header on state-changing requests. Session cookies
# remain HttpOnly (see SESSION_COOKIE_HTTPONLY). CSRF protection itself is
# enforced by CsrfViewMiddleware (POST/PUT/PATCH/DELETE require a valid
# token from the header or form).
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 7 * 24 * 60 * 60  # 7 days (OQ-031)
SESSION_SAVE_EVERY_REQUEST = True  # sliding expiry

CELERY_BROKER_URL = env("CELERY_BROKER_URL")
CELERY_RESULT_BACKEND = env("CELERY_RESULT_BACKEND")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = "UTC"
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60
CELERY_TASK_SOFT_TIME_LIMIT = 25 * 60
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_WORKER_MAX_TASKS_PER_CHILD = 1000

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": env("REDIS_URL"),
        "KEY_PREFIX": "twodots",
        "TIMEOUT": 300,
    }
}

MINIO_ENDPOINT = env("MINIO_ENDPOINT")
MINIO_PUBLIC_ENDPOINT = env("MINIO_PUBLIC_ENDPOINT", default="http://localhost:9000")
MINIO_ACCESS_KEY = env("MINIO_ACCESS_KEY")
MINIO_SECRET_KEY = env("MINIO_SECRET_KEY")
MINIO_BUCKET = env("MINIO_BUCKET")
MINIO_USE_SSL = env("MINIO_USE_SSL")
AWS_S3_REGION_NAME = (
    env("AWS_S3_REGION_NAME", default="")
    or env("AWS_REGION", default="")
    or "us-east-1"
)

STORAGES = {
    "default": {
        "BACKEND": "storages.backends.s3boto3.S3Boto3Storage",
        "OPTIONS": {
            "endpoint_url": MINIO_ENDPOINT or None,
            "access_key": MINIO_ACCESS_KEY or None,
            "secret_key": MINIO_SECRET_KEY or None,
            "bucket_name": MINIO_BUCKET,
            "use_ssl": MINIO_USE_SSL,
            "region_name": AWS_S3_REGION_NAME,
            "default_acl": "private",
            "file_overwrite": False,
            "querystring_auth": True,
            "querystring_expire": 3600,
            "custom_domain": None,
        },
    },
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

RAZORPAY_KEY_ID = env("RAZORPAY_KEY_ID")
RAZORPAY_KEY_SECRET = env("RAZORPAY_KEY_SECRET")
RAZORPAY_WEBHOOK_SECRET = env("RAZORPAY_WEBHOOK_SECRET")

ML_MODEL_NAME = env("ML_MODEL_NAME")
ML_MODEL_CACHE_DIR = env("ML_MODEL_CACHE_DIR")
SUPPORT_EMAIL = env("SUPPORT_EMAIL")
FRONTEND_URL = env("FRONTEND_URL")
PROFILE_PICTURE_MAX_SIZE_BYTES = env("PROFILE_PICTURE_MAX_SIZE_BYTES")
PROFILE_PICTURE_ALLOWED_MIME_TYPES = env("PROFILE_PICTURE_ALLOWED_MIME_TYPES")

# Email: default to console backend for local dev (Django 6.1 MAILERS setting).
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default=SUPPORT_EMAIL)
MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.console.EmailBackend",
    }
}
_email_url = env("EMAIL_URL", default="")
if _email_url and not _email_url.startswith("console://"):
    _cfg = env.email_url_config(_email_url)
    MAILERS["default"] = {
        "BACKEND": _cfg.get(
            "EMAIL_BACKEND", "django.core.mail.backends.smtp.EmailBackend"
        ),
        "HOST": _cfg.get("EMAIL_HOST"),
        "PORT": _cfg.get("EMAIL_PORT"),
        "USER": _cfg.get("EMAIL_HOST_USER"),
        "PASSWORD": _cfg.get("EMAIL_HOST_PASSWORD"),
    }

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {module} {process:d} {thread:d} {message}",
            "style": "{",
        },
    },
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "verbose"}},
    "root": {"handlers": ["console"], "level": "INFO"},
    "loggers": {
        "django": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "django.request": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
        "twodots": {
            "handlers": ["console"],
            "level": "DEBUG" if DEBUG else "INFO",
            "propagate": False,
        },
    },
}

# Health checks configured by endpoint; django-health-check v4 uses different API.

AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = 1  # hour
AXES_LOCKOUT_PARAMETERS = [["ip_address", "user_agent"]]
AXES_RESET_ON_SUCCESS = True

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]
