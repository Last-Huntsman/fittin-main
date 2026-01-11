# 🛍️ Интернет-магазин "Меха и шубы" - Production README

Интернет-магазин премиальных меховых изделий на Django + Django REST Framework.

## 📋 Оглавление

- [Описание проекта](#описание-проекта)
- [Архитектура](#архитектура)
- [Технологический стек](#технологический-стек)
- [Быстрый старт с Docker](#быстрый-старт-с-docker)
- [Локальная разработка](#локальная-разработка)
- [Тестирование](#тестирование)
- [Наполнение базы данных](#наполнение-базы-данных)
- [Конфигурация](#конфигурация)
- [API документация](#api-документация)

---

## 📖 Описание проекта

Интернет-магазин премиальных меховых изделий с REST API на Django REST Framework.

**Основной функционал:**
- Аутентификация и регистрация пользователей (JWT)
- Каталог товаров с категориями
- Корзина покупок
- Оформление заказов
- Интеграции: OAuth (Yandex), LLM (GigaChat), Email (SMTP)
- Фоновые задачи через Celery

---

## 🏗️ Архитектура

Проект следует принципам чистой архитектуры с четким разделением слоев:

```
.
├── config/                 # Конфигурация Django проекта
│   ├── settings.py        # Настройки проекта
│   ├── urls.py            # Корневые URL маршруты
│   ├── wsgi.py            # WSGI конфигурация для production
│   └── celery.py          # Конфигурация Celery
├── apps/                  # Django приложения
│   ├── users/             # Пользователи и аутентификация
│   ├── products/          # Товары и категории
│   ├── cart/              # Корзина покупок
│   ├── orders/            # Заказы
│   └── integrations/      # Интеграции (LLM, SMTP, OAuth)
├── tests/                 # Тесты
│   ├── unit/              # Unit-тесты
│   ├── integration/       # Интеграционные тесты
│   └── services/          # Тесты сервисов
├── manage.py              # Django management script
├── requirements.txt       # Зависимости Python
├── Dockerfile             # Production Dockerfile
└── docker-compose.yml     # Docker Compose конфигурация
```

### Слои архитектуры:

1. **Models** (apps/*/models.py) - Структура данных и связи между таблицами
2. **Serializers** (apps/*/serializers.py) - Валидация и преобразование данных
3. **Services** (apps/*/services.py) - Бизнес-логика
4. **Views** (apps/*/views.py) - Обработка HTTP запросов

---

## 🛠️ Технологический стек

- **Backend**: Django 4.2+, Django REST Framework
- **База данных**: PostgreSQL 15
- **Кеш/Broker**: Redis 7
- **Фоновые задачи**: Celery 5
- **Аутентификация**: JWT (djangorestframework-simplejwt)
- **API документация**: drf-spectacular (Swagger/OpenAPI)
- **Production сервер**: Gunicorn
- **Контейнеризация**: Docker, Docker Compose

---

## 🚀 Быстрый старт с Docker

Самый простой способ запустить проект - использовать Docker Compose.

### Предварительные требования

- Docker 20.10+
- Docker Compose 2.0+

### Шаг 1: Клонирование репозитория

```bash
git clone <repository-url>
cd fittin-main
```

### Шаг 2: Создание .env файла

Скопируйте `.env.example` в `.env` и заполните значения:

```bash
cp .env.example .env
```

Отредактируйте `.env` файл и укажите:
- `SECRET_KEY` - секретный ключ Django (обязательно!)
- `POSTGRES_PASSWORD` - пароль для PostgreSQL
- Другие настройки при необходимости

### Шаг 3: Запуск проекта

```bash
docker-compose up --build
```

Эта команда:
- Соберет Docker образы
- Запустит PostgreSQL, Redis, Django API, Celery Worker и Celery Beat
- Применит миграции базы данных
- Соберет статические файлы

### Шаг 4: Создание суперпользователя

В отдельном терминале выполните:

```bash
docker-compose exec api python manage.py createsuperuser
```

Следуйте инструкциям для создания администратора.

### Шаг 5: Доступ к приложению

- **API**: http://localhost:8000
- **API Документация (Swagger)**: http://localhost:8000/api/docs/
- **Admin панель**: http://localhost:8000/admin/

### Остановка проекта

```bash
docker-compose down
```

Для полной очистки (включая volumes):

```bash
docker-compose down -v
```

---

## 💻 Локальная разработка

Если вы хотите разрабатывать проект локально без Docker.

### Предварительные требования

- Python 3.11+
- PostgreSQL 15+
- Redis 7+

### Шаг 1: Создание виртуального окружения

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# или
venv\Scripts\activate  # Windows
```

### Шаг 2: Установка зависимостей

```bash
pip install -r requirements.txt
```

### Шаг 3: Настройка базы данных

Создайте базу данных PostgreSQL:

```bash
createdb fur_shop_db
```

Создайте `.env` файл (см. выше).

### Шаг 4: Применение миграций

```bash
python manage.py migrate
```

### Шаг 5: Создание суперпользователя

```bash
python manage.py createsuperuser
```

### Шаг 6: Сбор статических файлов

```bash
python manage.py collectstatic --noinput
```

### Шаг 7: Запуск сервера разработки

```bash
python manage.py runserver
```

### Шаг 8: Запуск Celery Worker

В отдельном терминале:

```bash
celery -A config worker --loglevel=info
```

### Шаг 9: Запуск Celery Beat (опционально)

В отдельном терминале:

```bash
celery -A config beat --loglevel=info
```

---

## 🧪 Тестирование

Проект использует стандартный Django test framework (unittest).

### Запуск всех тестов

```bash
python manage.py test
```

### Запуск тестов конкретного приложения

```bash
python manage.py test apps.users
python manage.py test apps.products
python manage.py test apps.cart
python manage.py test apps.orders
```

### Запуск конкретного теста

```bash
python manage.py test tests.unit.test_models.TestUserModel
```

### Структура тестов

```
tests/
├── unit/              # Unit-тесты (модели, сервисы)
├── integration/       # Интеграционные тесты
└── services/          # Тесты бизнес-логики
```

**Важно**: Тесты используют отдельную тестовую базу данных. Настройки автоматически переключаются при запуске тестов.

---

## 📊 Наполнение базы данных

Для наполнения базы данных тестовыми данными используйте management команду:

```bash
python manage.py seed_db
```

Или через Docker:

```bash
docker-compose exec api python manage.py seed_db
```

Команда создает:
- **20 пользователей** с реалистичными данными
- **Категории товаров** (иерархические)
- **100 товаров** с характеристиками и изображениями
- **Корзины** для пользователей
- **Заказы** (опционально)

Команда безопасна для повторного запуска (idempotent). Для очистки перед наполнением:

```bash
python manage.py seed_db --clear
```

---

## ⚙️ Конфигурация

Все настройки проекта хранятся в переменных окружения (`.env` файл).

### Обязательные переменные

- `SECRET_KEY` - Секретный ключ Django (обязательно для production!)
- `POSTGRES_USER` - Пользователь PostgreSQL
- `POSTGRES_PASSWORD` - Пароль PostgreSQL
- `POSTGRES_DB` - Имя базы данных
- `REDIS_URL` - URL для подключения к Redis

### Опциональные переменные

См. `.env.example` для полного списка доступных переменных.

**Важно**: Никогда не коммитьте `.env` файл в репозиторий! Используйте `.env.example` как шаблон.

---

## 📚 API документация

После запуска проекта доступна интерактивная документация API:

- **Swagger UI**: http://localhost:8000/api/docs/
- **ReDoc**: http://localhost:8000/api/redoc/
- **OpenAPI Schema**: http://localhost:8000/api/schema/

### Основные эндпоинты

- `POST /api/auth/register/` - Регистрация пользователя
- `POST /api/auth/login/` - Вход пользователя
- `GET /api/products/` - Список товаров
- `GET /api/categories/` - Список категорий
- `GET /api/cart/` - Корзина пользователя
- `POST /api/cart/items/` - Добавить товар в корзину
- `POST /api/orders/` - Создать заказ

Полный список эндпоинтов доступен в Swagger UI.

---

## 🔧 Полезные команды

### Django Management команды

```bash
# Применение миграций
python manage.py migrate

# Создание миграций
python manage.py makemigrations

# Создание суперпользователя
python manage.py createsuperuser

# Наполнение БД тестовыми данными
python manage.py seed_db

# Сбор статических файлов
python manage.py collectstatic

# Django shell
python manage.py shell
```

### Docker команды

```bash
# Просмотр логов
docker-compose logs -f api

# Выполнение команды в контейнере
docker-compose exec api python manage.py <command>

# Перезапуск сервиса
docker-compose restart api

# Просмотр статуса
docker-compose ps
```

---

## 🐛 Решение проблем

### Проблема: База данных не подключается

**Решение**: Убедитесь, что:
- PostgreSQL запущен
- Параметры подключения в `.env` корректны
- База данных создана

### Проблема: Миграции не применяются

**Решение**:
```bash
python manage.py makemigrations
python manage.py migrate
```

### Проблема: Статические файлы не загружаются

**Решение**:
```bash
python manage.py collectstatic --noinput
```

### Проблема: Celery не работает

**Решение**: Убедитесь, что:
- Redis запущен
- `REDIS_URL` в `.env` корректна
- Celery worker запущен: `celery -A config worker --loglevel=info`

---

## 📝 Дополнительная информация

- **Лицензия**: [указать лицензию]
- **Авторы**: [указать авторов]
- **Версия**: 1.0.0

---

## 🤝 Поддержка

При возникновении проблем создайте issue в репозитории проекта.
