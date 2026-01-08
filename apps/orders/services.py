"""
Сервисный слой для работы с заказами.

Содержит бизнес-логику для создания и управления заказами.

Этот сервис отвечает за:
- Создание заказа из корзины пользователя
- Проверку наличия товаров на складе
- Сохранение цены товара на момент покупки (price_at_purchase)
- Уменьшение количества товаров на складе
- Автоматическую очистку корзины после создания заказа
- Получение заказов пользователя
- Обновление статусов заказов и платежей

Безопасность:
- Пользователь может создать заказ ТОЛЬКО из своей корзины
- Пользователь может получить ТОЛЬКО свои заказы
- Проверка наличия товаров на складе перед созданием заказа
- Использование транзакций (@transaction.atomic) для целостности данных

Бизнес-логика:
- При создании заказа цена товара копируется в price_at_purchase
  Это позволяет сохранить историческую цену, даже если цена товара изменится
- Количество товаров на складе уменьшается автоматически
- Корзина очищается автоматически после успешного создания заказа
"""

from django.db import transaction
from django.core.exceptions import ValidationError
from decimal import Decimal
import uuid
from datetime import datetime
from .models import Order, OrderItem, OrderStatus, PaymentStatus
from apps.cart.models import Cart, CartItem
from apps.products.models import Product


class OrderService:
    """Сервис для работы с заказами."""
    
    @staticmethod
    def _generate_order_number():
        """Генерирует уникальный номер заказа."""
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        unique_id = str(uuid.uuid4())[:8].upper()
        return f"ORD-{timestamp}-{unique_id}"
    
    @staticmethod
    @transaction.atomic
    def create_order(user, order_data):
        """
        Создает заказ из корзины пользователя.
        
        Жизненный цикл создания заказа:
        1. Получаем корзину пользователя
        2. Проверяем наличие товаров в корзине
        3. Проверяем наличие товаров на складе
        4. Создаем заказ
        5. Создаем товары в заказе с сохранением цены на момент покупки
        6. Уменьшаем количество товаров на складе
        7. Очищаем корзину
        """
        # Получаем корзину
        try:
            cart = Cart.objects.select_related('user').prefetch_related(
                'items__product'
            ).get(user=user)
        except Cart.DoesNotExist:
            raise ValidationError("Корзина не найдена")
        
        # Получаем товары в корзине
        cart_items = CartItem.objects.select_related('product').filter(cart=cart)
        
        if not cart_items.exists():
            raise ValidationError("Корзина пуста")
        
        # Проверяем наличие товаров на складе и вычисляем общую стоимость
        total_amount = Decimal('0')
        items_to_process = []
        
        for cart_item in cart_items:
            product = cart_item.product
            
            # Проверка наличия на складе
            if product.stock_quantity < cart_item.quantity:
                raise ValidationError(
                    f"Недостаточно товара на складе: {product.name}. "
                    f"Доступно: {product.stock_quantity}, требуется: {cart_item.quantity}"
                )
            
            # Вычисляем стоимость
            item_total = product.price * cart_item.quantity
            total_amount += item_total
            
            items_to_process.append({
                'product': product,
                'quantity': cart_item.quantity,
                'price': product.price
            })
        
        # Создаем заказ
        order = Order.objects.create(
            order_number=OrderService._generate_order_number(),
            user=user,
            total_amount=total_amount,
            status=OrderStatus.PENDING,
            delivery_address=order_data['delivery_address'],
            delivery_city=order_data['delivery_city'],
            delivery_postal_code=order_data['delivery_postal_code'],
            delivery_country=order_data.get('delivery_country', 'Russia'),
            contact_phone=order_data['contact_phone'],
            contact_email=order_data['contact_email'],
            customer_notes=order_data.get('customer_notes'),
            payment_status=PaymentStatus.PENDING
        )
        
        # Создаем товары в заказе и обновляем склад
        for item_data in items_to_process:
            product = item_data['product']
            quantity = item_data['quantity']
            price = item_data['price']
            
            # Создаем товар в заказе
            OrderItem.objects.create(
                order=order,
                product=product,
                quantity=quantity,
                price_at_purchase=price
            )
            
            # Уменьшаем количество на складе
            product.stock_quantity -= quantity
            product.save(update_fields=['stock_quantity'])
        
        # Очищаем корзину
        cart_items.delete()
        
        return order
    
    @staticmethod
    def get_order_by_id(order_id, user):
        """
        Получает заказ по ID, проверяя принадлежность пользователю.
        """
        try:
            return Order.objects.prefetch_related('items__product').get(id=order_id, user=user)
        except Order.DoesNotExist:
            return None
    
    @staticmethod
    def get_user_orders(user, skip=0, limit=20):
        """
        Получает список заказов пользователя.
        """
        return Order.objects.prefetch_related('items__product').filter(
            user=user
        ).order_by('-created_at')[skip:skip + limit]
    
    @staticmethod
    def get_order_items(order):
        """
        Получает товары заказа с информацией о товарах.
        """
        return OrderItem.objects.select_related('product').filter(order=order)
    
    @staticmethod
    @transaction.atomic
    def update_order_status(order_id, status):
        """Обновляет статус заказа."""
        try:
            order = Order.objects.get(id=order_id)
            order.status = status
            order.save(update_fields=['status'])
            return order
        except Order.DoesNotExist:
            return None
    
    @staticmethod
    @transaction.atomic
    def update_payment_status(order_id, payment_status, payment_id=None):
        """
        Обновляет статус платежа заказа.
        
        При успешной оплате автоматически обновляет статус заказа на PAID.
        """
        try:
            order = Order.objects.get(id=order_id)
            order.payment_status = payment_status
            
            if payment_id:
                order.payment_id = payment_id
            
            if payment_status == PaymentStatus.SUCCEEDED:
                order.status = OrderStatus.PAID
                from django.utils import timezone
                order.paid_at = timezone.now()
            
            order.save()
            return order
        except Order.DoesNotExist:
            return None

