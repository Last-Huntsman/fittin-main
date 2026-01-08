"""
Serializers для заказов.

Эти serializers используются для:
- Создания заказа из корзины
- Получения информации о заказе
- Отображения истории заказов
"""

from rest_framework import serializers
from .models import Order, OrderItem


class OrderItemResponseSerializer(serializers.ModelSerializer):
    """
    Serializer для товара в заказе в ответе API.
    
    Включает информацию о товаре и цену на момент покупки.
    """
    
    product_id = serializers.IntegerField(source='product.id', read_only=True)
    product_name = serializers.CharField(source='product.name', read_only=True)
    subtotal = serializers.SerializerMethodField()
    
    class Meta:
        model = OrderItem
        fields = ('product_id', 'product_name', 'quantity', 'price_at_purchase', 'subtotal')
    
    def get_subtotal(self, obj):
        """Вычисляет стоимость товара (цена * количество)."""
        return obj.subtotal


class OrderCreateSerializer(serializers.Serializer):
    """
    Serializer для создания заказа.
    
    Пример структуры:
    public class OrderCreateDto {
        private String deliveryAddress;
        private String deliveryCity;
        // ...
    }
    """
    
    delivery_address = serializers.CharField(required=True, min_length=10)
    delivery_city = serializers.CharField(required=True, min_length=2)
    delivery_postal_code = serializers.CharField(required=True, min_length=5)
    delivery_country = serializers.CharField(default='Russia', required=False)
    contact_phone = serializers.CharField(required=True)
    contact_email = serializers.EmailField(required=True)
    customer_notes = serializers.CharField(required=False, allow_null=True, allow_blank=True)


class OrderResponseSerializer(serializers.ModelSerializer):
    """
    Serializer для ответа с информацией о заказе.
    
    Включает все данные заказа, включая список товаров.
    """
    
    items = OrderItemResponseSerializer(source='items.all', many=True, read_only=True)
    status = serializers.CharField(read_only=True)
    payment_status = serializers.CharField(read_only=True)
    
    class Meta:
        model = Order
        fields = (
            'id', 'order_number', 'total_amount', 'status', 'payment_status',
            'payment_url', 'delivery_address', 'delivery_city',
            'items', 'created_at'
        )
        read_only_fields = ('id', 'order_number', 'total_amount', 'status', 'payment_status', 'created_at')

