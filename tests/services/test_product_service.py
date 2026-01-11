"""
Unit тесты для ProductService и CategoryService.

Тестируют:
- Получение всех категорий (построение дерева)
- Получение категории по ID
- Получение товара по ID
- Получение списка товаров с фильтрацией
- Поиск товаров
- Сортировку товаров
- Пагинацию
- Отслеживание просмотров товаров
"""
import unittest
from decimal import Decimal
from django.test import TestCase

from apps.users.models import User
from apps.products.models import Category, Product, ProductView
from apps.products.services import CategoryService, ProductService


class CategoryServiceTest(TestCase):
    """Тесты для CategoryService."""

    def setUp(self):
        """Подготовка данных для тестов."""
        self.parent = Category.objects.create(name='Родительская категория')
        self.child1 = Category.objects.create(name='Дочерняя 1', parent=self.parent)
        self.child2 = Category.objects.create(name='Дочерняя 2', parent=self.parent)
        self.standalone = Category.objects.create(name='Самостоятельная категория')

    def test_get_all_categories(self):
        """Тест получения всех категорий с построением дерева."""
        categories_tree = CategoryService.get_all_categories()
        
        self.assertEqual(len(categories_tree), 2)  # parent и standalone
        
        # Находим родительскую категорию
        parent_category = next(cat for cat in categories_tree if cat['id'] == self.parent.id)
        self.assertEqual(len(parent_category['children']), 2)

    def test_get_category_by_id(self):
        """Тест получения категории по ID."""
        category = CategoryService.get_category_by_id(self.parent.id)
        self.assertEqual(category.id, self.parent.id)
        self.assertEqual(category.name, 'Родительская категория')


