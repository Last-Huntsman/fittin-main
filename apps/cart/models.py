"""
Модели корзины покупок.

Этот файл содержит модели:
- Cart: Корзина пользователя
- CartItem: Товар в корзине

Связи (Relationships):
- User -> Cart (OneToOne): У каждого пользователя одна корзина
- Cart -> User (ManyToOne): Корзина принадлежит одному пользователю
- Cart -> CartItem (OneToMany): В корзине может быть много товаров
- CartItem -> Cart (ManyToOne): Товар в корзине принадлежит одной корзине
- CartItem -> Product (ManyToOne): Товар в корзине ссылается на один товар
"""

from django.db import models
from django.core.validators import MinValueValidator


class Cart(models.Model):
    """
    Модель корзины покупок.
    
    Каждый пользователь имеет ровно одну корзину (OneToOne связь с User).
    Корзина создается автоматически при первом добавлении товара.
    
    Пример структуры модели:
    @Entity
    @Table(name = "carts")
    public class Cart {
        @Id
        @GeneratedValue(strategy = GenerationType.IDENTITY)
        private Long id;
        
        // OneToOne: У каждого пользователя одна корзина
        @OneToOne(fetch = FetchType.LAZY)
        @JoinColumn(name = "user_id", unique = true, nullable = false)
        private User user;  // Владелец корзины
        
        // OneToMany: В корзине может быть много товаров
        @OneToMany(mappedBy = "cart", cascade = CascadeType.ALL, orphanRemoval = true)
        private List<CartItem> items = new ArrayList<>();  // Товары в корзине
    }
    
    Связи (Relationships):
    - Cart -> User (OneToOne):
      Корзина принадлежит одному пользователю.
      user_id уникален (unique=True), что гарантирует одну корзину на пользователя.
      При удалении пользователя удаляется его корзина (CASCADE).
      Доступ: cart.user в Django ORM.
      
    - User -> Cart (OneToOne через related_name='cart'):
      У пользователя одна корзина.
      Доступ: user.cart в Django ORM (может быть None, если корзина еще не создана).
      
    - Cart -> CartItem (OneToMany через related_name='items'):
      В корзине может быть много товаров.
      При удалении корзины удаляются все товары в ней (CASCADE).
      Доступ: cart.items.all() в Django ORM.
    """
    
    # OneToOne связь с User
    # Cart -> User: Корзина принадлежит одному пользователю
    # unique=True гарантирует, что у каждого пользователя только одна корзина
    # CASCADE: При удалении пользователя удаляется его корзина
    user = models.OneToOneField(
        'users.User',
        on_delete=models.CASCADE,  # При удалении пользователя удаляется корзина
        related_name='cart',       # Обратная связь: user.cart
        verbose_name='Пользователь',
        help_text='Владелец корзины (у каждого пользователя одна корзина)'
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')
    
    class Meta:
        db_table = 'carts'
        verbose_name = 'Корзина'
        verbose_name_plural = 'Корзины'
        indexes = [
            models.Index(fields=['user'], name='idx_carts_user'),
        ]
    
    def __str__(self):
        return f"Cart of {self.user.email}"
    
    @property
    def total(self):
        """Вычисляет общую стоимость корзины."""
        return sum(item.subtotal for item in self.items.all())
    
    @property
    def items_count(self):
        """Возвращает количество товаров в корзине."""
        return self.items.count()


class CartItem(models.Model):
    """
    Модель товара в корзине.
    
    Представляет товар, добавленный в корзину пользователя с указанием количества.
    Один товар может быть в корзине только один раз (unique constraint на cart+product).
    
    Аналогично в Java/Spring:
    @Entity
    @Table(name = "cart_items",
           uniqueConstraints = @UniqueConstraint(columnNames = {"cart_id", "product_id"}))
    public class CartItem {
        @Id
        @GeneratedValue(strategy = GenerationType.IDENTITY)
        private Long id;
        
        // ManyToOne: Товар в корзине принадлежит одной корзине
        @ManyToOne(fetch = FetchType.LAZY)
        @JoinColumn(name = "cart_id", nullable = false)
        private Cart cart;  // Корзина, к которой относится товар
        
        // ManyToOne: Товар в корзине ссылается на один товар
        @ManyToOne(fetch = FetchType.LAZY)
        @JoinColumn(name = "product_id", nullable = false)
        private Product product;  // Товар
        
        @Column(nullable = false)
        private Integer quantity;  // Количество товара
    }
    
    Связи (Relationships):
    - CartItem -> Cart (ManyToOne):
      Товар в корзине принадлежит одной корзине.
      cart_id обязателен (nullable=False).
      При удалении корзины удаляются все товары в ней (CASCADE).
      Доступ: cart_item.cart в Django ORM.
      
    - Cart -> CartItem (OneToMany через related_name='items'):
      В корзине может быть много товаров.
      Доступ: cart.items.all() в Django ORM.
      
    - CartItem -> Product (ManyToOne):
      Товар в корзине ссылается на один товар из каталога.
      product_id обязателен (nullable=False).
      При удалении товара из каталога он удаляется из всех корзин (CASCADE).
      Доступ: cart_item.product в Django ORM.
      
    - Product -> CartItem (OneToMany через related_name='cart_items'):
      Товар может быть в разных корзинах пользователей.
      Доступ: product.cart_items.all() в Django ORM.
      
    Ограничения:
    - unique_together = ['cart', 'product']: Один товар может быть в корзине только один раз.
      Если пользователь добавляет тот же товар снова, обновляется количество, а не создается новая запись.
    """
    
    # ForeignKey к Cart (ManyToOne)
    # CartItem -> Cart: Товар в корзине принадлежит одной корзине
    # CASCADE: При удалении корзины удаляются все товары в ней
    cart = models.ForeignKey(
        Cart,
        on_delete=models.CASCADE,  # При удалении корзины удаляются все товары
        related_name='items',      # Обратная связь: cart.items.all()
        verbose_name='Корзина',
        help_text='Корзина, к которой относится товар'
    )
    
    # ForeignKey к Product (ManyToOne)
    # CartItem -> Product: Товар в корзине ссылается на один товар
    # CASCADE: При удалении товара он удаляется из всех корзин
    product = models.ForeignKey(
        'products.Product',
        on_delete=models.CASCADE,      # При удалении товара он удаляется из корзин
        related_name='cart_items',      # Обратная связь: product.cart_items.all()
        verbose_name='Товар',
        help_text='Товар в корзине'
    )
    
    quantity = models.IntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        verbose_name='Количество',
        help_text='Количество товара в корзине'
    )
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата добавления')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')
    
    class Meta:
        db_table = 'cart_items'
        verbose_name = 'Товар в корзине'
        verbose_name_plural = 'Товары в корзине'
        unique_together = [['cart', 'product']]
        indexes = [
            models.Index(fields=['cart'], name='idx_cart_items_cart'),
            models.Index(fields=['product'], name='idx_cart_items_product'),
        ]
    
    def __str__(self):
        return f"{self.product.name} x {self.quantity} in {self.cart.user.email}'s cart"
    
    @property
    def subtotal(self):
        """Вычисляет стоимость товара (цена * количество)."""
        return self.product.price * self.quantity

