"""
ASGI config для async поддержки (WebSockets, async views).

ASGI (Asynchronous Server Gateway Interface) - расширение WSGI для поддержки
асинхронных операций. Используется для WebSockets и async views.
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

application = get_asgi_application()

