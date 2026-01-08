#!/usr/bin/env python
"""
Django management script.

Этот файл используется для управления Django проектом через командную строку.

Основные команды:
- Запуск сервера разработки: python manage.py runserver
- Применение миграций: python manage.py migrate
- Создание миграций: python manage.py makemigrations
- Создание суперпользователя: python manage.py createsuperuser
"""
import os
import sys


def main():
    """Run administrative tasks."""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()

