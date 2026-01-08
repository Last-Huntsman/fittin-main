"""
Админ-панель для моделей заказов.
"""

from django.contrib import admin
from .models import Order, OrderItem, RecommendationLog


class OrderItemInline(admin.TabularInline):
    """Inline для редактирования товаров в заказе в админке."""
    model = OrderItem
    extra = 0
    readonly_fields = ('subtotal',)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    """Админ-панель для управления заказами."""
    
    list_display = ('order_number', 'user', 'total_amount', 'status', 'payment_status', 'created_at')
    list_filter = ('status', 'payment_status', 'created_at')
    search_fields = ('order_number', 'user__email', 'contact_email', 'contact_phone')
    readonly_fields = ('order_number', 'created_at', 'updated_at', 'paid_at')
    inlines = [OrderItemInline]
    ordering = ('-created_at',)


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    """Админ-панель для управления товарами в заказах."""
    
    list_display = ('order', 'product', 'quantity', 'price_at_purchase', 'subtotal', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('order__order_number', 'product__name')
    readonly_fields = ('subtotal', 'created_at')


@admin.register(RecommendationLog)
class RecommendationLogAdmin(admin.ModelAdmin):
    """Админ-панель для логов рекомендаций."""
    
    list_display = ('user', 'product', 'recommended_product', 'strategy', 'was_clicked', 'was_purchased', 'created_at')
    list_filter = ('strategy', 'was_clicked', 'was_purchased', 'created_at')
    search_fields = ('user__email', 'product__name', 'recommended_product__name')
    readonly_fields = ('created_at',)

