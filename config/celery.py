"""
Конфигурация Celery для Django проекта.

Этот файл настраивает Celery для работы с Django.
Импортируется в config/__init__.py для автоматической загрузки при старте Django.

Celery - это распределенная очередь задач для Python.

Архитектура:
- Celery Worker: Обрабатывает задачи из очереди Redis
- Celery Beat: Планировщик для периодических задач (cron-like)
- Redis: Брокер сообщений и хранилище результатов

Использование:
1. Задачи определяются с декоратором @shared_task
2. Задачи вызываются через task.delay() или task.apply_async()
3. Результаты можно получить через task.result или AsyncResult

Пример:
    from apps.integrations.tasks import send_welcome_email_task
    send_welcome_email_task.delay(email="user@example.com", username="User")
"""

import os
from celery import Celery

# Устанавливаем переменную окружения для настроек Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

# Создаем экземпляр Celery
app = Celery('fur_shop')

# Загружаем настройки из Django settings с префиксом CELERY_
app.config_from_object('django.conf:settings', namespace='CELERY')

# Автоматически находим задачи во всех приложениях Django
app.autodiscover_tasks()

