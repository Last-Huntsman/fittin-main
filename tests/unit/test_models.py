"""
Unit тесты для моделей Django.

Тестируют:
- Создание и сохранение моделей
- Валидацию полей
- Связи между моделями
- Методы моделей
- Свойства (properties)
"""
import unittest
from decimal import Decimal
from django.test import TestCase
from django.core.exceptions import ValidationError
from django.db import IntegrityError

from apps.users.models import User
from apps.products.models import Category, Product, ProductCharacteristic, ProductImage
from apps.cart.models import Cart, CartItem
from apps.orders.models import Order, OrderItem


class UserModelTest(TestCase):
    """Тесты для модели User."""

    def setUp(self):
        """Подготовка данных для тестов."""
        self.user_data = {
            'username': 'testuser',
            'email': 'test@example.com',
            'password': 'testpass123',
            'first_name': 'Test',
            'last_name': 'User',
        }

    def test_create_user(self):
        """Тест создания пользователя."""
        user = User.objects.create_user(**self.user_data)
        self.assertIsNotNone(user.id)
        self.assertEqual(user.email, 'test@example.com')
        self.assertEqual(user.username, 'testuser')
        self.assertTrue(user.is_active)
        self.assertFalse(user.is_staff)

    def test_user_str(self):
        """Тест строкового представления пользователя."""
        user = User.objects.create_user(**self.user_data)
        self.assertEqual(str(user), 'test@example.com')


    def test_user_phone_field(self):
        """Тест поля телефона."""
        user = User.objects.create_user(
            **self.user_data,
            phone='+79991234567'
        )
        self.assertEqual(user.phone, '+79991234567')


class CategoryModelTest(TestCase):
    """Тесты для модели Category."""

    def setUp(self):
        """Подготовка данных для тестов."""
        self.category = Category.objects.create(
            name='Тестовая категория',
            description='Описание категории'
        )



    def test_category_hierarchy(self):
        """Тест иерархии категорий."""
        parent = Category.objects.create(name='Родительская')
        child = Category.objects.create(name='Дочерняя', parent=parent)
        
        self.assertEqual(child.parent, parent)
        self.assertIn(child, parent.children.all())

    def test_category_str(self):
        """Тест строкового представления категории."""
        self.assertEqual(str(self.category), 'Тестовая категория')


class ProductModelTest(TestCase):
    """Тесты для модели Product."""

    def setUp(self):
        """Подготовка данных для тестов."""
        self.category = Category.objects.create(name='Категория товаров')
        self.product = Product.objects.create(
            name='Тестовый товар',
            description='Описание товара',
            price=Decimal('10000.00'),
            stock_quantity=10,
            category=self.category
        )

    def test_create_product(self):
        """Тест создания товара."""
        self.assertIsNotNone(self.product.id)
        self.assertEqual(self.product.name, 'Тестовый товар')
        self.assertEqual(self.product.price, Decimal('10000.00'))
        self.assertEqual(self.product.stock_quantity, 10)
        self.assertTrue(self.product.is_active)


    def test_product_category_relationship(self):
        """Тест связи товара с категорией."""
        self.assertEqual(self.product.category, self.category)
        self.assertIn(self.product, self.category.products.all())

    def test_product_str(self):
        """Тест строкового представления товара."""
        self.assertEqual(str(self.product), 'Тестовый товар')

    def test_product_negative_price_not_allowed(self):
        """Тест валидации отрицательной цены."""
        with self.assertRaises(ValidationError):
            product = Product(
                name='Товар',
                description='Описание',
                price=Decimal('-100.00'),
                category=self.category
            )
            product.full_clean()


class ProductCharacteristicModelTest(TestCase):
    """Тесты для модели ProductCharacteristic."""

    def setUp(self):
        """Подготовка данных для тестов."""
        self.category = Category.objects.create(name='Категория')
        self.product = Product.objects.create(
            name='Товар',
            description='Описание',
            price=Decimal('10000.00'),
            category=self.category
        )

    def test_create_characteristic(self):
        """Тест создания характеристики."""
        char = ProductCharacteristic.objects.create(
            product=self.product,
            key='Размер',
            value='42-46'
        )
        self.assertIsNotNone(char.id)
        self.assertEqual(char.key, 'Размер')
        self.assertEqual(char.value, '42-46')
        self.assertEqual(char.product, self.product)

    def test_characteristic_str(self):
        """Тест строкового представления характеристики."""
        char = ProductCharacteristic.objects.create(
            product=self.product,
            key='Цвет',
            value='Черный'
        )
        self.assertIn('Товар', str(char))
        self.assertIn('Цвет', str(char))
        self.assertIn('Черный', str(char))


class CartModelTest(TestCase):
    """Тесты для модели Cart."""

    def setUp(self):
        """Подготовка данных для тестов."""
        self.user = User.objects.create_user(
            username='user',
            email='user@example.com',
            password='pass123'
        )
        self.cart = Cart.objects.create(user=self.user)

    def test_create_cart(self):
        """Тест создания корзины."""
        self.assertIsNotNone(self.cart.id)
        self.assertEqual(self.cart.user, self.user)

    def test_cart_one_to_one_user(self):
        """Тест OneToOne связи с пользователем."""
        self.assertEqual(self.user.cart, self.cart)
        
        # Нельзя создать вторую корзину для того же пользователя
        with self.assertRaises(IntegrityError):
            Cart.objects.create(user=self.user)

    def test_cart_total_property(self):
        """Тест свойства total (общая стоимость корзины)."""
        category = Category.objects.create(name='Категория')
        product1 = Product.objects.create(
            name='Товар 1',
            description='Описание',
            price=Decimal('1000.00'),
            category=category
        )
        product2 = Product.objects.create(
            name='Товар 2',
            description='Описание',
            price=Decimal('2000.00'),
            category=category
        )
        
        CartItem.objects.create(cart=self.cart, product=product1, quantity=2)
        CartItem.objects.create(cart=self.cart, product=product2, quantity=1)
        
        expected_total = Decimal('1000.00') * 2 + Decimal('2000.00') * 1
        self.assertEqual(self.cart.total, expected_total)

    def test_cart_items_count_property(self):
        """Тест свойства items_count."""
        category = Category.objects.create(name='Категория')
        product = Product.objects.create(
            name='Товар',
            description='Описание',
            price=Decimal('1000.00'),
            category=category
        )
        
        self.assertEqual(self.cart.items_count, 0)
        
        CartItem.objects.create(cart=self.cart, product=product, quantity=1)
        self.assertEqual(self.cart.items_count, 1)


