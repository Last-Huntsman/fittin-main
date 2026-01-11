"""
Integration тесты для API endpoints.

Тестируют:
- Аутентификацию (регистрация, вход)
- CRUD операции через API
- Обработку ошибок
- Права доступа
"""
import unittest
from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status

from apps.products.models import Category, Product
from apps.cart.models import Cart, CartItem
from apps.orders.models import Order

User = get_user_model()


class AuthAPITest(TestCase):
    """Тесты для API аутентификации."""

    def setUp(self):
        """Подготовка данных для тестов."""
        self.client = APIClient()



    def test_login_success(self):
        """Тест успешного входа."""
        user = User.objects.create_user(
            email='user@example.com',
            username='user',
            password='testpass123'
        )
        
        data = {
            'email': 'user@example.com',
            'password': 'testpass123'
        }
        response = self.client.post('/api/auth/login/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access_token', response.data)
        self.assertIn('refresh_token', response.data)

    def test_login_invalid_credentials(self):
        """Тест входа с неверными учетными данными."""
        data = {
            'email': 'user@example.com',
            'password': 'wrongpassword'
        }
        response = self.client.post('/api/auth/login/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertIn('неверный', response.data['detail'].lower())

    def test_me_endpoint_authenticated(self):
        """Тест получения информации о текущем пользователе (аутентифицированный)."""
        user = User.objects.create_user(
            email='user@example.com',
            username='user',
            password='testpass123'
        )
        self.client.force_authenticate(user=user)
        
        response = self.client.get('/api/auth/me/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], 'user@example.com')




class ProductAPITest(TestCase):
    """Тесты для API товаров."""

    def setUp(self):
        """Подготовка данных для тестов."""
        self.client = APIClient()
        self.category = Category.objects.create(name='Категория')
        self.product = Product.objects.create(
            name='Тестовый товар',
            description='Описание товара',
            price=Decimal('10000.00'),
            stock_quantity=10,
            category=self.category,
            is_active=True
        )

    def test_list_products(self):
        """Тест получения списка товаров."""
        response = self.client.get('/api/products/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('items', response.data)
        self.assertIn('total', response.data)
        self.assertEqual(len(response.data['items']), 1)

    def test_list_products_filter_by_category(self):
        """Тест фильтрации товаров по категории."""
        response = self.client.get(f'/api/products/?category_id={self.category.id}')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total'], 1)

    def test_list_products_search(self):
        """Тест поиска товаров."""
        response = self.client.get('/api/products/?search=Тестовый')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['total'], 1)

    def test_retrieve_product(self):
        """Тест получения товара по ID."""
        response = self.client.get(f'/api/products/{self.product.id}/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id'], self.product.id)
        self.assertEqual(response.data['name'], 'Тестовый товар')

    def test_retrieve_product_not_found(self):
        """Тест получения несуществующего товара."""
        response = self.client.get('/api/products/99999/')
        
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class CategoryAPITest(TestCase):
    """Тесты для API категорий."""

    def setUp(self):
        """Подготовка данных для тестов."""
        self.client = APIClient()
        self.category = Category.objects.create(name='Категория')
        self.child = Category.objects.create(name='Дочерняя', parent=self.category)

    def test_list_categories(self):
        """Тест получения списка категорий."""
        response = self.client.get('/api/categories/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)

    def test_retrieve_category(self):
        """Тест получения категории по ID."""
        response = self.client.get(f'/api/categories/{self.category.id}/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id'], self.category.id)


class CartAPITest(TestCase):
    """Тесты для API корзины."""

    def setUp(self):
        """Подготовка данных для тестов."""
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='user@example.com',
            username='user',
            password='testpass123'
        )
        self.client.force_authenticate(user=self.user)
        
        self.category = Category.objects.create(name='Категория')
        self.product = Product.objects.create(
            name='Товар',
            description='Описание',
            price=Decimal('10000.00'),
            stock_quantity=10,
            category=self.category,
            is_active=True
        )

    def test_get_cart(self):
        """Тест получения корзины."""
        response = self.client.get('/api/cart/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('items', response.data)

    def test_add_item_to_cart(self):
        """Тест добавления товара в корзину."""
        data = {
            'product_id': self.product.id,
            'quantity': 2
        }
        response = self.client.post('/api/cart/items/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(len(response.data['items']), 1)

    def test_add_item_to_cart_insufficient_stock(self):
        """Тест добавления товара при недостаточном количестве."""
        data = {
            'product_id': self.product.id,
            'quantity': 100  # Больше чем на складе
        }
        response = self.client.post('/api/cart/items/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('недостаточно', response.data['detail'].lower())

    def test_update_cart_item(self):
        """Тест обновления количества товара в корзине."""
        cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=cart, product=self.product, quantity=1)
        
        data = {'quantity': 3}
        response = self.client.put(f'/api/cart/{self.product.id}/update_item/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_remove_cart_item(self):
        """Тест удаления товара из корзины."""
        cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=cart, product=self.product, quantity=1)
        
        response = self.client.delete(f'/api/cart/items/{self.product.id}/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_cart_requires_authentication(self):
        """Тест что корзина требует аутентификации."""
        self.client.force_authenticate(user=None)
        
        response = self.client.get('/api/cart/')
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class OrderAPITest(TestCase):
    """Тесты для API заказов."""

    def setUp(self):
        """Подготовка данных для тестов."""
        self.client = APIClient()
        self.user = User.objects.create_user(
            email='user@example.com',
            username='user',
            password='testpass123'
        )
        self.client.force_authenticate(user=self.user)
        
        self.category = Category.objects.create(name='Категория')
        self.product = Product.objects.create(
            name='Товар',
            description='Описание',
            price=Decimal('10000.00'),
            stock_quantity=10,
            category=self.category,
            is_active=True
        )
        self.cart = Cart.objects.create(user=self.user)
        CartItem.objects.create(cart=self.cart, product=self.product, quantity=2)

    def test_create_order(self):
        """Тест создания заказа."""
        data = {
            'delivery_address': 'ул. Тестовая, д. 1, кв. 10',
            'delivery_city': 'Москва',
            'delivery_postal_code': '123456',
            'contact_phone': '+79991234567',
            'contact_email': 'user@example.com'
        }
        response = self.client.post('/api/orders/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('order_number', response.data)

    def test_create_order_empty_cart(self):
        """Тест создания заказа с пустой корзиной."""
        self.cart.items.all().delete()
        
        data = {
            'delivery_address': 'ул. Тестовая, д. 1',
            'delivery_city': 'Москва',
            'delivery_postal_code': '123456',
            'contact_phone': '+79991234567',
            'contact_email': 'user@example.com'
        }
        response = self.client.post('/api/orders/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_list_orders(self):
        """Тест получения списка заказов."""
        # Создаем заказ
        data = {
            'delivery_address': 'ул. Тестовая, д. 1',
            'delivery_city': 'Москва',
            'delivery_postal_code': '123456',
            'contact_phone': '+79991234567',
            'contact_email': 'user@example.com'
        }
        self.client.post('/api/orders/', data, format='json')
        
        response = self.client.get('/api/orders/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsInstance(response.data, list)
        self.assertEqual(len(response.data), 1)

    def test_retrieve_order(self):
        """Тест получения заказа по ID."""
        from apps.orders.services import OrderService
        
        data = {
            'delivery_address': 'ул. Тестовая, д. 1',
            'delivery_city': 'Москва',
            'delivery_postal_code': '123456',
            'contact_phone': '+79991234567',
            'contact_email': 'user@example.com'
        }
        order = OrderService.create_order(self.user, data)
        
        response = self.client.get(f'/api/orders/{order.id}/')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id'], order.id)

    def test_orders_require_authentication(self):
        """Тест что заказы требуют аутентификации."""
        self.client.force_authenticate(user=None)
        
        response = self.client.get('/api/orders/')
        
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


if __name__ == '__main__':
    unittest.main()