class ProductServiceTest(TestCase):
    """Тесты для ProductService."""

    def setUp(self):
        """Подготовка данных для тестов."""
        self.category = Category.objects.create(name='Категория')
        self.product1 = Product.objects.create(
            name='Товар 1',
            description='Описание товара 1',
            price=Decimal('10000.00'),
            stock_quantity=10,
            category=self.category,
            is_active=True
        )
        self.product2 = Product.objects.create(
            name='Товар 2',
            description='Описание товара 2',
            price=Decimal('20000.00'),
            stock_quantity=5,
            category=self.category,
            is_active=True
        )
        self.inactive_product = Product.objects.create(
            name='Неактивный товар',
            description='Описание',
            price=Decimal('5000.00'),
            stock_quantity=3,
            category=self.category,
            is_active=False
        )

    def test_get_product_by_id_success(self):
        """Тест получения товара по ID (успешный случай)."""
        product = ProductService.get_product_by_id(self.product1.id)
        self.assertIsNotNone(product)
        self.assertEqual(product.id, self.product1.id)
        self.assertEqual(product.name, 'Товар 1')

    def test_get_product_by_id_inactive(self):
        """Тест получения неактивного товара (должен вернуть None)."""
        product = ProductService.get_product_by_id(self.inactive_product.id)
        self.assertIsNone(product)

    def test_get_product_by_id_nonexistent(self):
        """Тест получения несуществующего товара."""
        product = ProductService.get_product_by_id(99999)
        self.assertIsNone(product)

    def test_get_products_all(self):
        """Тест получения всех товаров."""
        products, total = ProductService.get_products({})
        
        self.assertEqual(total, 2)  # Только активные товары
        self.assertEqual(len(products), 2)

    def test_get_products_filter_by_category(self):
        """Тест фильтрации товаров по категории."""
        other_category = Category.objects.create(name='Другая категория')
        other_product = Product.objects.create(
            name='Товар другой категории',
            description='Описание',
            price=Decimal('15000.00'),
            stock_quantity=7,
            category=other_category,
            is_active=True
        )
        
        filters = {'category_id': self.category.id}
        products, total = ProductService.get_products(filters)
        
        self.assertEqual(total, 2)
        self.assertEqual(len(products), 2)
        self.assertNotIn(other_product, products)

    def test_get_products_filter_by_min_price(self):
        """Тест фильтрации товаров по минимальной цене."""
        filters = {'min_price': Decimal('15000.00')}
        products, total = ProductService.get_products(filters)
        
        self.assertEqual(total, 1)
        self.assertEqual(products[0].id, self.product2.id)

    def test_get_products_filter_by_max_price(self):
        """Тест фильтрации товаров по максимальной цене."""
        filters = {'max_price': Decimal('15000.00')}
        products, total = ProductService.get_products(filters)
        
        self.assertEqual(total, 1)
        self.assertEqual(products[0].id, self.product1.id)

    def test_get_products_filter_by_price_range(self):
        """Тест фильтрации товаров по диапазону цен."""
        filters = {
            'min_price': Decimal('12000.00'),
            'max_price': Decimal('25000.00')
        }
        products, total = ProductService.get_products(filters)
        
        self.assertEqual(total, 1)
        self.assertEqual(products[0].id, self.product2.id)

    def test_get_products_search_by_name(self):
        """Тест поиска товаров по названию."""
        filters = {'search': 'Товар 1'}
        products, total = ProductService.get_products(filters)
        
        self.assertEqual(total, 1)
        self.assertEqual(products[0].id, self.product1.id)

    def test_get_products_search_by_description(self):
        """Тест поиска товаров по описанию."""
        filters = {'search': 'товара 2'}
        products, total = ProductService.get_products(filters)
        
        self.assertEqual(total, 1)
        self.assertEqual(products[0].id, self.product2.id)

    def test_get_products_sort_by_price_asc(self):
        """Тест сортировки товаров по цене (возрастание)."""
        filters = {'sort_by': 'price', 'sort_desc': False}
        products, total = ProductService.get_products(filters)
        
        self.assertEqual(products[0].price, Decimal('10000.00'))
        self.assertEqual(products[1].price, Decimal('20000.00'))

    def test_get_products_sort_by_price_desc(self):
        """Тест сортировки товаров по цене (убывание)."""
        filters = {'sort_by': 'price', 'sort_desc': True}
        products, total = ProductService.get_products(filters)
        
        self.assertEqual(products[0].price, Decimal('20000.00'))
        self.assertEqual(products[1].price, Decimal('10000.00'))

    def test_get_products_pagination(self):
        """Тест пагинации товаров."""
        # Создаем больше товаров для пагинации
        for i in range(5):
            Product.objects.create(
                name=f'Товар {i+3}',
                description='Описание',
                price=Decimal(f'{(i+3)*10000}.00'),
                stock_quantity=5,
                category=self.category,
                is_active=True
            )
        
        filters = {'page': 1, 'page_size': 3}
        products, total = ProductService.get_products(filters)
        
        self.assertEqual(total, 7)  # Всего активных товаров
        self.assertEqual(len(products), 3)  # На первой странице

    def test_track_product_view_with_user(self):
        """Тест отслеживания просмотра товара с пользователем."""
        user = User.objects.create_user(
            username='viewer',
            email='viewer@example.com',
            password='pass123'
        )
        
        ProductService.track_product_view(self.product1.id, user=user, session_id='session123')
        
        view = ProductView.objects.get(product=self.product1, user=user)
        self.assertEqual(view.session_id, 'session123')

    def test_track_product_view_anonymous(self):
        """Тест отслеживания просмотра товара анонимным пользователем."""
        ProductService.track_product_view(self.product1.id, session_id='session456')
        
        view = ProductView.objects.get(product=self.product1, session_id='session456')
        self.assertIsNone(view.user)

    def test_track_product_view_nonexistent_product(self):
        """Тест отслеживания просмотра несуществующего товара (не должно вызывать ошибку)."""
        # Не должно вызвать исключение
        ProductService.track_product_view(99999, session_id='session789')
        
        # Не должно быть создано записей
        self.assertEqual(ProductView.objects.filter(session_id='session789').count(), 0)


if __name__ == '__main__':
    unittest.main()