class CartItemModelTest(TestCase):
    """Тесты для модели CartItem."""

    def setUp(self):
        """Подготовка данных для тестов."""
        self.user = User.objects.create_user(
            username='user',
            email='user@example.com',
            password='pass123'
        )
        self.cart = Cart.objects.create(user=self.user)
        self.category = Category.objects.create(name='Категория')
        self.product = Product.objects.create(
            name='Товар',
            description='Описание',
            price=Decimal('5000.00'),
            category=self.category
        )

    def test_create_cart_item(self):
        """Тест создания товара в корзине."""
        item = CartItem.objects.create(
            cart=self.cart,
            product=self.product,
            quantity=2
        )
        self.assertIsNotNone(item.id)
        self.assertEqual(item.quantity, 2)

    def test_cart_item_subtotal_property(self):
        """Тест свойства subtotal (стоимость товара)."""
        item = CartItem.objects.create(
            cart=self.cart,
            product=self.product,
            quantity=3
        )
        expected_subtotal = Decimal('5000.00') * 3
        self.assertEqual(item.subtotal, expected_subtotal)

    def test_cart_item_unique_together(self):
        """Тест уникальности товара в корзине."""
        CartItem.objects.create(
            cart=self.cart,
            product=self.product,
            quantity=1
        )
        
        # Нельзя добавить тот же товар дважды
        with self.assertRaises(IntegrityError):
            CartItem.objects.create(
                cart=self.cart,
                product=self.product,
                quantity=2
            )

    def test_cart_item_min_quantity(self):
        """Тест минимального количества товара."""
        with self.assertRaises(ValidationError):
            item = CartItem(
                cart=self.cart,
                product=self.product,
                quantity=0
            )
            item.full_clean()


class OrderModelTest(TestCase):
    """Тесты для модели Order."""

    def setUp(self):
        """Подготовка данных для тестов."""
        self.user = User.objects.create_user(
            username='user',
            email='user@example.com',
            password='pass123'
        )

    def test_create_order(self):
        """Тест создания заказа."""
        order = Order.objects.create(
            user=self.user,
            total_amount=Decimal('15000.00'),
            delivery_address='ул. Тестовая, д. 1',
            delivery_city='Москва',
            delivery_postal_code='123456',
            contact_phone='+79991234567',
            contact_email='user@example.com'
        )
        self.assertIsNotNone(order.id)
        self.assertIsNotNone(order.order_number)
        self.assertTrue(order.order_number.startswith('ORD-'))

    def test_order_number_auto_generation(self):
        """Тест автоматической генерации номера заказа."""
        order = Order.objects.create(
            user=self.user,
            total_amount=Decimal('10000.00'),
            delivery_address='ул. Тестовая, д. 1',
            delivery_city='Москва',
            delivery_postal_code='123456',
            contact_phone='+79991234567',
            contact_email='user@example.com'
        )
        self.assertIsNotNone(order.order_number)
        self.assertIn('ORD-', order.order_number)

    def test_order_str(self):
        """Тест строкового представления заказа."""
        order = Order.objects.create(
            user=self.user,
            total_amount=Decimal('10000.00'),
            delivery_address='ул. Тестовая, д. 1',
            delivery_city='Москва',
            delivery_postal_code='123456',
            contact_phone='+79991234567',
            contact_email='user@example.com'
        )
        self.assertIn('ORD-', str(order))
        self.assertIn('user@example.com', str(order))


class OrderItemModelTest(TestCase):
    """Тесты для модели OrderItem."""

    def setUp(self):
        """Подготовка данных для тестов."""
        self.user = User.objects.create_user(
            username='user',
            email='user@example.com',
            password='pass123'
        )
        self.order = Order.objects.create(
            user=self.user,
            total_amount=Decimal('10000.00'),
            delivery_address='ул. Тестовая, д. 1',
            delivery_city='Москва',
            delivery_postal_code='123456',
            contact_phone='+79991234567',
            contact_email='user@example.com'
        )
        self.category = Category.objects.create(name='Категория')
        self.product = Product.objects.create(
            name='Товар',
            description='Описание',
            price=Decimal('5000.00'),
            category=self.category
        )

    def test_create_order_item(self):
        """Тест создания товара в заказе."""
        item = OrderItem.objects.create(
            order=self.order,
            product=self.product,
            quantity=2,
            price_at_purchase=Decimal('5000.00')
        )
        self.assertIsNotNone(item.id)
        self.assertEqual(item.quantity, 2)
        self.assertEqual(item.price_at_purchase, Decimal('5000.00'))

    def test_order_item_subtotal_property(self):
        """Тест свойства subtotal."""
        item = OrderItem.objects.create(
            order=self.order,
            product=self.product,
            quantity=3,
            price_at_purchase=Decimal('5000.00')
        )
        expected_subtotal = Decimal('5000.00') * 3
        self.assertEqual(item.subtotal, expected_subtotal)


if __name__ == '__main__':
    unittest.main()

