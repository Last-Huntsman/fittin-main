"""
Views для корзины покупок.

Обрабатывает запросы на работу с корзиной:
- Получение корзины
- Добавление товаров
- Обновление количества
- Удаление товаров
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.core.exceptions import ValidationError
from .models import Cart
from .serializers import (
    CartItemAddSerializer,
    CartItemUpdateSerializer,
    CartResponseSerializer
)
from .services import CartService


class CartViewSet(viewsets.ViewSet):
    """
    ViewSet для корзины покупок.
    
    Обрабатывает все операции с корзиной пользователя.
    Все методы требуют аутентификации - пользователь может работать ТОЛЬКО со своей корзиной.
    
    Безопасность:
    - Все методы требуют JWT токен в заголовке Authorization: Bearer <token>
    - Пользователь автоматически определяется из токена (request.user)
    - Пользователь может работать ТОЛЬКО со своей корзиной
    - Нет возможности получить или изменить чужую корзину
    """
    
    permission_classes = [IsAuthenticated]  # Только для авторизованных пользователей
    
    def list(self, request):
        """
        GET /api/cart/
        
        Возвращает корзину текущего пользователя.
        
        Жизненный цикл запроса:
        1. Клиент отправляет GET запрос с JWT токеном в заголовке Authorization
        2. DRF проверяет токен (JWTAuthentication)
        3. DRF проверяет права доступа (IsAuthenticated)
        4. Service получает или создает корзину для пользователя
        5. Serializer преобразует корзину с товарами в JSON
        6. Возвращается информация о корзине (товары, общая стоимость, количество)
        
        Безопасность:
        - Пользователь может получить ТОЛЬКО свою корзину
        - Автоматическая фильтрация по request.user
        """
        cart = CartService.get_or_create_cart(request.user)
        serializer = CartResponseSerializer(cart)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'], url_path='items')
    def add_item(self, request):
        """
        POST /api/cart/items/
        
        Добавляет товар в корзину.
        
        Жизненный цикл запроса:
        1. Клиент отправляет POST запрос с данными товара (product_id, quantity)
        2. DRF проверяет аутентификацию и права доступа
        3. Serializer валидирует данные (product_id, quantity)
        4. Service проверяет наличие товара на складе
        5. Service добавляет товар в корзину (или обновляет количество)
        6. Используется транзакция для целостности данных
        7. Возвращается обновленная корзина
        
        Безопасность:
        - Пользователь может добавить товар ТОЛЬКО в свою корзину
        - Проверка наличия товара на складе
        - Проверка активности товара
        """
        serializer = CartItemAddSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        cart = CartService.get_or_create_cart(request.user)
        
        try:
            CartService.add_item(
                cart=cart,
                product_id=serializer.validated_data['product_id'],
                quantity=serializer.validated_data['quantity']
            )
        except ValidationError as e:
            return Response(
                {'detail': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Возвращаем обновленную корзину
        response_serializer = CartResponseSerializer(cart)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)
    
    @action(detail=False, methods=['put'], url_path='items/(?P<item_id>[^/.]+)')
    def update_item(self, request, item_id=None):
        """
        PUT /api/cart/items/<id>/
        
        Обновляет количество товара в корзине.
        
        Args:
            item_id: ID товара в корзине (product_id)
        
        Жизненный цикл запроса:
        1. Клиент отправляет PUT запрос с новым количеством
        2. DRF проверяет аутентификацию
        3. Serializer валидирует количество (quantity >= 0)
        4. Service проверяет наличие товара на складе
        5. Service обновляет количество в корзине (или удаляет, если quantity=0)
        6. Используется транзакция для целостности данных
        7. Возвращается обновленная корзина
        
        Безопасность:
        - Пользователь может изменить ТОЛЬКО товары в своей корзине
        - Проверка наличия товара на складе
        """
        serializer = CartItemUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        cart = CartService.get_or_create_cart(request.user)
        
        try:
            success = CartService.update_item_quantity(
                cart=cart,
                product_id=int(item_id),
                quantity=serializer.validated_data['quantity']
            )
        except ValidationError as e:
            return Response(
                {'detail': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not success:
            return Response(
                {'detail': 'Товар не найден в корзине'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Возвращаем обновленную корзину
        response_serializer = CartResponseSerializer(cart)
        return Response(response_serializer.data)
    
    @action(detail=False, methods=['delete'], url_path='items/(?P<item_id>[^/.]+)')
    def remove_item(self, request, item_id=None):
        """
        DELETE /api/cart/items/<id>/
        
        Удаляет товар из корзины.
        
        Args:
            item_id: ID товара в корзине (product_id)
        
        Жизненный цикл запроса:
        1. Клиент отправляет DELETE запрос
        2. DRF проверяет аутентификацию
        3. Service удаляет товар из корзины пользователя
        4. Используется транзакция для целостности данных
        5. Возвращается обновленная корзина
        
        Безопасность:
        - Пользователь может удалить ТОЛЬКО товары из своей корзины
        """
        cart = CartService.get_or_create_cart(request.user)
        
        success = CartService.remove_item(cart=cart, product_id=int(item_id))
        
        if not success:
            return Response(
                {'detail': 'Товар не найден в корзине'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Возвращаем обновленную корзину
        response_serializer = CartResponseSerializer(cart)
        return Response(response_serializer.data)
    
    @action(detail=False, methods=['delete'])
    def clear(self, request):
        """
        DELETE /api/cart/
        
        Очищает корзину (удаляет все товары).
        Опциональный эндпоинт, не указан в требованиях, но полезен для тестирования.
        """
        cart = CartService.get_or_create_cart(request.user)
        CartService.clear_cart(cart)
        
        return Response({'message': 'Корзина очищена'})

