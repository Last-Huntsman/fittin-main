"""
Views для аутентификации и управления пользователями.

Обрабатывает регистрацию, вход, получение информации о пользователе и OAuth.
"""

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.views import TokenObtainPairView
from django.contrib.auth import authenticate
from django.core.exceptions import ValidationError
from .models import User
from .serializers import UserRegisterSerializer, UserResponseSerializer
from apps.integrations.tasks import send_welcome_email_task


class AuthViewSet(viewsets.ViewSet):
    """
    ViewSet для аутентификации.
    
    Обрабатывает регистрацию, вход, OAuth (VK, Yandex) и получение информации о пользователе.
    """
    
    permission_classes = [AllowAny]  # Доступно всем для регистрации/входа
    
    @action(detail=False, methods=['post'], url_path='register')
    def register(self, request):
        """
        POST /api/auth/register
        
        Регистрация нового пользователя.
        Жизненный цикл:
        1. Валидация данных через serializer
        2. Проверка уникальности email
        3. Создание пользователя с хешированием пароля
        4. Отправка welcome email через Celery
        5. Генерация JWT токенов
        6. Возврат токенов
        """
        serializer = UserRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Проверка уникальности email
        if User.objects.filter(email=serializer.validated_data['email']).exists():
            return Response(
                {'detail': 'Email уже зарегистрирован'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Создание пользователя
        user = serializer.save()
        
        # Отправка welcome email через Celery
        send_welcome_email_task.delay(
            to_email=user.email,
            username=user.username or user.first_name or user.email
        )
        
        # Генерация токенов
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'access_token': str(refresh.access_token),
            'refresh_token': str(refresh),
            'token_type': 'bearer'
        }, status=status.HTTP_201_CREATED)
    
    @action(detail=False, methods=['post'], url_path='login')
    def login(self, request):
        """
        POST /api/auth/login
        
        Вход пользователя по email и паролю.
        Возвращает JWT токены.
        """
        email = request.data.get('email')
        password = request.data.get('password')
        
        if not email or not password:
            return Response(
                {'detail': 'Email и пароль обязательны'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Аутентификация пользователя
        user = authenticate(request, username=email, password=password)
        
        if not user:
            return Response(
                {'detail': 'Неверный email или пароль'},
                status=status.HTTP_401_UNAUTHORIZED
            )
        
        if not user.is_active:
            return Response(
                {'detail': 'Пользователь неактивен'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Генерация токенов
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(user)
        
        return Response({
            'access_token': str(refresh.access_token),
            'refresh_token': str(refresh),
            'token_type': 'bearer'
        })
    
    @action(detail=False, methods=['get'], url_path='me', permission_classes=[IsAuthenticated])
    def me(self, request):
        """
        GET /api/auth/me
        
        Возвращает информацию о текущем пользователе.
        """
        serializer = UserResponseSerializer(request.user)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'], url_path='vk')
    def vk_login(self, request):
        """
        GET /api/auth/vk/
        
        Возвращает URL для авторизации через VK OAuth.
        """
        from apps.integrations.services import OAuthService
        oauth_service = OAuthService('vk')
        authorization_url = oauth_service.get_authorization_url()
        
        return Response({'authorization_url': authorization_url})
    
    @action(detail=False, methods=['get'], url_path='vk/callback')
    def vk_callback(self, request):
        """
        GET /api/auth/vk/callback/?code=...
        
        Callback для VK OAuth.
        Принимает code, обменивает на токен, создает/находит пользователя и возвращает JWT.
        """
        code = request.query_params.get('code')
        if not code:
            return Response(
                {'detail': 'Код авторизации не предоставлен'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from apps.integrations.services import OAuthService
        oauth_service = OAuthService('vk')
        
        try:
            user_info = oauth_service.authenticate(code)
        except Exception as e:
            return Response(
                {'detail': f'Ошибка авторизации через VK: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if not user_info:
            return Response(
                {'detail': 'Не удалось получить информацию о пользователе из VK'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Получаем или создаем пользователя
        user = self._get_or_create_oauth_user('vk', user_info)
        
        # Генерация токенов
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(user)
        
        # Возвращаем JSON с токенами (без редиректа)
        return Response({
            'access_token': str(refresh.access_token),
            'refresh_token': str(refresh),
            'token_type': 'bearer',
            'user': UserResponseSerializer(user).data
        })
    
    @action(detail=False, methods=['get'], url_path='yandex')
    def yandex_login(self, request):
        """
        GET /api/auth/yandex/
        
        Возвращает URL для авторизации через Yandex OAuth.
        """
        from apps.integrations.services import OAuthService
        oauth_service = OAuthService('yandex')
        authorization_url = oauth_service.get_authorization_url()
        
        return Response({'authorization_url': authorization_url})
    
    @action(detail=False, methods=['get'], url_path='yandex/callback')
    def yandex_callback(self, request):
        """
        GET /api/auth/yandex/callback/?code=...
        
        Callback для Yandex OAuth.
        Принимает code, обменивает на токен, создает/находит пользователя и возвращает JWT.
        Безопасно обрабатывает отсутствующие email, first_name, username.
        """
        code = request.query_params.get('code')
        if not code:
            return Response(
                {'detail': 'Код авторизации не предоставлен'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from apps.integrations.services import OAuthService
        oauth_service = OAuthService('yandex')
        
        try:
            user_info = oauth_service.authenticate(code)
        except Exception as e:
            return Response(
                {'detail': f'Ошибка авторизации через Yandex: {str(e)}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Проверяем только наличие user_info, email может отсутствовать
        if not user_info:
            return Response(
                {'detail': 'Не удалось получить информацию о пользователе из Yandex'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Получаем или создаем пользователя (безопасно обрабатывает отсутствующие поля)
        try:
            user = self._get_or_create_oauth_user('yandex', user_info)
        except Exception as e:
            return Response(
                {'detail': f'Ошибка при создании пользователя: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        # Генерация токенов
        try:
            from rest_framework_simplejwt.tokens import RefreshToken
            refresh = RefreshToken.for_user(user)
        except Exception as e:
            return Response(
                {'detail': f'Ошибка при генерации токенов: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
        # Возвращаем JSON с токенами (без редиректа)
        return Response({
            'access_token': str(refresh.access_token),
            'refresh_token': str(refresh),
            'token_type': 'bearer',
            'user': UserResponseSerializer(user).data
        })
    
    def _get_or_create_oauth_user(self, provider, user_info):
        """
        Получает или создает пользователя через OAuth.
        
        Безопасно обрабатывает отсутствующие поля:
        - Если email отсутствует, создает временный вида "{provider}_{id}@{provider}.temp"
        - Если username/first_name отсутствуют, использует временный username вида "{provider}_{id}"
        
        Args:
            provider: Провайдер OAuth ('vk', 'yandex')
            user_info: Информация о пользователе от провайдера (может содержать None значения)
        
        Returns:
            User: Пользователь
        """
        # Безопасно получаем oauth_id
        oauth_id_raw = user_info.get('id')
        if oauth_id_raw is None:
            raise ValueError(f"OAuth ID отсутствует в ответе от {provider}")
        
        oauth_id = str(oauth_id_raw)
        
        # Ищем пользователя по OAuth данным
        user = User.objects.filter(oauth_provider=provider, oauth_id=oauth_id).first()
        
        if user:
            return user
        
        # Безопасно получаем email
        email = user_info.get('email')
        if not email or email.strip() == '':
            if provider == 'vk':
                phone = user_info.get('phone')
                if phone and phone.strip():
                    email = f"{phone.strip()}@vk.temp"
                else:
                    email = f"vk_{oauth_id}@vk.temp"
            elif provider == 'yandex':
                email = f"yandex_{oauth_id}@yandex.temp"
            else:
                email = f"{provider}_{oauth_id}@{provider}.temp"
        
        # Ищем пользователя по email
        user = User.objects.filter(email=email).first()
        
        if user:
            # Обновляем OAuth данные существующего пользователя
            user.oauth_provider = provider
            user.oauth_id = oauth_id
            user.save(update_fields=['oauth_provider', 'oauth_id'])
            return user
        
        # Безопасно получаем username
        username = user_info.get('username') or user_info.get('login')
        if not username or username.strip() == '':
            if provider == 'yandex':
                # Для Yandex используем first_name или создаем временный username
                first_name = user_info.get('first_name')
                if first_name and first_name.strip():
                    username = first_name.strip().lower().replace(' ', '_')
                else:
                    username = f"yandex_{oauth_id}"
            else:
                # Для VK используем first_name или email
                first_name = user_info.get('first_name')
                if first_name and first_name.strip():
                    username = first_name.strip().lower().replace(' ', '_')
                else:
                    username = email.split('@')[0]
        
        # Очищаем username от недопустимых символов
        username = username.strip().lower().replace(' ', '_')[:150]
        
        # Безопасно получаем first_name и last_name
        first_name = user_info.get('first_name')
        if first_name:
            first_name = first_name.strip()[:150] if first_name.strip() else None
        else:
            first_name = None
        
        last_name = user_info.get('last_name')
        if last_name:
            last_name = last_name.strip()[:150] if last_name.strip() else None
        else:
            last_name = None
        
        # Создаем нового пользователя
        user = User.objects.create_user(
            email=email,
            username=username,
            first_name=first_name,
            last_name=last_name,
            oauth_provider=provider,
            oauth_id=oauth_id
        )
        
        return user

