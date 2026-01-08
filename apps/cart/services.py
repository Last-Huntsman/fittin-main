"""
Сервисный слой для работы с корзиной покупок.

Содержит бизнес-логику для управления корзиной покупок.

Этот сервис отвечает за:
- Создание корзины для пользователя (ленивая инициализация)
- Добавление товаров в корзину с проверкой наличия на складе
- Обновление количества товаров в корзине
- Удаление товаров из корзины
- Очистку корзины

Безопасность:
- Все операции автоматически привязаны к пользователю (request.user)
- Пользователь может работать ТОЛЬКО со своей корзиной
- Проверка наличия товара на складе перед добавлением
- Использование транзакций для целостности данных

Производительность:
- Используется select_for_update() для блокировки строк при обновлении
- Это предотвращает race conditions при одновременных запросах
"""

from django.db import transaction
from django.core.exceptions import ValidationError
from .models import Cart, CartItem
from apps.products.models import Product


class CartService:
    """Сервис для работы с корзиной."""
    
    @staticmethod
    def get_or_create_cart(user):
        """
        Получает или создает корзину для пользователя.
        
        Аналогично:
        @Transactional
        public Cart getOrCreateCart(User user) {
            return cartRepository.findByUser(user)
                .orElseGet(() -> cartRepository.save(new Cart(user)));
        }
        """
        cart, created = Cart.objects.get_or_create(user=user)
        return cart
    
    @staticmethod
    @transaction.atomic
    def add_item(cart, product_id, quantity):
        """
        Добавляет товар в корзину или обновляет количество.
        
        Использует транзакцию для обеспечения целостности данных.
        Используется транзакция для целостности данных.
        """
        try:
            product = Product.objects.select_for_update().get(id=product_id, is_active=True)
        except Product.DoesNotExist:
            raise ValidationError("Товар не найден или недоступен")
        
        # Проверка наличия на складе
        if product.stock_quantity < quantity:
            raise ValidationError(f"Недостаточно товара на складе. Доступно: {product.stock_quantity}")
        
        # Получаем или создаем товар в корзине
        cart_item, created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            defaults={'quantity': quantity}
        )
        
        if not created:
            # Обновляем количество, если товар уже есть в корзине
            new_quantity = cart_item.quantity + quantity
            if product.stock_quantity < new_quantity:
                raise ValidationError(f"Недостаточно товара на складе. Доступно: {product.stock_quantity}")
            cart_item.quantity = new_quantity
            cart_item.save()
        
        return cart_item
    
    @staticmethod
    @transaction.atomic
    def update_item_quantity(cart, product_id, quantity):
        """
        Обновляет количество товара в корзине.
        
        Args:
            cart: Объект корзины
            product_id: ID товара
            quantity: Новое количество (0 для удаления)
        
        Returns:
            bool: True если товар был обновлен, False если не найден
        """
        if quantity == 0:
            return CartService.remove_item(cart, product_id)
        
        try:
            product = Product.objects.select_for_update().get(id=product_id, is_active=True)
        except Product.DoesNotExist:
            raise ValidationError("Товар не найден или недоступен")
        
        # Проверка наличия на складе
        if product.stock_quantity < quantity:
            raise ValidationError(f"Недостаточно товара на складе. Доступно: {product.stock_quantity}")
        
        try:
            cart_item = CartItem.objects.select_for_update().get(cart=cart, product_id=product_id)
            cart_item.quantity = quantity
            cart_item.save()
            return True
        except CartItem.DoesNotExist:
            return False
    
    @staticmethod
    @transaction.atomic
    def remove_item(cart, product_id):
        """
        Удаляет товар из корзины.
        
        Returns:
            bool: True если товар был удален, False если не найден
        """
        deleted = CartItem.objects.filter(cart=cart, product_id=product_id).delete()[0]
        return deleted > 0
    
    @staticmethod
    @transaction.atomic
    def clear_cart(cart):
        """Очищает корзину (удаляет все товары)."""
        CartItem.objects.filter(cart=cart).delete()
    
    @staticmethod
    def get_cart_items(cart):
        """
        Получает все товары в корзине с информацией о товарах.
        
        Returns:
            QuerySet: QuerySet товаров в корзине с prefetch_related для оптимизации
        """
        return CartItem.objects.select_related('product', 'product__category').filter(cart=cart)

