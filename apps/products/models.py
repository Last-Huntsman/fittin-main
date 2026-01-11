"""
Модели товаров и категорий.

Этот файл содержит модели:
- Category: Иерархическая категория товаров (self-referential)
- Product: Товар с характеристиками
- ProductCharacteristic: Характеристики товара (key-value)
- ProductImage: Изображения товара
- ProductView: Просмотры товаров для аналитики

Связи (Relationships):
- Category -> Category (self-referential, parent-child): Иерархия категорий
- Category -> Product (OneToMany): В категории может быть много товаров
- Product -> Category (ManyToOne): Товар принадлежит одной категории
- Product -> ProductCharacteristic (OneToMany): У товара много характеристик
- Product -> ProductImage (OneToMany): У товара много изображений
- Product -> ProductView (OneToMany): У товара много просмотров
"""
import uuid

from django.db import models
from django.utils.text import slugify
from django.core.validators import MinValueValidator


class Category(models.Model):
    """
    Модель категории товаров с поддержкой вложенности (иерархическая структура).
    
    Использует self-referential ForeignKey для создания дерева категорий.
    Это позволяет создавать категории с неограниченной глубиной вложенности.
    
    Пример структуры модели:
    @Entity
    @Table(name = "categories")
    public class Category {
        @Id
        @GeneratedValue(strategy = GenerationType.IDENTITY)
        private Long id;
        
        @Column(nullable = false)
        private String name;
        
        // Self-referential связь для иерархии
        // ManyToOne: Дочерняя категория принадлежит одной родительской
        @ManyToOne(fetch = FetchType.LAZY)
        @JoinColumn(name = "parent_id")
        private Category parent;  // Родительская категория (null для корневых)
        
        // OneToMany: Родительская категория может иметь много дочерних
        @OneToMany(mappedBy = "parent", cascade = CascadeType.ALL, orphanRemoval = true)
        private List<Category> children = new ArrayList<>();  // Дочерние категории
        
        // OneToMany: В категории может быть много товаров
        @OneToMany(mappedBy = "category")
        private List<Product> products = new ArrayList<>();
    }
    
    Связи (Relationships):
    - Category -> Category (self-referential, ManyToOne): 
      Дочерняя категория принадлежит одной родительской категории.
      parent_id может быть NULL для корневых категорий.
      При удалении родительской категории удаляются все дочерние (CASCADE).
      
    - Category -> Category (self-referential, OneToMany через related_name='children'):
      Родительская категория может иметь много дочерних категорий.
      Доступ через category.children.all() в Django ORM.
      
    - Category -> Product (OneToMany через related_name='products'):
      В категории может быть много товаров.
      Доступ через category.products.all() в Django ORM.
    """
    
    name = models.CharField(
        max_length=200,
        verbose_name='Название',
        help_text='Название категории товаров'
    )
    slug = models.SlugField(
        max_length=200,
        unique=True,
        db_index=True,
        verbose_name='URL slug',
        help_text='Уникальный идентификатор для URL (автоматически генерируется из названия)'
    )
    description = models.TextField(
        blank=True,
        null=True,
        verbose_name='Описание',
        help_text='Описание категории (опционально)'
    )
    
    # Self-referential ForeignKey для создания иерархии
    # ManyToOne: Дочерняя категория -> Родительская категория
    # parent_id может быть NULL для корневых категорий
    # При удалении родительской категории удаляются все дочерние (CASCADE)
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,  # При удалении родителя удаляются все дети
        related_name='children',    # Обратная связь: parent.children.all()
        null=True,
        blank=True,
        verbose_name='Родительская категория',
        help_text='Родительская категория для создания иерархии (null для корневых категорий)'
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата создания',
        help_text='Автоматически устанавливается при создании'
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Дата обновления',
        help_text='Автоматически обновляется при каждом сохранении'
    )
    
    class Meta:
        db_table = 'categories'
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'
        ordering = ['name']
        indexes = [
            models.Index(fields=['parent'], name='idx_categories_parent'),
            models.Index(fields=['slug'], name='idx_categories_slug'),
        ]
    
    def __str__(self):
        return self.name

    from django.utils.text import slugify
    import uuid

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            if not base_slug:
                base_slug = str(uuid.uuid4())[:8]

            slug = base_slug
            counter = 1

            while Category.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1

            self.slug = slug

        super().save(*args, **kwargs)


