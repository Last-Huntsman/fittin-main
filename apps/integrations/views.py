from rest_framework import viewsets, status, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser
from drf_spectacular.utils import extend_schema

from .services import LLMService

# --- Сериализаторы ---
class SimpleProductDescriptionSerializer(serializers.Serializer):
    product_name = serializers.CharField(
        required=True,
        help_text="Название товара для генерации описания"
    )

class AssistantRequestSerializer(serializers.Serializer):
    question = serializers.CharField(required=True)
    context = serializers.CharField(required=False, allow_blank=True)

class AssistantResponseSerializer(serializers.Serializer):
    question = serializers.CharField()
    answer = serializers.CharField()

class DescriptionRequestSerializer(serializers.Serializer):
    product_name = serializers.CharField(required=True)
    category = serializers.CharField(required=True)
    characteristics = serializers.DictField(
        child=serializers.CharField(), required=False
    )

class DescriptionResponseSerializer(serializers.Serializer):
    description = serializers.CharField()


# --- ViewSet для AI-ассистента ---
class IntegrationViewSet(viewsets.ViewSet):
    permission_classes = [AllowAny]

    @extend_schema(
        request=AssistantRequestSerializer,
        responses=AssistantResponseSerializer,
        description="AI-ассистент на базе GigaChat"
    )
    @action(detail=False, methods=['post'], url_path='assistant')
    def assistant(self, request):
        serializer = AssistantRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        llm = LLMService()
        answer = llm.get_assistant_response(
            serializer.validated_data["question"],
            serializer.validated_data.get("context")
        )

        if not answer:
            return Response(
                {"detail": "AI-ассистент временно недоступен"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        return Response({
            "question": serializer.validated_data["question"],
            "answer": answer
        })


class AdminIntegrationViewSet(viewsets.ViewSet):
    permission_classes = [IsAdminUser]

    @extend_schema(
        request=SimpleProductDescriptionSerializer,
        responses=DescriptionResponseSerializer,
        description="Генерация описания товара через GigaChat по названию"
    )
    @action(detail=False, methods=['post'], url_path='generate-description')
    def generate_description(self, request):
        serializer = SimpleProductDescriptionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        llm = LLMService()
        description = llm.generate_product_description(
            product_name=serializer.validated_data["product_name"],
            category="меховые изделия",  # фиксируем категорию
            characteristics={}  # без характеристик
        )

        if not description:
            return Response(
                {"detail": "Не удалось получить описание от GigaChat"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        return Response({
            "product_name": serializer.validated_data["product_name"],
            "description": description
        })
