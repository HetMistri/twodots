from .base import *  # noqa
from .base import env, SECRET_KEY

DEBUG = False
if not SECRET_KEY:
    raise ValueError("DJANGO_SECRET_KEY must be set in production")

for _name in ["DATABASE_URL", "ALLOWED_HOSTS"]:
    if not env(_name, default=""):
        raise ValueError(f"{_name} must be set in production")

# Email must go to a real backend in production (password resets, etc.).
# The local Compose stack sets ALLOW_CONSOLE_EMAIL=true explicitly; a real
# deployment must set EMAIL_URL to an SMTP URL instead.
_email_url = env("EMAIL_URL", default="")
if not _email_url.startswith("smtp") and not env.bool(
    "ALLOW_CONSOLE_EMAIL", default=False
):
    raise ValueError(
        "EMAIL_URL must be an SMTP URL in production "
        "(or set ALLOW_CONSOLE_EMAIL=true for local-only stacks)"
    )

# Keep cross-origin off unless explicitly configured for a known deployment.
# Production fail-fast: CORS_ALLOWED_ORIGINS or VERCEL_ORIGIN must be present so
# the EC2 backend only accepts the configured Vercel frontend origin.
_cors_origins = env.list("CORS_ALLOWED_ORIGINS", default=[])
_vercel_origin = env("VERCEL_ORIGIN", default="")
if not _cors_origins and not _vercel_origin:
    raise ValueError(
        "CORS_ALLOWED_ORIGINS or VERCEL_ORIGIN must be set in production "
        "to allow cross-origin access from the Vercel frontend."
    )
if _vercel_origin and _vercel_origin not in _cors_origins:
    _cors_origins.append(_vercel_origin)
CORS_ALLOWED_ORIGINS = _cors_origins
CSRF_TRUSTED_ORIGINS = (
    env.list("CSRF_TRUSTED_ORIGINS", default=[]) or CORS_ALLOWED_ORIGINS
)

SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=True)
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
