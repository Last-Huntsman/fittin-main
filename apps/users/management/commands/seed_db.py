"""
Management command для наполнения базы данных тестовыми данными.

Создает 100 записей с реалистичными данными:
- Пользователи с корзинами
- Категории товаров (иерархические)
- Товары с характеристиками и изображениями
- Заказы (опционально)

Использование:
    python manage.py seed_db

Команда безопасна для повторного запуска (idempotent).
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify
from decimal import Decimal
import random
from typing import List

from apps.users.models import User
from apps.products.models import Category, Product, ProductCharacteristic, ProductImage
from apps.cart.models import Cart, CartItem
from apps.orders.models import Order, OrderItem


class Command(BaseCommand):
    help = 'Наполняет базу данных тестовыми данными (100 записей)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='Очистить существующие данные перед наполнением',
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options['clear']:
            self.stdout.write(self.style.WARNING('Очистка существующих данных...'))
            OrderItem.objects.all().delete()
            Order.objects.all().delete()
            CartItem.objects.all().delete()
            Cart.objects.all().delete()
            ProductImage.objects.all().delete()
            ProductCharacteristic.objects.all().delete()
            Product.objects.all().delete()
            Category.objects.all().delete()
            User.objects.filter(is_superuser=False).delete()

        self.stdout.write(self.style.SUCCESS('Начало наполнения базы данных...'))

        # Создание категорий
        categories = self._create_categories()
        self.stdout.write(self.style.SUCCESS(f'Создано категорий: {len(categories)}'))

        # Создание товаров
        products = self._create_products(categories)
        self.stdout.write(self.style.SUCCESS(f'Создано товаров: {len(products)}'))

        # Создание пользователей
        users = self._create_users()
        self.stdout.write(self.style.SUCCESS(f'Создано пользователей: {len(users)}'))

        # Создание корзин для пользователей
        carts = self._create_carts(users, products)
        self.stdout.write(self.style.SUCCESS(f'Создано корзин: {len(carts)}'))

        # Создание заказов (опционально)
        orders = self._create_orders(users, products)
        self.stdout.write(self.style.SUCCESS(f'Создано заказов: {len(orders)}'))

        self.stdout.write(self.style.SUCCESS('База данных успешно наполнена!'))

    def _create_categories(self) -> List[Category]:
        """Создает иерархические категории товаров."""
        categories_data = [
            {
                'name': 'Шубы',
                'description': 'Премиальные шубы из натурального меха',
                'children': [
                    {'name': 'Длинные шубы', 'description': 'Шубы длиной до пола'},
                    {'name': 'Средние шубы', 'description': 'Шубы до колена'},
                    {'name': 'Короткие шубы', 'description': 'Куртки из меха'},
                ]
            },
            {
                'name': 'Жакеты',
                'description': 'Стильные меховые жакеты',
                'children': [
                    {'name': 'Классические жакеты', 'description': 'Классические модели'},
                    {'name': 'Спортивные жакеты', 'description': 'Спортивный стиль'},
                ]
            },
            {
                'name': 'Жилеты',
                'description': 'Меховые жилеты и безрукавки',
                'children': []
            },
            {
                'name': 'Аксессуары',
                'description': 'Меховые аксессуары и дополнения',
                'children': [
                    {'name': 'Шапки', 'description': 'Меховые шапки'},
                    {'name': 'Перчатки', 'description': 'Меховые перчатки'},
                ]
            },
        ]

        categories = []
        for parent_data in categories_data:
            parent = Category.objects.create(
                name=parent_data['name'],
                slug=slugify(parent_data['name']),
                description=parent_data['description']
            )
            categories.append(parent)

            for child_data in parent_data['children']:
                child = Category.objects.create(
                    name=child_data['name'],
                    slug=slugify(child_data['name']),
                    description=child_data['description'],
                    parent=parent
                )
                categories.append(child)

        return categories

    def _create_products(self, categories: List[Category]) -> List[Product]:
        """Создает товары с характеристиками и изображениями."""
        fur_types = ['Норка', 'Песец', 'Лисица', 'Каракуль', 'Енот', 'Кролик']
        colors = ['Черный', 'Белый', 'Коричневый', 'Серый', 'Бежевый', 'Цветной']
        sizes = ['42-44', '44-46', '46-48', '48-50', '50-52']
        models = ['Классика', 'Премиум', 'Эксклюзив', 'Люкс']

        products = []
        for i in range(100):
            category = random.choice(categories)
            fur_type = random.choice(fur_types)
            color = random.choice(colors)
            model = random.choice(models)

            product_name = f'{fur_type} {color.lower()}, модель "{model}"'
            product = Product.objects.create(
                name=product_name,
                slug=f'{slugify(product_name)}-{i+1}',
                description=f'Премиальная шуба из натурального меха {fur_type.lower()}. '
                           f'Цвет: {color.lower()}. Эксклюзивная модель в коллекции.',
                price=Decimal(str(random.randint(50000, 500000))),
                stock_quantity=random.randint(0, 20),
                is_active=random.choice([True, True, True, False]),  # 75% активных
                category=category
            )

            # Характеристики
            ProductCharacteristic.objects.create(
                product=product,
                key='Тип меха',
                value=fur_type
            )
            ProductCharacteristic.objects.create(
                product=product,
                key='Цвет',
                value=color
            )
            ProductCharacteristic.objects.create(
                product=product,
                key='Размер',
                value=random.choice(sizes)
            )
            ProductCharacteristic.objects.create(
                product=product,
                key='Модель',
                value=model
            )
            ProductCharacteristic.objects.create(
                product=product,
                key='Длина',
                value=f'{random.randint(80, 120)} см'
            )

            # Изображения (мок-URL)
            ProductImage.objects.create(
                product=product,
                image_url=f'https://example.com/images/product-{product.id}-1.jpg',
                is_primary=True,
                order=0
            )
            if random.choice([True, False]):
                ProductImage.objects.create(
                    product=product,
                    image_url=f'https://example.com/images/product-{product.id}-2.jpg',
                    is_primary=False,
                    order=1
                )

            products.append(product)

        return products

    def _create_users(self) -> List[User]:
        """Создает пользователей с реалистичными данными."""
        first_names = ['Анна', 'Мария', 'Елена', 'Ольга', 'Татьяна', 'Наталья',
                       'Иван', 'Александр', 'Дмитрий', 'Сергей', 'Андрей', 'Михаил']
        last_names = ['Иванова', 'Петрова', 'Сидорова', 'Смирнова', 'Кузнецова', 'Попова',
                      'Иванов', 'Петров', 'Сидоров', 'Смирнов', 'Кузнецов', 'Попов']

        users = []
        for i in range(20):  # 20 пользователей
            first_name = random.choice(first_names)
            last_name = random.choice(last_names)
            email = f'{slugify(first_name)}.{slugify(last_name)}{i}@example.com'

            user = User.objects.create_user(
                username=f'user_{i+1}',
                email=email,
                password='password123',
                first_name=first_name,
                last_name=last_name,
                phone=f'+7{random.randint(9000000000, 9999999999)}',
                is_active=True
            )
            users.append(user)

        return users

    def _create_carts(self, users: List[User], products: List[Product]) -> List[Cart]:
        """Создает корзины для пользователей с товарами."""
        carts = []
        for user in users[:15]:  # Корзины для 15 пользователей
            cart, created = Cart.objects.get_or_create(user=user)
            carts.append(cart)

            # Добавляем товары в корзину
            num_items = random.randint(0, 5)
            selected_products = random.sample(products, min(num_items, len(products)))

            for product in selected_products:
                if product.stock_quantity > 0:
                    CartItem.objects.create(
                        cart=cart,
                        product=product,
                        quantity=random.randint(1, min(3, product.stock_quantity))
                    )

        return carts

    def _create_orders(self, users: List[User], products: List[Product]) -> List[Order]:
        """Создает заказы для пользователей."""
        cities = ['Москва', 'Санкт-Петербург', 'Екатеринбург', 'Новосибирск', 'Казань']
        streets = ['ул. Ленина', 'пр. Мира', 'ул. Пушкина', 'пр. Победы', 'ул. Гагарина']

        orders = []
        for user in users[:10]:  # Заказы для 10 пользователей
            num_items = random.randint(1, 4)
            selected_products = random.sample([p for p in products if p.stock_quantity > 0],
                                             min(num_items, len([p for p in products if p.stock_quantity > 0])))

            total_amount = Decimal('0')
            order_items_data = []

            for product in selected_products:
                quantity = random.randint(1, min(2, product.stock_quantity))
                price_at_purchase = product.price
                total_amount += price_at_purchase * quantity
                order_items_data.append({
                    'product': product,
                    'quantity': quantity,
                    'price': price_at_purchase
                })

            if order_items_data:
                city = random.choice(cities)
                street = random.choice(streets)
                house = random.randint(1, 100)

                order = Order.objects.create(
                    user=user,
                    total_amount=total_amount,
                    delivery_address=f'{street}, д. {house}, кв. {random.randint(1, 150)}',
                    delivery_city=city,
                    delivery_postal_code=f'{random.randint(100000, 999999)}',
                    delivery_country='Russia',
                    contact_phone=user.phone or f'+7{random.randint(9000000000, 9999999999)}',
                    contact_email=user.email,
                    customer_notes=random.choice(['', '', 'Пожалуйста, позвоните перед доставкой', ''])
                )

                for item_data in order_items_data:
                    OrderItem.objects.create(
                        order=order,
                        product=item_data['product'],
                        quantity=item_data['quantity'],
                        price_at_purchase=item_data['price']
                    )

                orders.append(order)

        return orders

