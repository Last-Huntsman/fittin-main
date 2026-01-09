"""
URL маршруты для аутентификации.

Структура:
- GET  /api/auth/vk/              → вернуть authorization_url
- GET  /api/auth/vk/callback/     → принять ?code= и завершить OAuth
- POST /api/auth/register/        → регистрация
- POST /api/auth/login/           → вход
- GET  /api/auth/me/              → информация о текущем пользователе
"""

from django.urls import path
from .views import AuthViewSet

urlpatterns = [
    path('register/', AuthViewSet.as_view({'post': 'register'}), name='register'),
    path('login/', AuthViewSet.as_view({'post': 'login'}), name='login'),
    path('me/', AuthViewSet.as_view({'get': 'me'}), name='me'),
    path('yandex/', AuthViewSet.as_view({'get': 'yandex_login'}), name='yandex-login'),
    path('yandex/callback/', AuthViewSet.as_view({'get': 'yandex_callback'}), name='yandex-callback'),
]
