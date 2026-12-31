from .base import *  # noqa
from .base import BASE_DIR, REST_FRAMEWORK

DEBUG = False
SECRET_KEY = "test-secret-key-not-for-production"
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",  # in-memory sqlite for tests
    }
}
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
TEST_MEDIA_ROOT = BASE_DIR / "test_media"
TEST_MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
        "OPTIONS": {"location": TEST_MEDIA_ROOT},
    },
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
AXES_ENABLED = False

# Keep test behavior independent of developer .env files. Integration tests may
# opt into CORS explicitly, but the default test client should have none.
CORS_ALLOWED_ORIGINS = []
CSRF_TRUSTED_ORIGINS = []

# Test-only throttle override: the production anon rate (5/min, set in base.py)
# is exceeded under cumulative full-suite load, causing 429s on login/OTP/register.
# Keep every other REST_FRAMEWORK key from base; only DEFAULT_THROTTLE_RATES changes.
REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_THROTTLE_RATES": {"anon": "1000/min", "user": "100/min"},
}