class Product(models.Model):
    """
    Модель товара в интернет-магазине.
    
    Содержит основную информацию о товаре: название, описание, цену, количество на складе.
    Связана с категорией, характеристиками, изображениями и корзинами/заказами.
    
    Аналогично в Java/Spring:
    @Entity
    @Table(name = "products")
    public class Product {
        @Id
        @GeneratedValue(strategy = GenerationType.IDENTITY)
        private Long id;
        
        @Column(nullable = false)
        private String name;
        
        // ManyToOne: Товар принадлежит одной категории
        @ManyToOne(fetch = FetchType.LAZY)
        @JoinColumn(name = "category_id", nullable = false)
        private Category category;  // Категория товара
        
        // OneToMany: У товара может быть много характеристик
        @OneToMany(mappedBy = "product", cascade = CascadeType.ALL, orphanRemoval = true)
        private List<ProductCharacteristic> characteristics = new ArrayList<>();
        
        // OneToMany: У товара может быть много изображений
        @OneToMany(mappedBy = "product", cascade = CascadeType.ALL, orphanRemoval = true)
        private List<ProductImage> images = new ArrayList<>();
    }
    
    Связи (Relationships):
    - Product -> Category (ManyToOne):
      Товар принадлежит одной категории.
      category_id обязателен (nullable=False).
      При попытке удалить категорию с товарами будет ошибка (RESTRICT).
      Доступ: product.category в Django ORM.
      
    - Category -> Product (OneToMany через related_name='products'):
      В категории может быть много товаров.
      Доступ: category.products.all() в Django ORM.
      
    - Product -> ProductCharacteristic (OneToMany через related_name='characteristics'):
      У товара может быть много характеристик (key-value пары).
      При удалении товара удаляются все его характеристики (CASCADE).
      Доступ: product.characteristics.all() в Django ORM.
      
    - Product -> ProductImage (OneToMany через related_name='images'):
      У товара может быть много изображений.
      При удалении товара удаляются все его изображения (CASCADE).
      Доступ: product.images.all() в Django ORM.
      
    - Product -> CartItem (OneToMany через related_name='cart_items'):
      Товар может быть в разных корзинах пользователей.
      Доступ: product.cart_items.all() в Django ORM.
      
    - Product -> OrderItem (OneToMany через related_name='order_items'):
      Товар может быть в разных заказах.
      При попытке удалить товар, который есть в заказах, будет ошибка (RESTRICT).
      Доступ: product.order_items.all() в Django ORM.
    """
    
    name = models.CharField(
        max_length=300,
        db_index=True,  # Индекс для быстрого поиска по названию
        verbose_name='Название',
        help_text='Название товара'
    )
    slug = models.SlugField(
        max_length=300,
        unique=True,
        db_index=True,  # Индекс для быстрого поиска по slug
        verbose_name='URL slug',
        help_text='Уникальный идентификатор для URL (автоматически генерируется из названия)'
    )
    description = models.TextField(
        verbose_name='Описание',
        help_text='Подробное описание товара'
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        db_index=True,  # Индекс для быстрой сортировки и фильтрации по цене
        validators=[MinValueValidator(0)],
        verbose_name='Цена',
        help_text='Цена товара в рублях (не может быть отрицательной)'
    )
    stock_quantity = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)],
        verbose_name='Количество на складе',
        help_text='Доступное количество товара на складе (не может быть отрицательным)'
    )
    is_active = models.BooleanField(
        default=True,
        db_index=True,  # Индекс для быстрой фильтрации активных товаров
        verbose_name='Активен',
        help_text='Доступен ли товар для покупки (false = скрыт из каталога)'
    )
    
    # ForeignKey к Category (ManyToOne)
    # Product -> Category: Товар принадлежит одной категории
    # RESTRICT: Нельзя удалить категорию, если в ней есть товары
    category = models.ForeignKey(
        Category,
        on_delete=models.RESTRICT,  # Защита от удаления категории с товарами
        related_name='products',     # Обратная связь: category.products.all()
        verbose_name='Категория',
        help_text='Категория, к которой принадлежит товар'
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата создания',
        help_text='Автоматически устанавливается при создании товара'
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Дата обновления',
        help_text='Автоматически обновляется при каждом изменении товара'
    )
    
    class Meta:
        db_table = 'products'
        verbose_name = 'Товар'
        verbose_name_plural = 'Товары'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['category'], name='idx_products_category'),
            models.Index(fields=['price'], name='idx_products_price'),
            models.Index(fields=['is_active'], name='idx_products_active'),
        ]
    
    def __str__(self):
        return self.name

    from django.utils.text import slugify
    import uuid

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            if not base_slug:
                base_slug = str(uuid.uuid4())[:8]

            slug = base_slug
            counter = 1

            while Product.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1

            self.slug = slug

        super().save(*args, **kwargs)


class ProductCharacteristic(models.Model):
    """Модель характеристики товара (key-value)."""
    
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='characteristics', verbose_name='Товар')
    key = models.CharField(max_length=100, db_index=True, verbose_name='Ключ')
    value = models.CharField(max_length=500, verbose_name='Значение')
    
    class Meta:
        db_table = 'product_characteristics'
        verbose_name = 'Характеристика товара'
        verbose_name_plural = 'Характеристики товаров'
        indexes = [
            models.Index(fields=['product'], name='idx_characteristics_product'),
            models.Index(fields=['key'], name='idx_characteristics_key'),
        ]
    
    def __str__(self):
        return f"{self.product.name} - {self.key}: {self.value}"


class ProductImage(models.Model):
    """Модель изображения товара."""
    
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images', verbose_name='Товар')
    image_url = models.URLField(max_length=500, verbose_name='URL изображения')
    is_primary = models.BooleanField(default=False, verbose_name='Основное изображение')
    order = models.IntegerField(default=0, verbose_name='Порядок')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    
    class Meta:
        db_table = 'product_images'
        verbose_name = 'Изображение товара'
        verbose_name_plural = 'Изображения товаров'
        ordering = ['order', 'created_at']
        indexes = [
            models.Index(fields=['product'], name='idx_product_images_product'),
            models.Index(fields=['product', 'is_primary'], name='idx_product_images_primary'),
        ]
    
    def __str__(self):
        return f"{self.product.name} - Image {self.order}"


class ProductView(models.Model):
    """Модель просмотра товара для аналитики и рекомендаций."""
    
    user = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='product_views', null=True, blank=True, verbose_name='Пользователь')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='views', verbose_name='Товар')
    session_id = models.CharField(max_length=255, db_index=True, verbose_name='ID сессии')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name='Дата просмотра')
    
    class Meta:
        db_table = 'product_views'
        verbose_name = 'Просмотр товара'
        verbose_name_plural = 'Просмотры товаров'
        indexes = [
            models.Index(fields=['user'], name='idx_views_user'),
            models.Index(fields=['product'], name='idx_views_product'),
            models.Index(fields=['session_id'], name='idx_views_session'),
            models.Index(fields=['created_at'], name='idx_views_created'),
        ]
    
    def __str__(self):
        user_str = self.user.email if self.user else 'Anonymous'
        return f"{user_str} viewed {self.product.name}"

