from .base import *  # noqa
from .base import REST_FRAMEWORK, env, SECRET_KEY

DEBUG = False
if not SECRET_KEY:
    raise ValueError("DJANGO_SECRET_KEY must be set in production")

# DATABASE_URL may be replaced by complete structured POSTGRES_* parts
# (base.py builds DATABASES from parts when HOST+USER+PASSWORD+DB/NAME are
# present, which also removes any URL-safe-password constraint).
_structured_db_parts = all(
    env(_name, default="")
    for _name in ("POSTGRES_HOST", "POSTGRES_USER", "POSTGRES_PASSWORD")
) and (env("POSTGRES_DB", default="") or env("POSTGRES_NAME", default=""))
if not env("DATABASE_URL", default="") and not _structured_db_parts:
    raise ValueError(
        "DATABASE_URL (or complete POSTGRES_HOST/USER/PASSWORD/DB parts) "
        "must be set in production"
    )
if not env("ALLOWED_HOSTS", default=""):
    raise ValueError("ALLOWED_HOSTS must be set in production")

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
if _email_url.startswith("smtp"):
    try:
        _email_cfg = env.email_url_config(_email_url)
    except Exception:
        raise ValueError("EMAIL_URL is not a valid SMTP URL") from None
    if not _email_cfg.get("EMAIL_HOST"):
        raise ValueError(
            "EMAIL_URL must include an SMTP host (e.g. smtp://smtp.example.com:587)"
        )

# Object storage must target an explicit bucket; otherwise writes would silently
# fall back to the legacy "twodots" default. Compose provides MINIO_BUCKET (from
# S3_BUCKET_NAME) or AWS_STORAGE_BUCKET_NAME.
if not (env("MINIO_BUCKET", default="") or env("AWS_STORAGE_BUCKET_NAME", default="")):
    raise ValueError(
        "MINIO_BUCKET or AWS_STORAGE_BUCKET_NAME must be set in production"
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
# HSTS is owned consistently with the Caddy edge (currently max-age=86400,
# hostname-only). Raise these together with Caddyfile's header if a longer
# max-age / includeSubDomains / preload is approved.
SECURE_HSTS_SECONDS = 86400
SECURE_HSTS_INCLUDE_SUBDOMAINS = False
SECURE_HSTS_PRELOAD = False
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# Behind the Caddy edge (sole proxy; the api service publishes no host ports —
# precondition documented on _client_ip in apps/accounts/views.py), DRF
# throttle ident must key on the Caddy-set X-Forwarded-For client address,
# not REMOTE_ADDR (the Caddy container IP shared by every client).
# NUM_PROXIES=1 takes the rightmost XFF entry (the address Caddy set/appended
# from the direct client connection). If a CDN/LB is ever placed in front of
# Caddy, raise this together with Caddy trusted_proxies. Dev/test leave
# NUM_PROXIES unset, where DRF uses the whole XFF header when present and
# REMOTE_ADDR otherwise.
REST_FRAMEWORK = {**REST_FRAMEWORK, "NUM_PROXIES": 1}
