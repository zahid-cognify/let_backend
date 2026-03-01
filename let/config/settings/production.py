import os
from .base import *

# ─── Core ────────────────────────────────────────────────────────────────────

DEBUG = False

# ─── Static files (WhiteNoise) ────────────────────────────────────────────────
# WhiteNoise must sit directly after SecurityMiddleware.
MIDDLEWARE.insert(1, 'whitenoise.middleware.WhiteNoiseMiddleware')

STORAGES = {
    'staticfiles': {
        'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage',
    },
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
}

# ─── Database connection reuse ────────────────────────────────────────────────
# Reuse DB connections for up to 60 s instead of opening a new one per request.
DATABASES['default']['CONN_MAX_AGE'] = 60
DATABASES['default']['CONN_HEALTH_CHECKS'] = True

# ─── HTTPS / Proxy headers ────────────────────────────────────────────────────
# Tells Django to trust the X-Forwarded-Proto header set by nginx.
# Required when nginx terminates SSL and proxies to gunicorn over HTTP.
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
USE_X_FORWARDED_HOST = True

# Redirect all plain-HTTP requests to HTTPS (nginx can also do this, but
# having it here adds a safety net).
SECURE_SSL_REDIRECT = True

# ─── Cookie security ─────────────────────────────────────────────────────────
SESSION_COOKIE_SECURE = True      # only sent over HTTPS
CSRF_COOKIE_SECURE = True         # only sent over HTTPS
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True

# ─── HSTS ────────────────────────────────────────────────────────────────────
# Tell browsers to enforce HTTPS for 1 year.
# Only enable once you are confident HTTPS is stable — hard to undo.
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# ─── Logging (console + rotating file) ───────────────────────────────────────
# Console output is captured by gunicorn / systemd / CloudWatch.
# The rotating file gives a persistent on-disk log on the EC2 instance.
_LOG_DIR = BASE_DIR / 'logs'
_LOG_DIR.mkdir(exist_ok=True)

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{asctime}] {levelname} {name} {message}',
            'style': '{',
            'datefmt': '%Y-%m-%d %H:%M:%S',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': _LOG_DIR / 'django.log',
            'maxBytes': 10 * 1024 * 1024,   # 10 MB per file
            'backupCount': 5,                # keep last 5 rotated files
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'accounts': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
        'leads': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
        'django.request': {
            'handlers': ['console', 'file'],
            'level': 'WARNING',
            'propagate': False,
        },
        'django.security': {
            'handlers': ['console', 'file'],
            'level': 'WARNING',
            'propagate': False,
        },
    },
}
