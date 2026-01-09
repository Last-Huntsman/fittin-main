# cart/views.py
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.core.exceptions import ValidationError
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiTypes
from .models import Cart
from .serializers import CartItemAddSerializer, CartItemUpdateSerializer, CartResponseSerializer
from .services import CartService

class CartViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses=CartResponseSerializer,
        description="Получение корзины текущего пользователя"
    )
    def list(self, request):
        import logging
        logging.warning(f"User: {request.user}")
        try:
            cart = CartService.get_or_create_cart(request.user)
            serializer = CartResponseSerializer(cart)
            return Response(serializer.data)
        except Exception as e:
            logging.exception("Ошибка при получении корзины")
            return Response({'detail': str(e)}, status=500)


    @extend_schema(
        request=CartItemAddSerializer,
        responses=CartResponseSerializer,
        description="Добавление товара в корзину"
    )
    @action(detail=False, methods=['post'], url_path='items')
    def add_item(self, request):
        serializer = CartItemAddSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cart = CartService.get_or_create_cart(request.user)
        try:
            CartService.add_item(cart=cart, product_id=serializer.validated_data['product_id'], quantity=serializer.validated_data['quantity'])
        except ValidationError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(CartResponseSerializer(cart).data, status=status.HTTP_201_CREATED)

    @extend_schema(
        request=CartItemUpdateSerializer,
        responses=CartResponseSerializer,
        description="Обновление количества товара в корзине"
    )
    @action(detail=True, methods=['put'])
    def update_item(self, request, pk=None):
        serializer = CartItemUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cart = CartService.get_or_create_cart(request.user)
        try:
            success = CartService.update_item_quantity(cart=cart, product_id=int(pk),
                                                       quantity=serializer.validated_data['quantity'])
        except ValidationError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        if not success:
            return Response({'detail': 'Товар не найден в корзине'}, status=status.HTTP_404_NOT_FOUND)
        return Response(CartResponseSerializer(cart).data)

    @extend_schema(
        responses=CartResponseSerializer,
        description="Удаление товара из корзины"
    )
    @action(detail=False, methods=['delete'], url_path='items/(?P<item_id>[^/.]+)')
    def remove_item(self, request, item_id=None):
        cart = CartService.get_or_create_cart(request.user)
        success = CartService.remove_item(cart=cart, product_id=int(item_id))
        if not success:
            return Response({'detail': 'Товар не найден в корзине'}, status=status.HTTP_404_NOT_FOUND)
        return Response(CartResponseSerializer(cart).data)

    @extend_schema(
        responses=OpenApiTypes.STR,
        description="Очистка корзины (удаление всех товаров)"
    )
    @action(detail=False, methods=['delete'])
    def clear(self, request):
        cart = CartService.get_or_create_cart(request.user)
        CartService.clear_cart(cart)
        return Response({'message': 'Корзина очищена'})
