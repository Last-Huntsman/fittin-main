"""
URL маршруты для товаров.

Определяет URL паттерны для работы с товарами.

Структура эндпоинтов (соответствует требованиям задания):
- GET /api/products/                    - список товаров с фильтрацией и сортировкой
- GET /api/products/<id>/              - карточка товара
- GET /api/products/<id>/recommendations/ - рекомендации для товара (опционально)

Товары доступны всем пользователям (публичный каталог).
Поддерживается фильтрация по цене (min_price, max_price) и сортировка.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ProductViewSet

router = DefaultRouter()
router.register(r'', ProductViewSet, basename='product')

urlpatterns = [
    path('', include(router.urls)),
]

