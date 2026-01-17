# veg_galore/settings.py
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = 'your-secret-key-here'  # Change this in production

DEBUG = True

ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'main',
    'products',
    'accounts',
    'orders',
    'payments',
    'farmers',
    'kyc',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'kyc.middleware.KYCMiddleware',
]

ROOT_URLCONF = 'veg_galore.urls'


# Configure email settings for notifications
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
# Add your email configuration here

# Define admins who will receive notifications
ADMINS = [('Admin Name', 'admin@example.com')]


TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'templates')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'main.context_processors.cart_item_count',
                'orders.context_processors.cart_item_count',
                'orders.context_processors.order_status_choices',
                # 'admin_dashboard.context_processors.admin_counts',
            ],
        },
    },
]

WSGI_APPLICATION = 'veg_galore.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Africa/Nairobi'
USE_I18N = True
USE_L10N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [os.path.join(BASE_DIR, 'static')]
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')

MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Custom user model
AUTH_USER_MODEL = 'accounts.CustomUser'


# settings.py
# Add these settings
SITE_URL = 'https://yourdomain.com'  # Change to your actual domain
ADMINS = [
    ('admin', 'peterkiongera5895@gmail.com.com'),
]

# Email settings
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'  # or your SMTP server
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = 'peterkiongera5895@gmail.com.com'
EMAIL_HOST_PASSWORD = '1234'
DEFAULT_FROM_EMAIL = 'noreply@yourdomain.com'


# Increase file upload limits
DATA_UPLOAD_MAX_NUMBER_FILES = 1000  # Increase from default 100
DATA_UPLOAD_MAX_MEMORY_SIZE = 52428800  # 50MB increase from default 2.5MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 52428800  # 50MB