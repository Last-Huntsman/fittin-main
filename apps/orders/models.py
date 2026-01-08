"""
Модели заказов.

Этот файл содержит модели:
- Order: Заказ пользователя
- OrderItem: Товар в заказе
- RecommendationLog: Лог рекомендаций для аналитики

Связи (Relationships):
- User -> Order (OneToMany): У пользователя может быть много заказов
- Order -> User (ManyToOne): Заказ принадлежит одному пользователю
- Order -> OrderItem (OneToMany): В заказе может быть много товаров
- OrderItem -> Order (ManyToOne): Товар в заказе принадлежит одному заказу
- OrderItem -> Product (ManyToOne): Товар в заказе ссылается на один товар
"""

from django.db import models
from django.core.validators import MinValueValidator
from decimal import Decimal
import uuid


class OrderStatus(models.TextChoices):
    """Статусы заказа."""
    PENDING = 'pending', 'Ожидает обработки'
    PROCESSING = 'processing', 'В обработке'
    PAID = 'paid', 'Оплачен'
    SHIPPED = 'shipped', 'Отправлен'
    DELIVERED = 'delivered', 'Доставлен'
    CANCELLED = 'cancelled', 'Отменен'


class PaymentStatus(models.TextChoices):
    """Статусы платежа."""
    PENDING = 'pending', 'Ожидает оплаты'
    SUCCEEDED = 'succeeded', 'Оплачен'
    FAILED = 'failed', 'Ошибка оплаты'
    CANCELLED = 'cancelled', 'Отменен'


class Order(models.Model):
    """
    Модель заказа пользователя.
    
    Содержит информацию о заказе: товары, адрес доставки, статус, платежную информацию.
    Заказ создается из корзины пользователя и автоматически очищает корзину.
    
    Аналогично в Java/Spring:
    @Entity
    @Table(name = "orders")
    public class Order {
        @Id
        @GeneratedValue(strategy = GenerationType.IDENTITY)
        private Long id;
        
        @Column(unique = true, nullable = false)
        private String orderNumber;  // Уникальный номер заказа
        
        // ManyToOne: Заказ принадлежит одному пользователю
        @ManyToOne(fetch = FetchType.LAZY)
        @JoinColumn(name = "user_id", nullable = false)
        private User user;  // Пользователь, сделавший заказ
        
        // OneToMany: В заказе может быть много товаров
        @OneToMany(mappedBy = "order", cascade = CascadeType.ALL, orphanRemoval = true)
        private List<OrderItem> items = new ArrayList<>();  // Товары в заказе
        
        @Enumerated(EnumType.STRING)
        private OrderStatus status;  // Статус заказа (PENDING, PROCESSING, PAID, etc.)
        
        @Enumerated(EnumType.STRING)
        private PaymentStatus paymentStatus;  // Статус платежа (PENDING, SUCCEEDED, etc.)
    }
    
    Связи (Relationships):
    - Order -> User (ManyToOne):
      Заказ принадлежит одному пользователю.
      user_id обязателен (nullable=False).
      RESTRICT: Нельзя удалить пользователя, если у него есть заказы (защита данных).
      Доступ: order.user в Django ORM.
      
    - User -> Order (OneToMany через related_name='orders'):
      У пользователя может быть много заказов.
      Доступ: user.orders.all() в Django ORM.
      
    - Order -> OrderItem (OneToMany через related_name='items'):
      В заказе может быть много товаров.
      При удалении заказа удаляются все товары в нем (CASCADE).
      Доступ: order.items.all() в Django ORM.
    """
    
    order_number = models.CharField(
        max_length=50,
        unique=True,
        db_index=True,  # Индекс для быстрого поиска по номеру заказа
        verbose_name='Номер заказа',
        help_text='Уникальный номер заказа (генерируется автоматически при создании)'
    )
    
    # ForeignKey к User (ManyToOne)
    # Order -> User: Заказ принадлежит одному пользователю
    # RESTRICT: Нельзя удалить пользователя, если у него есть заказы
    user = models.ForeignKey(
        'users.User',
        on_delete=models.RESTRICT,  # Защита от удаления пользователя с заказами
        related_name='orders',      # Обратная связь: user.orders.all()
        verbose_name='Пользователь',
        help_text='Пользователь, сделавший заказ'
    )
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)], verbose_name='Общая сумма')
    status = models.CharField(max_length=20, choices=OrderStatus.choices, default=OrderStatus.PENDING, db_index=True, verbose_name='Статус заказа')
    delivery_address = models.TextField(verbose_name='Адрес доставки')
    delivery_city = models.CharField(max_length=100, verbose_name='Город доставки')
    delivery_postal_code = models.CharField(max_length=20, verbose_name='Почтовый индекс')
    delivery_country = models.CharField(max_length=100, default='Russia', verbose_name='Страна доставки')
    contact_phone = models.CharField(max_length=20, verbose_name='Контактный телефон')
    contact_email = models.EmailField(verbose_name='Контактный email')
    payment_status = models.CharField(max_length=20, choices=PaymentStatus.choices, default=PaymentStatus.PENDING, verbose_name='Статус платежа')
    payment_id = models.CharField(max_length=255, blank=True, null=True, verbose_name='ID платежа')
    payment_url = models.URLField(max_length=500, blank=True, null=True, verbose_name='URL платежа')
    customer_notes = models.TextField(blank=True, null=True, verbose_name='Примечания клиента')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')
    paid_at = models.DateTimeField(null=True, blank=True, verbose_name='Дата оплаты')
    
    class Meta:
        db_table = 'orders'
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user'], name='idx_orders_user'),
            models.Index(fields=['status'], name='idx_orders_status'),
            models.Index(fields=['created_at'], name='idx_orders_created'),
        ]
    
    def __str__(self):
        return f"Order {self.order_number} by {self.user.email}"
    
    def save(self, *args, **kwargs):
        """Автоматическая генерация номера заказа при создании."""
        if not self.order_number:
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            unique_id = str(uuid.uuid4())[:8].upper()
            self.order_number = f"ORD-{timestamp}-{unique_id}"
        super().save(*args, **kwargs)


