# integrations/views.py
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiTypes
from .services import LLMService

class IntegrationViewSet(viewsets.ViewSet):
    permission_classes = [AllowAny]

    @extend_schema(
        request=OpenApiTypes.OBJECT,
        responses=OpenApiTypes.OBJECT,
        description="AI-ассистент для ответов на вопросы покупателей и помощи продавцам"
    )
    @action(detail=False, methods=['post'], url_path='assistant')
    def assistant(self, request):
        question = request.data.get('question')
        if not question:
            return Response({'detail': 'Параметр question обязателен'}, status=status.HTTP_400_BAD_REQUEST)
        context = request.data.get('context')
        llm_service = LLMService()
        answer = llm_service.get_assistant_response(question=question, context=context)
        if not answer:
            return Response({'detail': 'AI-ассистент временно недоступен'}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response({'answer': answer, 'question': question})

    @extend_schema(
        request=OpenApiTypes.OBJECT,
        responses=OpenApiTypes.STR,
        description="Генерация описания товара с помощью YandexGPT"
    )
    @action(detail=False, methods=['post'], url_path='generate-description', permission_classes=[IsAuthenticated])
    def generate_description(self, request):
        product_name = request.data.get('product_name')
        category = request.data.get('category')
        characteristics = request.data.get('characteristics', {})
        if not product_name or not category:
            return Response({'detail': 'product_name и category обязательны'}, status=status.HTTP_400_BAD_REQUEST)
        llm_service = LLMService()
        description = llm_service.generate_product_description(product_name=product_name, characteristics=characteristics, category=category)
        if not description:
            return Response({'detail': 'Не удалось сгенерировать описание. Проверьте настройки YandexGPT.'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        return Response({'description': description})
