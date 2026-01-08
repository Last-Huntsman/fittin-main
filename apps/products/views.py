"""
Views для товаров и категорий.

Views в Django REST Framework аналогичны @RestController в Spring Boot.
Они обрабатывают HTTP запросы и возвращают ответы.

Жизненный цикл запроса в DRF:
1. Запрос приходит на URL
2. DRF определяет соответствующий ViewSet/View
3. Выполняется authentication (проверка токена)
4. Выполняется permission (проверка прав доступа)
5. Выполняется throttling (ограничение частоты запросов)
6. Выполняется валидация данных через serializer
7. Вызывается метод view (list, retrieve, create и т.д.)
8. Возвращается ответ (сериализованные данные)
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.db.models import Q
from .models import Category, Product
from .serializers import (
    CategorySerializer,
    ProductListSerializer,
    ProductDetailSerializer,
    ProductFilterSerializer
)
from .services import CategoryService, ProductService


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet для категорий (только чтение).
    
    Аналогично:
    @RestController
    @RequestMapping("/api/v1/categories")
    public class CategoryController {
        @GetMapping
        public List<Category> getAllCategories() { ... }
    }
    """
    
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]  # Категории доступны всем
    
    def list(self, request):
        """
        GET /api/v1/categories/
        
        Возвращает список всех категорий с построением дерева.
        Использует кеширование для оптимизации.
        """
        categories = CategoryService.get_all_categories()
        return Response(categories)
    
    def retrieve(self, request, pk=None):
        """
        GET /api/v1/categories/{id}/
        
        Возвращает категорию по ID с дочерними категориями.
        """
        try:
            category = CategoryService.get_category_by_id(pk)
            serializer = self.get_serializer(category)
            return Response(serializer.data)
        except Category.DoesNotExist:
            return Response(
                {'detail': 'Категория не найдена'},
                status=status.HTTP_404_NOT_FOUND
            )


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet для товаров (только чтение).
    
    Поддерживает фильтрацию, сортировку и пагинацию.
    """
    
    queryset = Product.objects.filter(is_active=True)
    serializer_class = ProductListSerializer
    permission_classes = [AllowAny]  # Товары доступны всем (публичный каталог)
    
    def list(self, request):
        """
        GET /api/products/
        
        Возвращает список товаров с фильтрацией и сортировкой.
        
        Query параметры:
        - category_id: фильтр по категории (опционально)
        - min_price: минимальная цена (опционально)
        - max_price: максимальная цена (опционально)
        - search: поиск по названию/описанию (опционально)
        - sort_by: сортировка (price, name, created_at), по умолчанию created_at
        - sort_desc: направление сортировки (true/false), по умолчанию true
        - page: номер страницы, по умолчанию 1
        - page_size: размер страницы, по умолчанию 20
        
        Примеры запросов:
        - GET /api/products/?min_price=1000&max_price=5000&sort_by=price
        - GET /api/products/?category_id=1&page=1&page_size=10
        - GET /api/products/?search=шуба
        
        Жизненный цикл запроса:
        1. Клиент отправляет GET запрос с query параметрами
        2. DRF извлекает параметры из request.query_params (аналог @RequestParam в Spring)
        3. Serializer валидирует параметры (аналог @Valid в Spring)
        4. Service получает товары с фильтрацией через Django ORM
        5. Serializer преобразует товары в JSON (аналог ResponseEntity в Spring)
        6. Возвращается ответ с пагинацией
        
        Производительность:
        - Используется select_related для оптимизации запросов к категориям
        - Используется prefetch_related для оптимизации запросов к изображениям
        - Индексы в БД ускоряют фильтрацию по цене и категории
        """
        # Валидация фильтров из query параметров
        # В Spring Boot это было бы: @RequestParam(required = false) Integer categoryId
        filter_serializer = ProductFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)
        filters = filter_serializer.validated_data
        
        # Получение товаров через сервис
        # Аналогично вызову productService.getProducts(filters) в Spring
        products, total = ProductService.get_products(filters)
        
        # Сериализация товаров в JSON
        # Аналогично ResponseEntity.ok(productMapper.toDtoList(products)) в Spring
        serializer = ProductListSerializer(products, many=True)
        
        # Пагинация
        page = filters.get('page', 1)
        page_size = filters.get('page_size', 20)
        total_pages = (total + page_size - 1) // page_size
        
        return Response({
            'items': serializer.data,
            'total': total,
            'page': page,
            'page_size': page_size,
            'total_pages': total_pages
        })
    
    def retrieve(self, request, pk=None):
        """
        GET /api/products/<id>/
        
        Возвращает детальную информацию о товаре.
        Отслеживает просмотр товара для рекомендаций.
        
        Жизненный цикл запроса:
        1. Клиент отправляет GET запрос на /api/products/{id}/
        2. DRF извлекает id из URL
        3. Service получает товар из БД (с кешированием)
        4. Отслеживается просмотр товара для аналитики
        5. Serializer преобразует товар в JSON
        6. Возвращается детальная информация о товаре
        """
        product = ProductService.get_product_by_id(pk)
        
        if not product:
            return Response(
                {'detail': 'Товар не найден'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Отслеживание просмотра
        user = request.user if request.user.is_authenticated else None
        session_id = request.session.session_key or request.META.get('HTTP_X_SESSION_ID', 'anonymous')
        ProductService.track_product_view(pk, user=user, session_id=session_id)
        
        # Если product - это dict (из кеша), используем его напрямую
        if isinstance(product, dict):
            return Response(product)
        
        serializer = ProductDetailSerializer(product)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'], url_path='recommendations')
    def recommendations(self, request, pk=None):
        """
        GET /api/products/{id}/recommendations/
        
        Возвращает рекомендации для товара.
        Использует различные стратегии: content-based, collaborative, LLM, hybrid.
        """
        # Импортируем здесь, чтобы избежать циклических зависимостей
        from apps.integrations.services import RecommendationService
        
        limit = int(request.query_params.get('limit', 5))
        strategy = request.query_params.get('strategy', 'hybrid')
        
        recommendation_service = RecommendationService()
        recommendations = recommendation_service.get_recommendations(
            product_id=pk,
            user_id=request.user.id if request.user.is_authenticated else None,
            limit=limit,
            strategy=strategy
        )
        
        serializer = ProductListSerializer(recommendations, many=True)
        return Response({
            'products': serializer.data,
            'strategy': strategy
        })

