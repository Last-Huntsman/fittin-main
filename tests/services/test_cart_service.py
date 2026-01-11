"""
Unit тесты для CartService.

Тестируют:
- Создание и получение корзины
- Добавление товаров в корзину
- Обновление количества товаров
- Удаление товаров из корзины
- Очистку корзины
- Обработку ошибок (недостаточно товара на складе, товар не найден)
"""
import unittest
from decimal import Decimal
from django.test import TestCase
from django.core.exceptions import ValidationError

from apps.users.models import User
from apps.products.models import Category, Product
from apps.cart.models import Cart, CartItem
from apps.cart.services import CartService


class CartServiceTest(TestCase):
    """Тесты для CartService."""

    def setUp(self):
        """Подготовка данных для тестов."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.category = Category.objects.create(name='Категория')
        self.product = Product.objects.create(
            slug = 'test-product',
            name='Тестовый товар',
            description='Описание',
            price=Decimal('10000.00'),
            stock_quantity=10,
            category=self.category,
            is_active=True
        )

    def test_get_or_create_cart_new(self):
        """Тест получения или создания новой корзины."""
        cart = CartService.get_or_create_cart(self.user)
        self.assertIsNotNone(cart.id)
        self.assertEqual(cart.user, self.user)

    def test_get_or_create_cart_existing(self):
        """Тест получения существующей корзины."""
        existing_cart = Cart.objects.create(user=self.user)
        cart = CartService.get_or_create_cart(self.user)
        self.assertEqual(cart.id, existing_cart.id)

    def test_add_item_new(self):
        """Тест добавления нового товара в корзину."""
        cart = CartService.get_or_create_cart(self.user)
        cart_item = CartService.add_item(cart, self.product.id, 2)
        
        self.assertIsNotNone(cart_item.id)
        self.assertEqual(cart_item.quantity, 2)
        self.assertEqual(cart_item.product, self.product)

    def test_add_item_existing(self):
        """Тест добавления существующего товара (увеличение количества)."""
        cart = CartService.get_or_create_cart(self.user)
        CartService.add_item(cart, self.product.id, 2)
        cart_item = CartService.add_item(cart, self.product.id, 3)
        
        self.assertEqual(cart_item.quantity, 5)  # 2 + 3

    def test_add_item_insufficient_stock(self):
        """Тест добавления товара при недостаточном количестве на складе."""
        cart = CartService.get_or_create_cart(self.user)
        
        with self.assertRaises(ValidationError) as cm:
            CartService.add_item(cart, self.product.id, 15)  # Больше чем на складе
        
        self.assertIn('Недостаточно товара', str(cm.exception))

    def test_add_item_inactive_product(self):
        """Тест добавления неактивного товара."""
        inactive_product = Product.objects.create(
            name='Неактивный товар',
            description='Описание',
            price=Decimal('5000.00'),
            stock_quantity=5,
            category=self.category,
            is_active=False
        )
        cart = CartService.get_or_create_cart(self.user)
        
        with self.assertRaises(ValidationError) as cm:
            CartService.add_item(cart, inactive_product.id, 1)
        
        self.assertIn('не найден или недоступен', str(cm.exception))

    def test_add_item_nonexistent_product(self):
        """Тест добавления несуществующего товара."""
        cart = CartService.get_or_create_cart(self.user)
        
        with self.assertRaises(ValidationError) as cm:
            CartService.add_item(cart, 99999, 1)
        
        self.assertIn('не найден или недоступен', str(cm.exception))

    def test_update_item_quantity(self):
        """Тест обновления количества товара."""
        cart = CartService.get_or_create_cart(self.user)
        CartService.add_item(cart, self.product.id, 2)
        
        result = CartService.update_item_quantity(cart, self.product.id, 5)
        self.assertTrue(result)
        
        cart_item = CartItem.objects.get(cart=cart, product=self.product)
        self.assertEqual(cart_item.quantity, 5)

    def test_update_item_quantity_to_zero(self):
        """Тест обновления количества до 0 (удаление)."""
        cart = CartService.get_or_create_cart(self.user)
        CartService.add_item(cart, self.product.id, 2)
        
        result = CartService.update_item_quantity(cart, self.product.id, 0)
        self.assertTrue(result)
        
        self.assertFalse(CartItem.objects.filter(cart=cart, product=self.product).exists())

    def test_update_item_quantity_insufficient_stock(self):
        """Тест обновления количества при недостаточном количестве на складе."""
        cart = CartService.get_or_create_cart(self.user)
        CartService.add_item(cart, self.product.id, 2)
        
        with self.assertRaises(ValidationError) as cm:
            CartService.update_item_quantity(cart, self.product.id, 15)
        
        self.assertIn('Недостаточно товара', str(cm.exception))

    def test_update_item_quantity_nonexistent(self):
        """Тест обновления количества несуществующего товара."""
        cart = CartService.get_or_create_cart(self.user)
        
        result = CartService.update_item_quantity(cart, self.product.id, 5)
        self.assertFalse(result)

    def test_remove_item(self):
        """Тест удаления товара из корзины."""
        cart = CartService.get_or_create_cart(self.user)
        CartService.add_item(cart, self.product.id, 2)
        
        result = CartService.remove_item(cart, self.product.id)
        self.assertTrue(result)
        self.assertFalse(CartItem.objects.filter(cart=cart, product=self.product).exists())

    def test_remove_item_nonexistent(self):
        """Тест удаления несуществующего товара."""
        cart = CartService.get_or_create_cart(self.user)
        
        result = CartService.remove_item(cart, self.product.id)
        self.assertFalse(result)


    def test_get_cart_items(self):
        """Тест получения товаров корзины."""
        cart = CartService.get_or_create_cart(self.user)
        CartService.add_item(cart, self.product.id, 2)
        
        items = CartService.get_cart_items(cart)
        self.assertEqual(items.count(), 1)
        self.assertEqual(items.first().product, self.product)

