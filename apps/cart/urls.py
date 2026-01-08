"""
URL маршруты для корзины покупок.

Определяет URL паттерны для работы с корзиной пользователя.

Структура эндпоинтов (соответствует требованиям задания):
- GET    /api/cart/              - получить корзину текущего пользователя
- POST   /api/cart/items/        - добавить товар в корзину
- PUT    /api/cart/items/<id>/   - изменить количество товара
- DELETE /api/cart/items/<id>/   - удалить товар из корзины

Все эндпоинты требуют аутентификации (JWT токен).
Пользователь может работать ТОЛЬКО со своей корзиной.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CartViewSet

router = DefaultRouter()
router.register(r'', CartViewSet, basename='cart')

urlpatterns = [
    path('', include(router.urls)),
]

