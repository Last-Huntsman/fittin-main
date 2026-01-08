"""
Serializers для товаров и категорий.

Эти serializers используются для:
- Преобразования моделей Category и Product в JSON
- Валидации данных при создании/обновлении
- Сериализации вложенных структур (категории с детьми)
"""

from rest_framework import serializers
from .models import Category, Product, ProductCharacteristic, ProductImage


class ProductCharacteristicSerializer(serializers.ModelSerializer):
    """Serializer для характеристик товара."""
    
    class Meta:
        model = ProductCharacteristic
        fields = ('key', 'value')


class ProductImageSerializer(serializers.ModelSerializer):
    """Serializer для изображений товара."""
    
    class Meta:
        model = ProductImage
        fields = ('id', 'image_url', 'is_primary', 'order')


class CategoryInProductSerializer(serializers.ModelSerializer):
    """Упрощенный serializer категории для использования в Product."""
    
    class Meta:
        model = Category
        fields = ('id', 'name', 'slug', 'description', 'parent_id')


class CategorySerializer(serializers.ModelSerializer):
    """
    Serializer для категории с поддержкой вложенности.
    
    Использует рекурсивную сериализацию для построения дерева категорий.
    """
    
    children = serializers.SerializerMethodField()
    
    class Meta:
        model = Category
        fields = ('id', 'name', 'slug', 'description', 'parent_id', 'created_at', 'children')
        read_only_fields = ('id', 'created_at')
    
    def get_children(self, obj):
        """Рекурсивно получает дочерние категории."""
        children = obj.children.all()
        if children.exists():
            return CategorySerializer(children, many=True).data
        return []


class ProductListSerializer(serializers.ModelSerializer):
    """
    Serializer для списка товаров (упрощенный).
    
    Используется для отображения товаров в списке (без полного описания).
    """
    
    image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Product
        fields = ('id', 'name', 'slug', 'price', 'image_url', 'is_active', 'stock_quantity')
    
    def get_image_url(self, obj):
        """Получает URL основного изображения товара."""
        primary_image = obj.images.filter(is_primary=True).first()
        if primary_image:
            return primary_image.image_url
        first_image = obj.images.first()
        return first_image.image_url if first_image else None


class ProductDetailSerializer(serializers.ModelSerializer):
    """
    Serializer для детальной информации о товаре.
    
    Включает все данные: категорию, характеристики, изображения.
    """
    
    category = CategoryInProductSerializer(read_only=True)
    characteristics = ProductCharacteristicSerializer(many=True, read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)
    
    class Meta:
        model = Product
        fields = (
            'id', 'name', 'slug', 'description', 'price', 'stock_quantity',
            'is_active', 'category', 'characteristics', 'images',
            'created_at', 'updated_at'
        )
        read_only_fields = ('id', 'created_at', 'updated_at')


class ProductFilterSerializer(serializers.Serializer):
    """
    Serializer для фильтрации товаров.
    
    Используется для валидации параметров запроса при получении списка товаров.
    """
    
    category_id = serializers.IntegerField(required=False, allow_null=True)
    min_price = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, allow_null=True)
    max_price = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, allow_null=True)
    search = serializers.CharField(required=False, allow_null=True, allow_blank=True)
    sort_by = serializers.ChoiceField(
        choices=['price', 'name', 'created_at'],
        default='created_at',
        required=False
    )
    sort_desc = serializers.BooleanField(default=True, required=False)
    page = serializers.IntegerField(default=1, min_value=1, required=False)
    page_size = serializers.IntegerField(default=20, min_value=1, max_value=100, required=False)
    
    def validate(self, attrs):
        """Валидация: max_price должен быть больше min_price."""
        min_price = attrs.get('min_price')
        max_price = attrs.get('max_price')
        if min_price is not None and max_price is not None:
            if max_price < min_price:
                raise serializers.ValidationError({
                    'max_price': 'max_price должен быть больше или равен min_price'
                })
        return attrs

