"""
URL маршруты для заказов.

Определяет URL паттерны для работы с заказами.

Структура эндпоинтов (соответствует требованиям задания):
- POST /api/orders/        - создать заказ из корзины (очищает корзину)
- GET  /api/orders/        - список заказов текущего пользователя (опционально)
- GET  /api/orders/<id>/   - детальная информация о заказе (опционально)

Все эндпоинты требуют аутентификации (JWT токен).
Пользователь может создать заказ ТОЛЬКО из своей корзины.
При создании заказа корзина автоматически очищается.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import OrderViewSet

router = DefaultRouter()
router.register(r'', OrderViewSet, basename='order')

urlpatterns = [
    path('', include(router.urls)),
]

