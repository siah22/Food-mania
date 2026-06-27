from pathlib import Path
import os
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / '.env')
SECRET_KEY = 'django-insecure-foodmania-dodoma-2024-change-in-production'
DEBUG = True
ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'restaurant',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'core.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'core.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

AUTH_PASSWORD_VALIDATORS = []

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Africa/Dar_es_Salaam'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

LOGIN_URL = '/login/'
LOGIN_REDIRECT_URL = '/'

# FIX: password reset by email was previously impossible — there was no
# email backend configured at all. Defaults to printing the reset email to
# the console (fine for development/testing); set EMAIL_HOST etc. via
# environment variables in production to send real emails through SMTP.
EMAIL_HOST = os.environ.get('EMAIL_HOST', '')
if EMAIL_HOST:
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
    EMAIL_PORT = int(os.environ.get('EMAIL_PORT', 587))
    EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
    EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
    EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', 'True') == 'True'
else:
    EMAIL_BACKEND = 'django.core.mail.backends.filebased.EmailBackend'
    EMAIL_FILE_PATH = BASE_DIR / 'sent_emails'
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', 'The Food Mania <noreply@foodmania.co.tz>')
PASSWORD_RESET_TIMEOUT = 3600  # reset links expire after 1 hour

# Session settings (inactivity timeout)
SESSION_COOKIE_AGE = 120  # Session expires after 2 minutes of inactivity (in seconds)
SESSION_SAVE_EVERY_REQUEST = True  # Refresh the session age on every request to measure inactivity

# Restaurant location (Makulu, Dodoma)
RESTAURANT_LAT = -6.1833
RESTAURANT_LNG = 35.7333
RESTAURANT_NAME = "The Food Mania"
RESTAURANT_LOCATION = "Makulu, Dodoma"

# Delivery fees per area (TSh)
DELIVERY_FEES = {
    "Makulu":      500,
    "Kikuyu":      1000,
    "Nzuguni":     1000,
    "Ipagala":     1500,
    "Chamwino":    2000,
    "Nkuhungu":    1500,
    "Miyuji":      1000,
    "Vinogelo":    2000,
    "Kikombo":     2500,
    "Ilazo":       2500,
    "Msalato":     3000,
    "Chidachi":    2000,
    "Mvumi":       3500,
    "Chinangali":  1500,
    "Haneti":      4000,
    "Matumbulu":   3000,
    "Ntyuka":      2500,
    "Mkonze":      2000,
    "Kilimani":    1000,
    "Mandela":     1500,
}
DEFAULT_DELIVERY_FEE = 2000  # fallback if area not in dict