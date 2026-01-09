from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal
import uuid
from datetime import datetime

class Order(models.Model):
    """Модель заказа пользователя без оплаты."""

    order_number = models.CharField(max_length=50, unique=True, db_index=True)
    user = models.ForeignKey(
        'users.User',
        on_delete=models.RESTRICT,
        related_name='orders'
    )
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    delivery_address = models.TextField()
    delivery_city = models.CharField(max_length=100)
    delivery_postal_code = models.CharField(max_length=20)
    delivery_country = models.CharField(max_length=100, default='Russia')
    contact_phone = models.CharField(max_length=20)
    contact_email = models.EmailField()
    customer_notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'orders'
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.order_number:
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            unique_id = str(uuid.uuid4())[:8].upper()
            self.order_number = f"ORD-{timestamp}-{unique_id}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Order {self.order_number} by {self.user.email}"


class OrderItem(models.Model):
    """Товар в заказе без оплаты."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey('products.Product', on_delete=models.RESTRICT, related_name='order_items')
    quantity = models.IntegerField(validators=[MinValueValidator(1)])
    price_at_purchase = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'order_items'

    @property
    def subtotal(self):
        return self.price_at_purchase * self.quantity

    def __str__(self):
        return f"{self.product.name} x {self.quantity} in Order {self.order.order_number}"
