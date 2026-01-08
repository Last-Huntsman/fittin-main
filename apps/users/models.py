"""
Модели пользователей.

Этот файл содержит модель User, которая расширяет AbstractUser Django.

Связи (Relationships):
- User -> Cart (OneToOne): У каждого пользователя одна корзина
- User -> Order (OneToMany): У пользователя может быть много заказов
"""

from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    """
    Модель пользователя интернет-магазина.
    
    Расширяет стандартную модель Django AbstractUser для добавления
    дополнительных полей, необходимых для интернет-магазина.
    
    Аналогично в Java/Spring:
    @Entity
    @Table(name = "users")
    public class User extends AbstractUser {
        @Id
        @GeneratedValue(strategy = GenerationType.IDENTITY)
        private Long id;
        
        @Column(unique = true, nullable = false)
        private String email;  // Email как основной идентификатор
        
        @Column(nullable = false)
        private String password;  // Хешированный пароль
        
        // OneToOne: У каждого пользователя одна корзина
        @OneToOne(mappedBy = "user", cascade = CascadeType.ALL, orphanRemoval = true)
        private Cart cart;  // Корзина пользователя
        
        // OneToMany: У пользователя может быть много заказов
        @OneToMany(mappedBy = "user")
        private List<Order> orders = new ArrayList<>();  // Заказы пользователя
    }
    
    Связи (Relationships):
    - User -> Cart (OneToOne через related_name='cart'):
      У каждого пользователя одна корзина.
      Корзина создается автоматически при первом добавлении товара (ленивая инициализация).
      При удалении пользователя удаляется его корзина (CASCADE).
      Доступ: user.cart в Django ORM (может быть None, если корзина еще не создана).
      
    - User -> Order (OneToMany через related_name='orders'):
      У пользователя может быть много заказов.
      RESTRICT: Нельзя удалить пользователя, если у него есть заказы (защита истории).
      Доступ: user.orders.all() в Django ORM.
      
    - User -> ProductView (OneToMany через related_name='product_views'):
      У пользователя может быть много просмотров товаров (для аналитики).
      Доступ: user.product_views.all() в Django ORM.
      
    - User -> RecommendationLog (OneToMany через related_name='recommendation_logs'):
      У пользователя может быть много логов рекомендаций (для аналитики).
      Доступ: user.recommendation_logs.all() в Django ORM.
    
    Базовые поля из AbstractUser:
    - username: Имя пользователя (опционально, можно использовать email)
    - email: Email пользователя (используется для входа)
    - password: Хешированный пароль
    - first_name, last_name: Имя и фамилия
    - is_active: Активен ли пользователь
    - is_staff: Является ли администратором
    - is_superuser: Является ли суперпользователем
    - date_joined: Дата регистрации
    - last_login: Дата последнего входа
    """
    
    # Базовые поля уже есть в AbstractUser:
    # username, email, password, first_name, last_name, is_active, is_staff, is_superuser
    
    # Дополнительные поля
    phone = models.CharField(
        max_length=20,
        blank=True,
        null=True,
        verbose_name='Телефон',
        help_text='Номер телефона пользователя'
    )
    
    # OAuth поля для интеграции с внешними провайдерами
    oauth_provider = models.CharField(
        max_length=50,
        blank=True,
        null=True,
        verbose_name='OAuth провайдер',
        help_text='Провайдер OAuth (vk, yandex и т.д.)'
    )
    oauth_id = models.CharField(
        max_length=255,
        blank=True,
        null=True,
        verbose_name='OAuth ID',
        help_text='Идентификатор пользователя в OAuth провайдере'
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата создания',
        help_text='Когда был создан пользователь'
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Дата обновления',
        help_text='Когда был последний раз обновлен пользователь'
    )
    last_login = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name='Последний вход',
        help_text='Когда пользователь последний раз входил в систему'
    )
    
    class Meta:
        db_table = 'users'
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'
        indexes = [
            models.Index(fields=['email'], name='idx_users_email'),
            models.Index(fields=['oauth_provider', 'oauth_id'], name='idx_users_oauth'),
        ]
    
    def __str__(self):
        """Строковое представление пользователя."""
        return self.email or self.username