class OrderItem(models.Model):
    """
    Модель товара в заказе.
    
    Сохраняет информацию о товаре на момент покупки: цену (price_at_purchase) и количество.
    Это важно для истории заказов - даже если цена товара изменится, в заказе останется
    цена, по которой товар был куплен.
    
    Аналогично в Java/Spring:
    @Entity
    @Table(name = "order_items")
    public class OrderItem {
        @Id
        @GeneratedValue(strategy = GenerationType.IDENTITY)
        private Long id;
        
        // ManyToOne: Товар в заказе принадлежит одному заказу
        @ManyToOne(fetch = FetchType.LAZY)
        @JoinColumn(name = "order_id", nullable = false)
        private Order order;  // Заказ, к которому относится товар
        
        // ManyToOne: Товар в заказе ссылается на один товар
        @ManyToOne(fetch = FetchType.LAZY)
        @JoinColumn(name = "product_id", nullable = false)
        private Product product;  // Товар
        
        @Column(nullable = false)
        private Integer quantity;  // Количество товара
        
        // Сохранение цены на момент покупки (историческая цена)
        @Column(nullable = false, precision = 10, scale = 2)
        private BigDecimal priceAtPurchase;  // Цена на момент покупки
    }
    
    Связи (Relationships):
    - OrderItem -> Order (ManyToOne):
      Товар в заказе принадлежит одному заказу.
      order_id обязателен (nullable=False).
      При удалении заказа удаляются все товары в нем (CASCADE).
      Доступ: order_item.order в Django ORM.
      
    - Order -> OrderItem (OneToMany через related_name='items'):
      В заказе может быть много товаров.
      Доступ: order.items.all() в Django ORM.
      
    - OrderItem -> Product (ManyToOne):
      Товар в заказе ссылается на один товар из каталога.
      product_id обязателен (nullable=False).
      RESTRICT: Нельзя удалить товар, который есть в заказах (защита истории).
      Доступ: order_item.product в Django ORM.
      
    - Product -> OrderItem (OneToMany через related_name='order_items'):
      Товар может быть в разных заказах.
      Доступ: product.order_items.all() в Django ORM.
      
    Важно:
    - price_at_purchase сохраняет цену товара на момент покупки.
      Это позволяет сохранить историческую цену, даже если цена товара изменится.
    - При создании заказа цена копируется из product.price в price_at_purchase.
    """
    
    # ForeignKey к Order (ManyToOne)
    # OrderItem -> Order: Товар в заказе принадлежит одному заказу
    # CASCADE: При удалении заказа удаляются все товары в нем
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,  # При удалении заказа удаляются все товары
        related_name='items',      # Обратная связь: order.items.all()
        verbose_name='Заказ',
        help_text='Заказ, к которому относится товар'
    )
    
    # ForeignKey к Product (ManyToOne)
    # OrderItem -> Product: Товар в заказе ссылается на один товар
    # RESTRICT: Нельзя удалить товар, который есть в заказах (защита истории)
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.RESTRICT,    # Защита от удаления товара с историей заказов
        related_name='order_items',   # Обратная связь: product.order_items.all()
        verbose_name='Товар',
        help_text='Товар в заказе'
    )
    
    quantity = models.IntegerField(validators=[MinValueValidator(1)], verbose_name='Количество')
    price_at_purchase = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)], verbose_name='Цена на момент покупки')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    
    class Meta:
        db_table = 'order_items'
        verbose_name = 'Товар в заказе'
        verbose_name_plural = 'Товары в заказах'
        indexes = [
            models.Index(fields=['order'], name='idx_order_items_order'),
            models.Index(fields=['product'], name='idx_order_items_product'),
        ]
    
    def __str__(self):
        return f"{self.product.name} x {self.quantity} in Order {self.order.order_number}"
    
    @property
    def subtotal(self):
        """Вычисляет стоимость товара (цена * количество)."""
        return self.price_at_purchase * self.quantity


class RecommendationLog(models.Model):
    """
    Модель лога рекомендаций для аналитики эффективности рекомендаций.
    
    Используется для отслеживания:
    - Какие рекомендации были показаны пользователю
    - Были ли рекомендации кликнуты
    - Привели ли рекомендации к покупке
    """
    
    user = models.ForeignKey('users.User', on_delete=models.CASCADE, related_name='recommendation_logs', verbose_name='Пользователь')
    product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='recommendation_logs', verbose_name='Исходный товар')
    recommended_product = models.ForeignKey('products.Product', on_delete=models.CASCADE, related_name='recommended_logs', verbose_name='Рекомендованный товар')
    strategy = models.CharField(max_length=50, verbose_name='Стратегия')
    score = models.FloatField(null=True, blank=True, verbose_name='Оценка')
    was_clicked = models.BooleanField(default=False, verbose_name='Был клик')
    was_purchased = models.BooleanField(default=False, verbose_name='Была покупка')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    
    class Meta:
        db_table = 'recommendation_logs'
        verbose_name = 'Лог рекомендации'
        verbose_name_plural = 'Логи рекомендаций'
        indexes = [
            models.Index(fields=['user'], name='idx_rec_logs_user'),
            models.Index(fields=['product'], name='idx_rec_logs_product'),
        ]
    
    def __str__(self):
        return f"Recommendation: {self.product.name} -> {self.recommended_product.name} for {self.user.email}"

