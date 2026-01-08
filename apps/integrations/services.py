"""
Сервисы для интеграций с внешними системами.

Эти сервисы инкапсулируют логику работы с внешними API.
"""

from django.conf import settings
from typing import Optional, List, Dict
from decimal import Decimal
import httpx
import json
import time
import uuid
from urllib.parse import urlencode


class LLMService:
    """
    Сервис для работы с YandexGPT (Yandex Cloud LLM API).

    Этот сервис инкапсулирует логику работы с YandexGPT API для AI-функций интернет-магазина.

    Используется для:
    - Генерации продающих описаний товаров с помощью AI
    - AI-ассистента для ответов на вопросы покупателей и помощи продавцам

    Технические детали:
    - Использует IAM токен или API ключ для аутентификации в Yandex Cloud API
    - Обрабатывает ошибки и таймауты
    - Возвращает fallback результаты при недоступности API
    """

    YANDEX_GPT_API_URL = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"

    def __init__(self):
        self.folder_id = settings.YANDEX_GPT_FOLDER_ID
        self.api_key = settings.YANDEX_GPT_API_KEY
        self.iam_token = settings.YANDEX_GPT_IAM_TOKEN
        self.model = settings.YANDEX_GPT_MODEL
        self._http_client = httpx.Client(timeout=30.0)

    def _get_authorization_header(self) -> Optional[str]:
        """Получает заголовок авторизации для Yandex Cloud API."""
        if self.iam_token:
            return f"Bearer {self.iam_token}"
        elif self.api_key:
            return f"Api-Key {self.api_key}"
        return None

    def generate_product_description(
        self,
        product_name: str,
        characteristics: Dict[str, str],
        category: str
    ) -> Optional[str]:
        """
        Генерирует продающее описание товара с помощью YandexGPT.

        Используется продавцами для создания привлекательных описаний товаров.
        """
        if not self.folder_id or not (self.api_key or self.iam_token):
            return None

        characteristics_str = "\n".join([f"- {k}: {v}" for k, v in characteristics.items()])

        prompt = f"""Создай привлекательное и продающее описание товара для интернет-магазина меховых изделий.

Название товара: {product_name}
Категория: {category}

Характеристики:
{characteristics_str}

Требования к описанию:
- Длина: 150-200 слов
- Стиль: элегантный, премиальный
- Подчеркни качество, стиль и уникальность
- Используй эмоциональные триггеры
- Без излишних технических деталей

Описание:"""

        auth_header = self._get_authorization_header()
        if not auth_header:
            return None

        headers = {
            "Content-Type": "application/json",
            "Authorization": auth_header,
        }

        payload = {
            "modelUri": f"gpt://{self.folder_id}/{self.model}",
            "completionOptions": {
                "stream": False,
                "temperature": 0.7,
                "maxTokens": 500
            },
            "messages": [
                {
                    "role": "system",
                    "text": "Ты профессиональный копирайтер для премиального fashion-бренда."
                },
                {
                    "role": "user",
                    "text": prompt
                }
            ]
        }

        try:
            response = self._http_client.post(self.YANDEX_GPT_API_URL, headers=headers, json=payload)
            response.raise_for_status()

            response_data = response.json()
            if response_data.get("result") and response_data["result"].get("alternatives"):
                return response_data["result"]["alternatives"][0]["message"]["text"].strip()
        except Exception as e:
            print(f"YandexGPT description generation error: {e}")

        return None

    def get_assistant_response(
        self,
        question: str,
        context: Optional[str] = None
    ) -> Optional[str]:
        """
        Получает ответ от AI-ассистента на вопрос покупателя или продавца.

        Используется для:
        - Помощи продавцам в описании товаров
        - Ответов на вопросы клиентов
        - Консультаций по товарам
        """
        if not self.folder_id or not (self.api_key or self.iam_token):
            return None

        system_prompt = """Ты AI-ассистент для интернет-магазина премиальных меховых изделий.
Твоя задача - помогать продавцам и покупателям с вопросами о товарах.
Будь вежливым, профессиональным и информативным."""

        if context:
            system_prompt += f"\n\nКонтекст: {context}"

        user_prompt = question

        auth_header = self._get_authorization_header()
        if not auth_header:
            return None

        headers = {
            "Content-Type": "application/json",
            "Authorization": auth_header,
        }

        payload = {
            "modelUri": f"gpt://{self.folder_id}/{self.model}",
            "completionOptions": {
                "stream": False,
                "temperature": 0.6,
                "maxTokens": 1000
            },
            "messages": [
                {
                    "role": "system",
                    "text": system_prompt
                },
                {
                    "role": "user",
                    "text": user_prompt
                }
            ]
        }

        try:
            response = self._http_client.post(self.YANDEX_GPT_API_URL, headers=headers, json=payload)
            response.raise_for_status()

            response_data = response.json()
            if response_data.get("result") and response_data["result"].get("alternatives"):
                return response_data["result"]["alternatives"][0]["message"]["text"].strip()
        except Exception as e:
            print(f"YandexGPT assistant error: {e}")

        return None


