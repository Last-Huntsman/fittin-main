"""
Админ-панель для моделей заказов.
"""

from django.contrib import admin
from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    """Inline для редактирования товаров в заказе в админке."""
    model = OrderItem
    extra = 0
    readonly_fields = ('subtotal',)

from django.contrib import admin
from .models import Order, OrderItem

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'order_number', 'user', 'total_amount', 'created_at')
    readonly_fields = ('order_number', 'created_at')
    list_filter = ('created_at',)

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    """Админ-панель для управления товарами в заказах."""

    list_display = ('order', 'product', 'quantity', 'price_at_purchase', 'subtotal', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('order__order_number', 'product__name')
    readonly_fields = ('subtotal', 'created_at')
