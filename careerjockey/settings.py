import os
import secrets
from pathlib import Path

from dotenv import load_dotenv
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
ENVIRONMENT = os.getenv("DJANGO_ENV", "development")
if ENVIRONMENT not in {"development", "production"}:
    raise ImproperlyConfigured("Set DJANGO_ENV to development or production.")
DEBUG = ENVIRONMENT == "development"

# Some restricted Windows consoles deny Django's terminal colour probe.
# Keep plain logging in that case without changing registry permissions.
if DEBUG and os.name == "nt":
    from django.core.management import color

    try:
        color.supports_color()
    except PermissionError:
        color.supports_color = lambda: False


def required(key):
    value = os.getenv(key, "").strip()
    if not value:
        raise ImproperlyConfigured(f"Missing {key} in the production environment.")
    return value


SECRET_KEY = (os.getenv("SECRET_KEY") or secrets.token_urlsafe(48)) if DEBUG else required("SECRET_KEY")
ALLOWED_HOSTS = ["127.0.0.1", "localhost", "[::1]"]
ROOT_URLCONF = "careerjockey.urls"
WSGI_APPLICATION = "careerjockey.wsgi.application"
INSTALLED_APPS = [
    "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles",
    "admissions",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [BASE_DIR / "templates"],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation." + v}
    for v in ["UserAttributeSimilarityValidator", "MinimumLengthValidator",
              "CommonPasswordValidator", "NumericPasswordValidator"]
]
TIME_ZONE = "Asia/Kolkata"
USE_TZ = True
LANGUAGE_CODE = "en-in"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
DATA_UPLOAD_MAX_MEMORY_SIZE = 262144
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
TEAM_EMAIL = "admissions@example.invalid"
TURNSTILE_SITE_KEY = TURNSTILE_SECRET_KEY = ""

if not DEBUG:
    if len(SECRET_KEY) < 50:
        raise ImproperlyConfigured("Use a strong secret key of at least 50 characters.")
    ALLOWED_HOSTS = [h.strip() for h in required("ALLOWED_HOSTS").split(",") if h.strip()]
    if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS:
        raise ImproperlyConfigured("Specify the exact production hostnames.")
    DATABASES["default"] = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": required("PGDATABASE"), "USER": required("PGUSER"),
        "PASSWORD": required("PGPASSWORD"), "HOST": required("PGHOST"),
        "PORT": os.getenv("PGPORT", "5432"),
        "OPTIONS": {"sslmode": os.getenv("PGSSLMODE", "require")},
    }
    SECURE_SSL_REDIRECT = SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 3600
    if os.getenv("TRUST_HTTPS_PROXY") == "1":
        SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    TURNSTILE_SITE_KEY = required("TURNSTILE_SITE_KEY")
    TURNSTILE_SECRET_KEY = required("TURNSTILE_SECRET_KEY")
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = required("EMAIL_HOST")
    EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
    EMAIL_USE_TLS = True
    EMAIL_HOST_USER = required("EMAIL_HOST_USER")
    EMAIL_HOST_PASSWORD = required("EMAIL_HOST_PASSWORD")
    EMAIL_TIMEOUT = 6
    TEAM_EMAIL = required("TEAM_EMAIL")
    DEFAULT_FROM_EMAIL = required("DEFAULT_FROM_EMAIL")
