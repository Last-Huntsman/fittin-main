from django.db import transaction
from django.core.exceptions import ValidationError
from decimal import Decimal
from .models import Order, OrderItem
from apps.cart.models import Cart, CartItem

class OrderService:

    @staticmethod
    @transaction.atomic
    def create_order(user, order_data):
        """Создает заказ из корзины пользователя без оплаты."""

        try:
            cart = Cart.objects.prefetch_related('items__product').get(user=user)
        except Cart.DoesNotExist:
            raise ValidationError("Корзина не найдена")

        cart_items = CartItem.objects.select_related('product').filter(cart=cart)
        if not cart_items.exists():
            raise ValidationError("Корзина пуста")

        total_amount = Decimal('0')
        items_to_process = []

        for cart_item in cart_items:
            product = cart_item.product
            if product.stock_quantity < cart_item.quantity:
                raise ValidationError(
                    f"Недостаточно товара на складе: {product.name}. "
                    f"Доступно: {product.stock_quantity}, требуется: {cart_item.quantity}"
                )
            total_amount += product.price * cart_item.quantity
            items_to_process.append({'product': product, 'quantity': cart_item.quantity, 'price': product.price})

        order = Order.objects.create(
            user=user,
            total_amount=total_amount,
            delivery_address=order_data['delivery_address'],
            delivery_city=order_data['delivery_city'],
            delivery_postal_code=order_data['delivery_postal_code'],
            delivery_country=order_data.get('delivery_country', 'Russia'),
            contact_phone=order_data['contact_phone'],
            contact_email=order_data['contact_email'],
            customer_notes=order_data.get('customer_notes')
        )

        for item in items_to_process:
            product = item['product']
            quantity = item['quantity']
            price = item['price']
            OrderItem.objects.create(order=order, product=product, quantity=quantity, price_at_purchase=price)
            product.stock_quantity -= quantity
            product.save(update_fields=['stock_quantity'])

        cart_items.delete()
        return order



    @staticmethod
    def get_user_orders(user, skip=0, limit=20):
        """
        Возвращает список заказов пользователя.
        Используется в OrderViewSet.list
        """
        return (
            Order.objects
            .filter(user=user)
            .order_by('-created_at')[skip:skip + limit]
        )

    @staticmethod
    def get_order_by_id(order_id, user):
        """
        Возвращает заказ по ID, только если он принадлежит пользователю.
        Используется в OrderViewSet.retrieve
        """
        try:
            return Order.objects.get(id=order_id, user=user)
        except Order.DoesNotExist:
            return None
