"""
Django settings для интернет-магазина "Меха и шубы".

Этот файл содержит все настройки Django проекта.

Структура настроек:
1. База данных (PostgreSQL)
2. Безопасность (SECRET_KEY, CORS, JWT)
3. Приложения (INSTALLED_APPS)
4. Кеширование (Redis)
5. Celery для фоновых задач
6. Медиа файлы и статика
7. Интеграции (LLM, Payment, SMTP, OAuth) - настройки внешних сервисов

Все настройки можно переопределить через переменные окружения (.env файл).
"""

import os
from pathlib import Path
from datetime import timedelta

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# SECURITY WARNING: keep the secret key used in production secret!
# В production используйте переменную окружения SECRET_KEY
SECRET_KEY = os.environ.get('SECRET_KEY', 'django-insecure-dev-key-change-in-production')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = os.environ.get('DEBUG', 'False').lower() == 'true'

ALLOWED_HOSTS = os.environ.get('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',')


# Application definition
# Список установленных приложений Django.
# Аналогично @ComponentScan в Spring Boot - здесь регистрируются все модули проекта.

INSTALLED_APPS = [
    'django.contrib.admin',           # Админ-панель Django
    'django.contrib.auth',            # Система аутентификации Django
    'django.contrib.contenttypes',    # Система типов контента
    'django.contrib.sessions',        # Управление сессиями
    'django.contrib.messages',        # Система сообщений
    'django.contrib.staticfiles',     # Управление статическими файлами
    
    # Third-party apps
    'rest_framework',                 # Django REST Framework для API
    'rest_framework_simplejwt',       # JWT токены для аутентификации
    'corsheaders',                    # CORS middleware для фронтенда
    'drf_spectacular',                # Swagger/OpenAPI документация
    
    # Local apps (наши приложения)
    'apps.users',                     # Приложение пользователей
    'apps.products',                  # Приложение товаров и категорий
    'apps.cart',                      # Приложение корзины
    'apps.orders',                    # Приложение заказов
    'apps.integrations',              # Приложение интеграций (LLM, Payment, SMTP)
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',  # CORS middleware должен быть перед CommonMiddleware
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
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

WSGI_APPLICATION = 'config.wsgi.application'


# Database
# Настройки подключения к PostgreSQL.
# Настройка подключения к базе данных PostgreSQL.

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('POSTGRES_DB', 'fur_shop_db'),
        'USER': os.environ.get('POSTGRES_USER', 'fur_shop'),
        'PASSWORD': os.environ.get('POSTGRES_PASSWORD', 'fur_shop_pass'),
        'HOST': os.environ.get('POSTGRES_HOST', 'localhost'),
        'PORT': os.environ.get('POSTGRES_PORT', '5432'),
    }
}


# Password validation
# Валидаторы паролей Django

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {
            'min_length': 8,
        }
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# Локализация проекта

LANGUAGE_CODE = 'ru-ru'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True


# Static files (CSS, JavaScript, Images)
# Настройки для статических файлов (CSS, JS) и медиа файлов (загруженные изображения)

STATIC_URL = '/static/'
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')

MEDIA_URL = '/media/'
MEDIA_ROOT = os.environ.get('MEDIA_ROOT', os.path.join(BASE_DIR, 'media'))


# Default primary key field type
# Тип первичного ключа по умолчанию для моделей

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# Custom User Model
# Используем кастомную модель пользователя вместо стандартной Django User.
# Модель пользователя для аутентификации

AUTH_USER_MODEL = 'users.User'


# Django REST Framework settings
# Настройки DRF для API.
# Настройки Django REST Framework

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    'DEFAULT_FILTER_BACKENDS': [
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
}


# JWT Settings
# Настройки JWT токенов для аутентификации.
# Настройки JWT токенов для аутентификации

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=30),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,
    'AUTH_HEADER_TYPES': ('Bearer',),
}


# CORS Settings
# Настройки CORS для разрешения запросов с фронтенда.
# Настройки CORS для фронтенда

CORS_ALLOWED_ORIGINS = os.environ.get(
    'CORS_ALLOWED_ORIGINS',
    'http://localhost:3000,http://localhost:8000'
).split(',')

CORS_ALLOW_CREDENTIALS = True


# Redis Cache Configuration
# Настройки кеширования через Redis.
# Настройки кеширования через Redis

CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.redis.RedisCache',
        'LOCATION': os.environ.get('REDIS_URL', 'redis://localhost:6379/0'),
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
        },
        'KEY_PREFIX': 'fur_shop',
        'TIMEOUT': 3600,  # 1 час по умолчанию
    }
}


# Celery Configuration
# Настройки Celery для фоновых задач.
# Настройки Celery для фоновых задач

CELERY_BROKER_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
CELERY_RESULT_BACKEND = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60  # 30 минут


# Email Configuration (SMTP)
# Настройки отправки email через SMTP.
# Настройки отправки email через SMTP

EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = os.environ.get('SMTP_HOST', 'smtp.gmail.com')
EMAIL_PORT = int(os.environ.get('SMTP_PORT', '587'))
EMAIL_USE_TLS = True
EMAIL_HOST_USER = os.environ.get('SMTP_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('SMTP_PASSWORD', '')
DEFAULT_FROM_EMAIL = os.environ.get('SMTP_FROM', 'noreply@furshop.ru')


# Integration Settings
# Настройки внешних интеграций

# GigaChat (LLM)
GIGACHAT_AUTHORIZATION_KEY = os.environ.get('GIGACHAT_AUTHORIZATION_KEY', '')
GIGACHAT_MODEL = os.environ.get('GIGACHAT_MODEL', 'GigaChat-Lite')

# YooKassa (Payment)
YOOKASSA_SHOP_ID = os.environ.get('YOOKASSA_SHOP_ID', '')
YOOKASSA_SECRET_KEY = os.environ.get('YOOKASSA_SECRET_KEY', '')

# DaData (Address suggestions)
DADATA_API_KEY = os.environ.get('DADATA_API_KEY', '')
DADATA_SECRET_KEY = os.environ.get('DADATA_SECRET_KEY', '')

# OAuth
VK_CLIENT_ID = os.environ.get('VK_CLIENT_ID', '')
VK_CLIENT_SECRET = os.environ.get('VK_CLIENT_SECRET', '')
VK_REDIRECT_URI = os.environ.get('VK_REDIRECT_URI', 'http://localhost:8000/api/v1/auth/vk/callback')

YANDEX_CLIENT_ID = os.environ.get('YANDEX_CLIENT_ID', '')
YANDEX_CLIENT_SECRET = os.environ.get('YANDEX_CLIENT_SECRET', '')
YANDEX_REDIRECT_URI = os.environ.get('YANDEX_REDIRECT_URI', 'http://localhost:8000/api/v1/auth/yandex/callback')


# Swagger/OpenAPI Settings
# Настройки для автоматической генерации API документации

SPECTACULAR_SETTINGS = {
    'TITLE': 'Fur Shop API',
    'DESCRIPTION': 'E-commerce API for fur and coat shop with AI recommendations',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
    'SCHEMA_PATH_PREFIX': '/api',
}

