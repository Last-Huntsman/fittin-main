"""
Serializers для корзины покупок.

Эти serializers используются для:
- Добавления товаров в корзину
- Обновления количества товаров
- Получения информации о корзине
"""

from rest_framework import serializers
from .models import Cart, CartItem


class CartItemAddSerializer(serializers.Serializer):
    """
    Serializer для добавления товара в корзину.
    
    Пример структуры:
    public class CartItemAddDto {
        private Long productId;
        private Integer quantity;
    }
    """
    
    product_id = serializers.IntegerField(required=True)
    quantity = serializers.IntegerField(default=1, min_value=1)


class CartItemUpdateSerializer(serializers.Serializer):
    """Serializer для обновления количества товара в корзине."""
    
    quantity = serializers.IntegerField(required=True, min_value=0)


class CartItemResponseSerializer(serializers.ModelSerializer):
    """
    Serializer для товара в корзине в ответе API.
    
    Включает информацию о товаре и вычисляемые поля (subtotal).
    """
    
    product_id = serializers.IntegerField(source='product.id', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    price = serializers.DecimalField(source='product.price', max_digits=10, decimal_places=2, read_only=True)
    subtotal = serializers.SerializerMethodField()
    
    class Meta:
        model = CartItem
        fields = ('product_id', 'product_name', 'price', 'quantity', 'subtotal')
    
    def get_subtotal(self, obj):
        """Вычисляет стоимость товара (цена * количество)."""
        return obj.subtotal


class CartResponseSerializer(serializers.ModelSerializer):
    """
    Serializer для ответа с информацией о корзине.
    
    Включает список товаров, общую стоимость и количество товаров.
    """
    
    items = CartItemResponseSerializer(source='items.all', many=True, read_only=True)
    total = serializers.SerializerMethodField()
    items_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Cart
        fields = ('items', 'total', 'items_count')
    
    def get_total(self, obj):
        """Вычисляет общую стоимость корзины."""
        return obj.total
    
    def get_items_count(self, obj):
        """Возвращает количество товаров в корзине."""
        return obj.items_count

