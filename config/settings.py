"""
Django settings for the inventory system.

Settings that differ between machines (passwords, debug mode, hosts) are read
from environment variables. Everything else lives here.
Reference: https://docs.djangoproject.com/en/5.2/ref/settings/
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# The folder that contains manage.py.
BASE_DIR = Path(__file__).resolve().parent.parent

# Copies the values in .env into os.environ. Variables that are already set
# in the real environment win over the file.
load_dotenv(BASE_DIR / ".env")


# --- Core -------------------------------------------------------------------

# os.environ["X"] (not .get) makes startup fail loudly if the value is missing.
SECRET_KEY = os.environ["SECRET_KEY"]

# Environment variables are always strings, so "False" must be compared, not
# passed to bool(): bool("False") is True.
DEBUG = os.environ.get("DEBUG", "False").lower() == "true"

ALLOWED_HOSTS = [
    host.strip() for host in os.environ.get("ALLOWED_HOSTS", "").split(",") if host.strip()
]

# Django's defaults also include admin, auth, contenttypes, sessions and
# messages. They all exist to support logged-in users, which this project
# leaves for a later phase, so they are not installed.
INSTALLED_APPS = [
    "django.contrib.staticfiles",
    "core",
    "catalog",
    "orders",
    "inventory",
]

# Every request passes through these from top to bottom, and every response
# passes back through them from bottom to top.
MIDDLEWARE = [
    # Ours come first, so they also see responses made by the ones below, such
    # as a failed CSRF check. request_id must run before the log uses the ID.
    "core.middleware.request_id_middleware",
    "core.middleware.RequestLogMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# The module where Django starts looking for a URL match.
ROOT_URLCONF = "config.urls"

# The entry point used by production web servers.
WSGI_APPLICATION = "config.wsgi.application"

# Return JSON instead of an HTML page when the CSRF check fails.
CSRF_FAILURE_VIEW = "core.views.csrf_failure"

# No template engine: every view in this project returns JSON.
TEMPLATES = []


# --- Database ---------------------------------------------------------------

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ["DB_NAME"],
        "USER": os.environ["DB_USER"],
        "PASSWORD": os.environ["DB_PASSWORD"],
        "HOST": os.environ.get("DB_HOST", "localhost"),
        "PORT": os.environ.get("DB_PORT", "5432"),
    }
}

# Type of the automatic "id" column: a 64-bit integer.
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# --- Language and time ------------------------------------------------------

LANGUAGE_CODE = "en-us"

# With USE_TZ on, datetimes are stored in UTC and are timezone-aware in Python.
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True


# --- Static and media files -------------------------------------------------

# Static files are part of the source code (icons, CSS). Django finds them in
# the static/ folder of each app. For production, collectstatic copies them
# all to STATIC_ROOT, and a web server such as Nginx serves them.
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# Media files are uploaded while the app runs. They are stored on this
# machine's disk (Django's default FileSystemStorage) and are not in Git.
MEDIA_URL = "/media/"
MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT", BASE_DIR / "media"))


# --- Logging ----------------------------------------------------------------

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,  # keep Django's own loggers working
    "formatters": {
        "simple": {"format": "{asctime} {levelname} {name}: {message}", "style": "{"},
    },
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "simple"},
    },
    "loggers": {
        # Covers every logger whose name starts with "inventory."
        "inventory": {"handlers": ["console"], "level": "INFO"},
    },
}
