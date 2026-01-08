"""
Админ-панель для моделей товаров и категорий.
"""

from django.contrib import admin
from .models import Category, Product, ProductCharacteristic, ProductImage, ProductView


class ProductCharacteristicInline(admin.TabularInline):
    """Inline для редактирования характеристик товара в админке."""
    model = ProductCharacteristic
    extra = 1


class ProductImageInline(admin.TabularInline):
    """Inline для редактирования изображений товара в админке."""
    model = ProductImage
    extra = 1


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Админ-панель для управления категориями."""
    
    list_display = ('name', 'slug', 'parent', 'created_at')
    list_filter = ('parent', 'created_at')
    search_fields = ('name', 'slug', 'description')
    prepopulated_fields = {'slug': ('name',)}
    ordering = ('name',)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    """Админ-панель для управления товарами."""
    
    list_display = ('name', 'slug', 'category', 'price', 'stock_quantity', 'is_active', 'created_at')
    list_filter = ('category', 'is_active', 'created_at')
    search_fields = ('name', 'slug', 'description')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [ProductCharacteristicInline, ProductImageInline]
    ordering = ('-created_at',)


@admin.register(ProductCharacteristic)
class ProductCharacteristicAdmin(admin.ModelAdmin):
    """Админ-панель для управления характеристиками товаров."""
    
    list_display = ('product', 'key', 'value')
    list_filter = ('key',)
    search_fields = ('product__name', 'key', 'value')


@admin.register(ProductImage)
class ProductImageAdmin(admin.ModelAdmin):
    """Админ-панель для управления изображениями товаров."""
    
    list_display = ('product', 'image_url', 'is_primary', 'order', 'created_at')
    list_filter = ('is_primary', 'created_at')
    search_fields = ('product__name',)


@admin.register(ProductView)
class ProductViewAdmin(admin.ModelAdmin):
    """Админ-панель для просмотров товаров."""
    
    list_display = ('product', 'user', 'session_id', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('product__name', 'user__email', 'session_id')
    readonly_fields = ('created_at',)

