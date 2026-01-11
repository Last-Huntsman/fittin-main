"""
Unit тесты для OrderService.

Тестируют:
- Создание заказа из корзины
- Проверку наличия товара на складе
- Очистку корзины после создания заказа
- Получение заказов пользователя
- Получение заказа по ID
- Обработку ошибок (пустая корзина, недостаточно товара)
"""
import unittest
from decimal import Decimal
from django.test import TestCase
from django.core.exceptions import ValidationError

from apps.users.models import User
from apps.products.models import Category, Product
from apps.cart.models import Cart, CartItem
from apps.orders.models import Order, OrderItem
from apps.orders.services import OrderService


class OrderServiceTest(TestCase):
    """Тесты для OrderService."""

    def setUp(self):
        """Подготовка данных для тестов."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.category = Category.objects.create(name='Категория')
        self.product1 = Product.objects.create(
            name='Товар 1',
            description='Описание',
            price=Decimal('10000.00'),
            stock_quantity=10,
            category=self.category,
            is_active=True
        )
        self.product2 = Product.objects.create(
            name='Товар 2',
            description='Описание',
            price=Decimal('5000.00'),
            stock_quantity=5,
            category=self.category,
            is_active=True
        )
        self.cart = Cart.objects.create(user=self.user)

    def test_create_order_success(self):
        """Тест успешного создания заказа."""
        CartItem.objects.create(cart=self.cart, product=self.product1, quantity=2)
        CartItem.objects.create(cart=self.cart, product=self.product2, quantity=1)
        
        order_data = {
            'delivery_address': 'ул. Тестовая, д. 1, кв. 10',
            'delivery_city': 'Москва',
            'delivery_postal_code': '123456',
            'contact_phone': '+79991234567',
            'contact_email': 'test@example.com'
        }
        
        order = OrderService.create_order(self.user, order_data)
        
        self.assertIsNotNone(order.id)
        self.assertEqual(order.user, self.user)
        self.assertEqual(order.total_amount, Decimal('25000.00'))  # 10000*2 + 5000*1
        self.assertEqual(OrderItem.objects.filter(order=order).count(), 2)
        
        # Корзина должна быть очищена
        self.assertEqual(CartItem.objects.filter(cart=self.cart).count(), 0)

    def test_create_order_updates_stock(self):
        """Тест обновления количества товара на складе после создания заказа."""
        initial_stock = self.product1.stock_quantity
        CartItem.objects.create(cart=self.cart, product=self.product1, quantity=3)
        
        order_data = {
            'delivery_address': 'ул. Тестовая, д. 1',
            'delivery_city': 'Москва',
            'delivery_postal_code': '123456',
            'contact_phone': '+79991234567',
            'contact_email': 'test@example.com'
        }
        
        OrderService.create_order(self.user, order_data)
        
        self.product1.refresh_from_db()
        self.assertEqual(self.product1.stock_quantity, initial_stock - 3)

    def test_create_order_empty_cart(self):
        """Тест создания заказа с пустой корзиной."""
        order_data = {
            'delivery_address': 'ул. Тестовая, д. 1',
            'delivery_city': 'Москва',
            'delivery_postal_code': '123456',
            'contact_phone': '+79991234567',
            'contact_email': 'test@example.com'
        }
        
        with self.assertRaises(ValidationError) as cm:
            OrderService.create_order(self.user, order_data)
        
        self.assertIn('Корзина пуста', str(cm.exception))

    def test_create_order_no_cart(self):
        """Тест создания заказа при отсутствии корзины."""
        self.cart.delete()
        
        order_data = {
            'delivery_address': 'ул. Тестовая, д. 1',
            'delivery_city': 'Москва',
            'delivery_postal_code': '123456',
            'contact_phone': '+79991234567',
            'contact_email': 'test@example.com'
        }
        
        with self.assertRaises(ValidationError) as cm:
            OrderService.create_order(self.user, order_data)
        
        self.assertIn('Корзина не найдена', str(cm.exception))

    def test_create_order_insufficient_stock(self):
        """Тест создания заказа при недостаточном количестве товара."""
        CartItem.objects.create(cart=self.cart, product=self.product1, quantity=15)  # Больше чем на складе
        
        order_data = {
            'delivery_address': 'ул. Тестовая, д. 1',
            'delivery_city': 'Москва',
            'delivery_postal_code': '123456',
            'contact_phone': '+79991234567',
            'contact_email': 'test@example.com'
        }
        
        with self.assertRaises(ValidationError) as cm:
            OrderService.create_order(self.user, order_data)
        
        self.assertIn('Недостаточно товара на складе', str(cm.exception))

    def test_create_order_saves_price_at_purchase(self):
        """Тест сохранения цены товара на момент покупки."""
        CartItem.objects.create(cart=self.cart, product=self.product1, quantity=1)
        
        order_data = {
            'delivery_address': 'ул. Тестовая, д. 1',
            'delivery_city': 'Москва',
            'delivery_postal_code': '123456',
            'contact_phone': '+79991234567',
            'contact_email': 'test@example.com'
        }
        
        order = OrderService.create_order(self.user, order_data)
        order_item = OrderItem.objects.get(order=order, product=self.product1)
        
        self.assertEqual(order_item.price_at_purchase, self.product1.price)
        
        # Изменяем цену товара после заказа
        self.product1.price = Decimal('15000.00')
        self.product1.save()
        
        # Цена в заказе не должна измениться
        order_item.refresh_from_db()
        self.assertEqual(order_item.price_at_purchase, Decimal('10000.00'))

    def test_get_user_orders(self):
        """Тест получения заказов пользователя."""
        # Создаем несколько заказов
        for i in range(3):
            order_data = {
                'delivery_address': f'ул. Тестовая, д. {i+1}',
                'delivery_city': 'Москва',
                'delivery_postal_code': '123456',
                'contact_phone': '+79991234567',
                'contact_email': 'test@example.com'
            }
            CartItem.objects.create(cart=self.cart, product=self.product1, quantity=1)
            OrderService.create_order(self.user, order_data)
        
        orders = OrderService.get_user_orders(self.user)
        self.assertEqual(orders.count(), 3)

    def test_get_user_orders_pagination(self):
        """Тест пагинации заказов пользователя."""
        # Создаем 5 заказов
        for i in range(5):
            order_data = {
                'delivery_address': f'ул. Тестовая, д. {i+1}',
                'delivery_city': 'Москва',
                'delivery_postal_code': '123456',
                'contact_phone': '+79991234567',
                'contact_email': 'test@example.com'
            }
            CartItem.objects.create(cart=self.cart, product=self.product1, quantity=1)
            OrderService.create_order(self.user, order_data)
        
        orders = OrderService.get_user_orders(self.user, skip=0, limit=3)
        self.assertEqual(len(list(orders)), 3)

    def test_get_order_by_id_success(self):
        """Тест получения заказа по ID (успешный случай)."""
        CartItem.objects.create(cart=self.cart, product=self.product1, quantity=1)
        order_data = {
            'delivery_address': 'ул. Тестовая, д. 1',
            'delivery_city': 'Москва',
            'delivery_postal_code': '123456',
            'contact_phone': '+79991234567',
            'contact_email': 'test@example.com'
        }
        order = OrderService.create_order(self.user, order_data)
        
        retrieved_order = OrderService.get_order_by_id(order.id, self.user)
        self.assertEqual(retrieved_order.id, order.id)

    def test_get_order_by_id_nonexistent(self):
        """Тест получения несуществующего заказа."""
        order = OrderService.get_order_by_id(99999, self.user)
        self.assertIsNone(order)

    def test_get_order_by_id_other_user(self):
        """Тест получения заказа другого пользователя (должен вернуть None)."""
        other_user = User.objects.create_user(
            username='otheruser',
            email='other@example.com',
            password='pass123'
        )
        other_cart = Cart.objects.create(user=other_user)
        CartItem.objects.create(cart=other_cart, product=self.product1, quantity=1)
        
        order_data = {
            'delivery_address': 'ул. Тестовая, д. 1',
            'delivery_city': 'Москва',
            'delivery_postal_code': '123456',
            'contact_phone': '+79991234567',
            'contact_email': 'other@example.com'
        }
        order = OrderService.create_order(other_user, order_data)
        
        # Текущий пользователь не должен видеть заказ другого пользователя
        retrieved_order = OrderService.get_order_by_id(order.id, self.user)
        self.assertIsNone(retrieved_order)


if __name__ == '__main__':
    unittest.main()

