"""
Сервисный слой для работы с товарами и категориями.

Этот файл содержит бизнес-логику для работы с товарами и категориями.
Вся бизнес-логика отделена от контроллеров (views).

Архитектура:
- Models: Структура данных и связи между таблицами
- Serializers: Валидация и преобразование данных
- Services: Бизнес-логика (фильтрация, поиск, кеширование)
- Views: Обработка HTTP запросов

Принцип разделения ответственности (Single Responsibility Principle):
- Models: Определяют структуру данных и связи между таблицами
- Serializers: Валидируют входные данные и преобразуют модели в JSON
- Services: Содержат бизнес-логику (фильтрация, поиск, кеширование)
- Views: Обрабатывают HTTP запросы и вызывают сервисы

Преимущества такой архитектуры:
1. Легко тестировать бизнес-логику отдельно от HTTP слоя
2. Можно переиспользовать сервисы в разных views
3. Легко изменить реализацию без изменения API
4. Соответствует принципам SOLID
"""

from django.db.models import Q
from django.core.cache import cache
from django.conf import settings
from .models import Category, Product, ProductView


class CategoryService:
    """Сервис для работы с категориями."""
    
    @staticmethod
    def get_all_categories():
        """
        Получает все категории с построением дерева.
        
        Использует кеширование для оптимизации производительности.
        """
        cache_key = 'categories:all'
        cached_categories = cache.get(cache_key)
        
        if cached_categories is not None:
            return cached_categories
        
        categories = Category.objects.select_related('parent').prefetch_related('children').all()
        
        # Построение дерева категорий
        category_tree = CategoryService._build_category_tree(categories)
        
        # Кеширование на 1 час
        cache.set(cache_key, category_tree, timeout=settings.CACHES['default']['TIMEOUT'])
        
        return category_tree
    
    @staticmethod
    def _build_category_tree(categories):
        """Рекурсивно строит дерево категорий."""
        category_map = {cat.id: cat for cat in categories}
        root_categories = [cat for cat in categories if cat.parent_id is None]
        
        def build_children(cat):
            children = [child for child in categories if child.parent_id == cat.id]
            return {
                'id': cat.id,
                'name': cat.name,
                'slug': cat.slug,
                'description': cat.description,
                'parent_id': cat.parent_id,
                'created_at': cat.created_at,
                'children': [build_children(child) for child in children]
            }
        
        return [build_children(cat) for cat in root_categories]
    
    @staticmethod
    def get_category_by_id(category_id):
        """Получает категорию по ID с дочерними категориями."""
        return Category.objects.prefetch_related('children').get(id=category_id)


class ProductService:
    """Сервис для работы с товарами."""
    
    @staticmethod
    def get_product_by_id(product_id):
        """
        Получает товар по ID с полной информацией.
        
        Использует кеширование для оптимизации.
        """
        cache_key = f'product:{product_id}'
        cached_product = cache.get(cache_key)
        
        if cached_product is not None:
            return cached_product
        
        try:
            product = Product.objects.select_related('category').prefetch_related(
                'characteristics',
                'images'
            ).get(id=product_id, is_active=True)
            
            # Сериализация для кеша
            from .serializers import ProductDetailSerializer
            product_data = ProductDetailSerializer(product).data
            
            # Кеширование на 1 час
            cache.set(cache_key, product_data, timeout=settings.CACHES['default']['TIMEOUT'])
            
            return product
        except Product.DoesNotExist:
            return None
    
    @staticmethod
    def get_products(filters):
        """
        Получает список товаров с фильтрацией и сортировкой.
        
        Поддерживает:
        - Фильтрацию по категории
        - Фильтрацию по цене (min_price, max_price)
        - Поиск по названию/описанию
        - Сортировку по цене, названию, дате создания
        - Пагинацию
        """
        queryset = Product.objects.select_related('category').prefetch_related('images').filter(is_active=True)
        
        # Фильтрация по категории
        if filters.get('category_id'):
            queryset = queryset.filter(category_id=filters['category_id'])
        
        # Фильтрация по цене
        if filters.get('min_price') is not None:
            queryset = queryset.filter(price__gte=filters['min_price'])
        if filters.get('max_price') is not None:
            queryset = queryset.filter(price__lte=filters['max_price'])
        
        # Поиск
        if filters.get('search'):
            search_query = filters['search']
            queryset = queryset.filter(
                Q(name__icontains=search_query) |
                Q(description__icontains=search_query)
            )
        
        # Сортировка
        sort_by = filters.get('sort_by', 'created_at')
        sort_desc = filters.get('sort_desc', True)
        order_prefix = '-' if sort_desc else ''
        queryset = queryset.order_by(f'{order_prefix}{sort_by}')
        
        # Пагинация
        page = filters.get('page', 1)
        page_size = filters.get('page_size', 20)
        offset = (page - 1) * page_size
        
        total = queryset.count()
        products = list(queryset[offset:offset + page_size])
        
        return products, total
    
    @staticmethod
    def track_product_view(product_id, user=None, session_id=None):
        """
        Отслеживает просмотр товара для аналитики и рекомендаций.
        
        Используется для построения рекомендаций на основе поведения пользователей.
        """
        try:
            product = Product.objects.get(id=product_id)
            ProductView.objects.create(
                product=product,
                user=user,
                session_id=session_id or 'anonymous'
            )
        except Product.DoesNotExist:
            pass

