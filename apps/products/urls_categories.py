"""
URL маршруты для категорий товаров.

Определяет URL паттерны для работы с категориями.

Структура эндпоинтов (соответствует требованиям задания):
- GET /api/categories/        - список всех категорий (вложенные, дерево)
- GET /api/categories/<id>/  - детальная информация о категории

Категории доступны всем пользователям (публичный каталог).
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CategoryViewSet

router = DefaultRouter()
router.register(r'', CategoryViewSet, basename='category')

urlpatterns = [
    path('', include(router.urls)),
]