class SMTPService:
    """
    Сервис для отправки email через SMTP.

    Используется для отправки уведомлений о заказах и welcome emails.
    """

    def __init__(self):
        self.smtp_host = settings.EMAIL_HOST
        self.smtp_port = settings.EMAIL_PORT
        self.smtp_user = settings.EMAIL_HOST_USER
        self.smtp_password = settings.EMAIL_HOST_PASSWORD
        self.smtp_from = settings.DEFAULT_FROM_EMAIL

    def send_order_confirmation(
        self,
        to_email: str,
        order_number: str,
        total_amount: float,
        items: List[dict]
    ) -> bool:
        """
        Отправляет email подтверждения заказа.

        Бизнес-ценность: Улучшение клиентского опыта и снижение количества обращений в поддержку.
        """
        items_html = "<ul>"
        for item in items:
            items_html += f"<li>{item['product_name']} x {item['quantity']} - {item['subtotal']} ₽</li>"
        items_html += "</ul>"

        html = f"""
        <html>
            <head>
                <style>
                    body {{ font-family: Arial, sans-serif; }}
                    .header {{ background-color: #2c3e50; color: white; padding: 20px; text-align: center; }}
                    .content {{ padding: 20px; }}
                    .order-info {{ background-color: #f8f9fa; padding: 15px; margin: 20px 0; border-radius: 5px; }}
                    .total {{ font-size: 24px; font-weight: bold; color: #2c3e50; }}
                </style>
            </head>
            <body>
                <div class="header">
                    <h1>🎉 Ваш заказ подтвержден!</h1>
                </div>
                <div class="content">
                    <p>Здравствуйте!</p>
                    <p>Спасибо за ваш заказ в интернет-магазине "Меха и шубы".</p>
                    
                    <div class="order-info">
                        <h2>Информация о заказе</h2>
                        <p><strong>Номер заказа:</strong> {order_number}</p>
                        <p><strong>Состав заказа:</strong></p>
                        {items_html}
                        <p class="total">Итого: {total_amount} ₽</p>
                    </div>
                    
                    <p>Мы начали обработку вашего заказа.</p>
                </div>
            </body>
        </html>
        """

        return self._send_email(to_email, f"Заказ {order_number} подтвержден", html)

    def send_welcome_email(self, to_email: str, username: str) -> bool:
        """Отправляет welcome email новому пользователю."""
        html = f"""
        <html>
            <body style="font-family: Arial, sans-serif;">
                <div style="background-color: #2c3e50; color: white; padding: 20px; text-align: center;">
                    <h1>Добро пожаловать!</h1>
                </div>
                <div style="padding: 20px;">
                    <p>Здравствуйте, {username}!</p>
                    <p>Спасибо за регистрацию в интернет-магазине "Меха и шубы".</p>
                </div>
            </body>
        </html>
        """

        return self._send_email(to_email, "Добро пожаловать в Меха и шубы!", html)

    def _send_email(self, to_email: str, subject: str, html_body: str) -> bool:
        """Внутренний метод для отправки email."""
        if not self.smtp_user or not self.smtp_password:
            # Mock для разработки
            print(f"\n{'='*60}")
            print(f"📧 MOCK EMAIL SENT")
            print(f"{'='*60}")
            print(f"To: {to_email}")
            print(f"Subject: {subject}")
            print(f"{'='*60}\n")
            return True

        try:
            from django.core.mail import send_mail
            from django.conf import settings

            send_mail(
                subject=subject,
                message='',  # Plain text версия
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[to_email],
                html_message=html_body,
                fail_silently=False,
            )
            return True
        except Exception as e:
            print(f"Email sending error: {e}")
            return False


