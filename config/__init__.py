"""
Конфигурация Django проекта.

Этот пакет содержит настройки проекта.
"""

# Импортируем Celery app для автоматической загрузки при старте Django
from .celery import app as celery_app

__all__ = ('celery_app',)

