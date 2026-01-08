"""
URL конфигурация Django проекта.

Этот файл определяет корневые URL маршруты проекта.
Здесь регистрируются все URL паттерны приложений.

Жизненный цикл запроса в Django:
1. Запрос приходит на сервер
2. Django проверяет URL паттерны в порядке их регистрации (сверху вниз)
3. При совпадении паттерна вызывается соответствующий view
4. View обрабатывает запрос и возвращает ответ
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)

urlpatterns = [
    # Админ-панель Django
    path('admin/', admin.site.urls),
    
    # API документация (Swagger/OpenAPI)
    path('api/schema/', SpectacularAPIView.as_view(), name='schema'),
    path('api/docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),
    
    # API endpoints
    # Включаем URL маршруты из приложений
    # Структура соответствует требованиям задания
    path('api/auth/', include('apps.users.urls')),  # Аутентификация (опционально, можно оставить v1)
    path('api/categories/', include('apps.products.urls_categories')),  # GET /api/categories/
    path('api/products/', include('apps.products.urls_products')),  # GET /api/products/, GET /api/products/<id>/
    path('api/cart/', include('apps.cart.urls')),  # GET /api/cart/, POST /api/cart/items/, PUT/DELETE /api/cart/items/<id>/
    path('api/orders/', include('apps.orders.urls')),  # POST /api/orders/
    path('api/integrations/', include('apps.integrations.urls')),  # Интеграции (опционально)
    
    # Health check endpoint
    path('health/', lambda request: __import__('django.http').http.JsonResponse({'status': 'healthy'})),
    
    # Root endpoint
    path('', lambda request: __import__('django.http').http.JsonResponse({
        'name': 'Fur Shop API',
        'version': '1.0.0',
        'docs': '/api/docs'
    })),
]

# Раздача медиа файлов в режиме разработки
# В production используйте nginx или другой веб-сервер
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

