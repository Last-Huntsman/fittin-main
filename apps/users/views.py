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
    
    Пример использования:
    @RestController
    @RequestMapping("/api/v1/auth")
    public class AuthController {
        @PostMapping("/register")
        public TokenResponse register(@RequestBody UserRegisterDto dto) { ... }
        
        @PostMapping("/login")
        public TokenResponse login(@RequestBody LoginDto dto) { ... }
    }
    """
    
    permission_classes = [AllowAny]  # Доступно всем для регистрации/входа
    
    @action(detail=False, methods=['post'], url_path='register')
    def register(self, request):
        """
        POST /api/v1/auth/register
        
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
        POST /api/v1/auth/login
        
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
        GET /api/v1/auth/me
        
        Возвращает информацию о текущем пользователе.
        """
        serializer = UserResponseSerializer(request.user)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'], url_path='vk')
    def vk_login(self, request):
        """
        GET /api/v1/auth/vk
        
        Возвращает URL для авторизации через VK OAuth.
        """
        from apps.integrations.services import OAuthService
        oauth_service = OAuthService('vk')
        authorization_url = oauth_service.get_authorization_url()
        
        return Response({'authorization_url': authorization_url})
    
    @action(detail=False, methods=['get'], url_path='vk/callback')
    def vk_callback(self, request):
        """
        GET /api/v1/auth/vk/callback
        
        Callback для VK OAuth.
        Создает или находит пользователя и возвращает токены.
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
        
        # Редирект на фронтенд с токенами
        from django.shortcuts import redirect
        redirect_url = (
            f"http://localhost:3001/auth/callback?"
            f"access_token={refresh.access_token}&"
            f"refresh_token={refresh}"
        )
        return redirect(redirect_url)
    
    @action(detail=False, methods=['get'], url_path='yandex')
    def yandex_login(self, request):
        """
        GET /api/v1/auth/yandex
        
        Возвращает URL для авторизации через Yandex OAuth.
        """
        from apps.integrations.services import OAuthService
        oauth_service = OAuthService('yandex')
        authorization_url = oauth_service.get_authorization_url()
        
        return Response({'authorization_url': authorization_url})
    
    @action(detail=False, methods=['get'], url_path='yandex/callback')
    def yandex_callback(self, request):
        """
        GET /api/v1/auth/yandex/callback
        
        Callback для Yandex OAuth.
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
        
        if not user_info or not user_info.get('email'):
            return Response(
                {'detail': 'Не удалось получить информацию о пользователе из Yandex'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Получаем или создаем пользователя
        user = self._get_or_create_oauth_user('yandex', user_info)
        
        # Генерация токенов
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(user)
        
        # Редирект на фронтенд с токенами
        from django.shortcuts import redirect
        redirect_url = (
            f"http://localhost:3001/auth/callback?"
            f"access_token={refresh.access_token}&"
            f"refresh_token={refresh}"
        )
        return redirect(redirect_url)
    
    def _get_or_create_oauth_user(self, provider, user_info):
        """
        Получает или создает пользователя через OAuth.
        
        Args:
            provider: Провайдер OAuth ('vk', 'yandex')
            user_info: Информация о пользователе от провайдера
        
        Returns:
            User: Пользователь
        """
        oauth_id = str(user_info.get('id'))
        
        # Ищем пользователя по OAuth данным
        user = User.objects.filter(oauth_provider=provider, oauth_id=oauth_id).first()
        
        if user:
            return user
        
        # Получаем email
        email = user_info.get('email')
        if not email:
            if provider == 'vk':
                phone = user_info.get('phone')
                if phone:
                    email = f"{phone}@vk.temp"
                else:
                    email = f"vk_{oauth_id}@vk.temp"
            else:
                email = f"{provider}_{oauth_id}@{provider}.temp"
        
        # Ищем пользователя по email
        user = User.objects.filter(email=email).first()
        
        if user:
            # Обновляем OAuth данные
            user.oauth_provider = provider
            user.oauth_id = oauth_id
            user.save(update_fields=['oauth_provider', 'oauth_id'])
            return user
        
        # Создаем нового пользователя
        user = User.objects.create_user(
            email=email,
            username=user_info.get('username') or email.split('@')[0],
            first_name=user_info.get('first_name'),
            last_name=user_info.get('last_name'),
            oauth_provider=provider,
            oauth_id=oauth_id
        )
        
        return user

