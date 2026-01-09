# products/views.py
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiTypes
from .models import Category, Product
from .serializers import (
    CategorySerializer,
    ProductListSerializer,
    ProductDetailSerializer,
    ProductFilterSerializer
)
from .services import CategoryService, ProductService


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]

    @extend_schema(
        responses=OpenApiTypes.OBJECT,
        description="Возвращает список всех категорий с построением дерева"
    )
    def list(self, request):
        categories = CategoryService.get_all_categories()
        return Response(categories)

    @extend_schema(
        responses=CategorySerializer,
        description="Возвращает категорию по ID с дочерними категориями"
    )
    def retrieve(self, request, pk=None):
        try:
            category = CategoryService.get_category_by_id(pk)
            serializer = self.get_serializer(category)
            return Response(serializer.data)
        except Category.DoesNotExist:
            return Response({'detail': 'Категория не найдена'}, status=status.HTTP_404_NOT_FOUND)


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Product.objects.filter(is_active=True)
    serializer_class = ProductListSerializer
    permission_classes = [AllowAny]

    @extend_schema(
        parameters=[
            OpenApiParameter(name='category_id', type=OpenApiTypes.INT, required=False),
            OpenApiParameter(name='min_price', type=OpenApiTypes.FLOAT, required=False),
            OpenApiParameter(name='max_price', type=OpenApiTypes.FLOAT, required=False),
            OpenApiParameter(name='search', type=OpenApiTypes.STR, required=False),
            OpenApiParameter(name='sort_by', type=OpenApiTypes.STR, required=False),
            OpenApiParameter(name='sort_desc', type=OpenApiTypes.BOOL, required=False),
            OpenApiParameter(name='page', type=OpenApiTypes.INT, required=False),
            OpenApiParameter(name='page_size', type=OpenApiTypes.INT, required=False)
        ],
        responses=OpenApiTypes.OBJECT,
        description="Список товаров с фильтрацией, сортировкой и пагинацией"
    )
    def list(self, request):
        filter_serializer = ProductFilterSerializer(data=request.query_params)
        filter_serializer.is_valid(raise_exception=True)
        filters = filter_serializer.validated_data
        products, total = ProductService.get_products(filters)
        serializer = ProductListSerializer(products, many=True)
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

    @extend_schema(
        responses=ProductDetailSerializer,
        description="Детальная информация о товаре по ID"
    )
    def retrieve(self, request, pk=None):
        product = ProductService.get_product_by_id(pk)
        if not product:
            return Response({'detail': 'Товар не найден'}, status=status.HTTP_404_NOT_FOUND)

        user = request.user if request.user.is_authenticated else None
        session_id = request.session.session_key or request.META.get('HTTP_X_SESSION_ID', 'anonymous')
        ProductService.track_product_view(pk, user=user, session_id=session_id)

        if isinstance(product, dict):
            return Response(product)

        serializer = ProductDetailSerializer(product)
        return Response(serializer.data)