class OAuthService:
    """
    Сервис для работы с OAuth провайдерами (VK, Yandex).

    Обрабатывает авторизацию через внешние сервисы.
    """

    def __init__(self, provider: str):
        self.provider = provider

        if provider == 'vk':
            self.client_id = settings.VK_CLIENT_ID
            self.client_secret = settings.VK_CLIENT_SECRET
            self.redirect_uri = settings.VK_REDIRECT_URI
            self.auth_url = "https://oauth.vk.com/authorize"
            self.token_url = "https://oauth.vk.com/access_token"
            self.api_url = "https://api.vk.com/method"
        elif provider == 'yandex':
            self.client_id = settings.YANDEX_CLIENT_ID
            self.client_secret = settings.YANDEX_CLIENT_SECRET
            self.redirect_uri = settings.YANDEX_REDIRECT_URI
            self.auth_url = "https://oauth.yandex.ru/authorize"
            self.token_url = "https://oauth.yandex.ru/token"
            self.api_url = "https://login.yandex.ru/info"
        else:
            raise ValueError(f"Unknown OAuth provider: {provider}")

    def get_authorization_url(self) -> str:
        """Возвращает URL для авторизации через OAuth провайдера."""
        if self.provider == 'vk':
            params = {
                'client_id': self.client_id,
                'redirect_uri': self.redirect_uri,
                'response_type': 'code',
                'scope': 'email',
                'v': '5.131'
            }
        else:  # yandex
            params = {
                'client_id': self.client_id,
                'redirect_uri': self.redirect_uri,
                'response_type': 'code',
                'scope': 'login:email login:info'
            }

        return f"{self.auth_url}?{urlencode(params)}"

    def authenticate(self, code: str) -> Optional[Dict]:
        """Аутентифицирует пользователя через OAuth провайдера."""
        if self.provider == 'vk':
            return self._authenticate_vk(code)
        else:  # yandex
            return self._authenticate_yandex(code)

    def _authenticate_vk(self, code: str) -> Optional[Dict]:
        """Аутентификация через VK."""
        try:
            # Получаем токен
            response = httpx.get(self.token_url, params={
                'client_id': self.client_id,
                'client_secret': self.client_secret,
                'redirect_uri': self.redirect_uri,
                'code': code
            }, timeout=10.0)

            if response.status_code != 200:
                return None

            token_data = response.json()
            access_token = token_data.get('access_token')
            user_id = token_data.get('user_id')

            if not access_token or not user_id:
                return None

            # Получаем информацию о пользователе
            user_response = httpx.get(f"{self.api_url}/users.get", params={
                'access_token': access_token,
                'user_ids': user_id,
                'fields': 'first_name,last_name,email',
                'v': '5.131'
            }, timeout=10.0)

            if user_response.status_code != 200:
                return None

            user_data = user_response.json()
            if user_data.get('response'):
                user_info = user_data['response'][0]
                user_info['id'] = user_id
                user_info['email'] = token_data.get('email') or user_info.get('email')
                return user_info

            return None
        except Exception as e:
            print(f"VK OAuth error: {e}")
            return None

    def _authenticate_yandex(self, code: str) -> Optional[Dict]:
        """
        Аутентификация через Yandex.
        
        Использует правильный заголовок Authorization: OAuth {access_token}
        Безопасно обрабатывает отсутствующие поля в ответе.
        """
        try:
            # Получаем токен
            response = httpx.post(
                self.token_url,
                data={
                    'grant_type': 'authorization_code',
                    'code': code,
                    'client_id': self.client_id,
                    'client_secret': self.client_secret
                },
                timeout=10.0
            )

            if response.status_code != 200:
                print(f"Yandex token error: {response.status_code} - {response.text}")
                return None

            token_data = response.json()
            access_token = token_data.get('access_token')

            if not access_token:
                print("Yandex OAuth: access_token не получен")
                return None

            # Получаем информацию о пользователе
            # Важно: Yandex требует заголовок "Authorization: OAuth {token}", а не "Bearer"
            user_response = httpx.get(
                self.api_url,
                headers={
                    'Authorization': f'OAuth {access_token}'
                },
                timeout=10.0
            )

            if user_response.status_code != 200:
                print(f"Yandex user info error: {user_response.status_code} - {user_response.text}")
                return None

            user_data = user_response.json()
            
            # Безопасно возвращаем данные (даже если email отсутствует)
            # email может отсутствовать, если пользователь не дал разрешение
            return user_data

        except httpx.TimeoutException:
            print("Yandex OAuth: timeout при запросе")
            return None
        except Exception as e:
            print(f"Yandex OAuth error: {e}")
            return None


