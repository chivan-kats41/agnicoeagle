"""
Development settings — extends base.
"""
from .base import *

DEBUG = True

ALLOWED_HOSTS = ['*']

# Allow localhost CORS in dev
CORS_ALLOWED_ORIGINS += [
    'http://localhost:8000',
    'http://127.0.0.1:8000',
]
CORS_ALLOW_ALL_ORIGINS = True

# Looser JWT cookies in dev (no HTTPS required)
SIMPLE_JWT['AUTH_COOKIE_SECURE'] = False

# Use console email backend in dev
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Show full error pages
TEMPLATES[0]['OPTIONS']['string_if_invalid'] = 'INVALID: %s'

# Django debug toolbar (optional — install separately)
INTERNAL_IPS = ['127.0.0.1']


# Celery — use Redis as broker in dev (no RabbitMQ needed)
#CELERY_BROKER_URL = 'redis://127.0.0.1:6379/0'
#CELERY_RESULT_BACKEND = 'redis://127.0.0.1:6379/0'

# Use database as broker (no RabbitMQ needed for dev)
CELERY_BROKER_URL = 'django-db'
CELERY_RESULT_BACKEND = 'django-db'
GOPAY_TEST_MODE = True   # ← flips to False when you have real credentials