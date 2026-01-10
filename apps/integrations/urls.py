"""
URL маршруты для интеграций.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import IntegrationViewSet, AdminIntegrationViewSet

router = DefaultRouter()
router.register(r'integrations', IntegrationViewSet, basename='integrations')
router.register(r'integrations/admin', AdminIntegrationViewSet, basename='admin-integrations')

urlpatterns = [
    path('api/', include(router.urls)),
]
