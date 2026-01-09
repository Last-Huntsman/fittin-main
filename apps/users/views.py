# auth/views.py
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView
from django.contrib.auth import authenticate
from django.core.exceptions import ValidationError
from .models import User
from .serializers import UserRegisterSerializer, UserResponseSerializer
from apps.integrations.tasks import send_welcome_email_task
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiTypes

class AuthViewSet(viewsets.ViewSet):
    permission_classes = [AllowAny]

    @extend_schema(
        request=UserRegisterSerializer,
        responses={201: OpenApiTypes.OBJECT},
        description="Регистрация нового пользователя"
    )
    @action(detail=False, methods=['post'], url_path='register')
    def register(self, request):
        serializer = UserRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if User.objects.filter(email=serializer.validated_data['email']).exists():
            return Response({'detail': 'Email уже зарегистрирован'}, status=status.HTTP_400_BAD_REQUEST)

        user = serializer.save()
        send_welcome_email_task(to_email=user.email, username=user.username or user.first_name or user.email)

        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(user)
        return Response({
            'access_token': str(refresh.access_token),
            'refresh_token': str(refresh),
            'token_type': 'bearer'
        }, status=status.HTTP_201_CREATED)

    @extend_schema(
        request=UserRegisterSerializer,
        responses={200: OpenApiTypes.OBJECT},
        description="Вход пользователя по email и паролю"
    )
    @action(detail=False, methods=['post'], url_path='login')
    def login(self, request):
        email = request.data.get('email')
        password = request.data.get('password')

        if not email or not password:
            return Response({'detail': 'Email и пароль обязательны'}, status=status.HTTP_400_BAD_REQUEST)

        user = User.objects.filter(email=email).first()
        if not user or not user.check_password(password):
            return Response({'detail': 'Неверный email или пароль'}, status=status.HTTP_401_UNAUTHORIZED)

        if not user.is_active:
            return Response({'detail': 'Пользователь неактивен'}, status=status.HTTP_403_FORBIDDEN)

        refresh = RefreshToken.for_user(user)
        return Response({
            'access_token': str(refresh.access_token),
            'refresh_token': str(refresh),
            'token_type': 'bearer'
        })

    @extend_schema(
        responses=UserResponseSerializer,
        description="Получение информации о текущем пользователе"
    )
    @action(detail=False, methods=['get'], url_path='me', permission_classes=[IsAuthenticated])
    def me(self, request):
        serializer = UserResponseSerializer(request.user)
        return Response(serializer.data)

    @extend_schema(
        responses={200: OpenApiTypes.STR},
        description="Возвращает URL для авторизации через VK OAuth"
    )
    @action(detail=False, methods=['get'], url_path='vk')
    def vk_login(self, request):
        from apps.integrations.services import OAuthService
        oauth_service = OAuthService('vk')
        authorization_url = oauth_service.get_authorization_url()
        return Response({'authorization_url': authorization_url})

    @extend_schema(
        parameters=[OpenApiParameter(name='code', required=True, type=OpenApiTypes.STR)],
        responses={200: OpenApiTypes.OBJECT},
        description="Callback для VK OAuth"
    )
    @action(detail=False, methods=['get'], url_path='vk/callback')
    def vk_callback(self, request):
        code = request.query_params.get('code')
        if not code:
            return Response({'detail': 'Код авторизации не предоставлен'}, status=status.HTTP_400_BAD_REQUEST)

        from apps.integrations.services import OAuthService
        oauth_service = OAuthService('vk')

        try:
            user_info = oauth_service.authenticate(code)
        except Exception as e:
            return Response({'detail': f'Ошибка авторизации через VK: {str(e)}'}, status=status.HTTP_400_BAD_REQUEST)

        if not user_info:
            return Response({'detail': 'Не удалось получить информацию о пользователе из VK'}, status=status.HTTP_400_BAD_REQUEST)

        user = self._get_or_create_oauth_user('vk', user_info)
        from rest_framework_simplejwt.tokens import RefreshToken
        refresh = RefreshToken.for_user(user)

        return Response({
            'access_token': str(refresh.access_token),
            'refresh_token': str(refresh),
            'token_type': 'bearer',
            'user': UserResponseSerializer(user).data
        })

    @extend_schema(
        responses={200: OpenApiTypes.STR},
        description="Возвращает URL для авторизации через Yandex OAuth"
    )
    @action(detail=False, methods=['get'], url_path='yandex')
    def yandex_login(self, request):
        from apps.integrations.services import OAuthService
        oauth_service = OAuthService('yandex')
        authorization_url = oauth_service.get_authorization_url()
        return Response({'authorization_url': authorization_url})

    @extend_schema(
        parameters=[OpenApiParameter(name='code', required=True, type=OpenApiTypes.STR)],
        responses={200: OpenApiTypes.OBJECT},
        description="Callback для Yandex OAuth"
    )
    @action(detail=False, methods=['get'], url_path='yandex/callback')
    def yandex_callback(self, request):
        code = request.query_params.get('code')
        if not code:
            return Response({'detail': 'Код авторизации не предоставлен'}, status=status.HTTP_400_BAD_REQUEST)

        from apps.integrations.services import OAuthService
        oauth_service = OAuthService('yandex')

        try:
            user_info = oauth_service.authenticate(code)
        except Exception as e:
            return Response({'detail': f'Ошибка авторизации через Yandex: {str(e)}'}, status=status.HTTP_400_BAD_REQUEST)

        if not user_info:
            return Response({'detail': 'Не удалось получить информацию о пользователе из Yandex'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            user = self._get_or_create_oauth_user('yandex', user_info)
        except Exception as e:
            return Response({'detail': f'Ошибка при создании пользователя: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        from rest_framework_simplejwt.tokens import RefreshToken
        try:
            refresh = RefreshToken.for_user(user)
        except Exception as e:
            return Response({'detail': f'Ошибка при генерации токенов: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        return Response({
            'access_token': str(refresh.access_token),
            'refresh_token': str(refresh),
            'token_type': 'bearer',
            'user': UserResponseSerializer(user).data
        })

    def _get_or_create_oauth_user(self, provider, user_info):
        oauth_id_raw = user_info.get('id')
        if oauth_id_raw is None:
            raise ValueError(f"OAuth ID отсутствует в ответе от {provider}")

        oauth_id = str(oauth_id_raw)
        user = User.objects.filter(oauth_provider=provider, oauth_id=oauth_id).first()
        if user:
            return user

        email = user_info.get('email')
        if not email or email.strip() == '':
            if provider == 'vk':
                phone = user_info.get('phone')
                email = f"{phone.strip()}@vk.temp" if phone else f"vk_{oauth_id}@vk.temp"
            else:
                email = f"{provider}_{oauth_id}@{provider}.temp"

        user = User.objects.filter(email=email).first()
        if user:
            user.oauth_provider = provider
            user.oauth_id = oauth_id
            user.save(update_fields=['oauth_provider', 'oauth_id'])
            return user

        username = user_info.get('username') or user_info.get('login')
        if not username or username.strip() == '':
            first_name = user_info.get('first_name')
            username = (first_name.strip().lower().replace(' ', '_') if first_name else f"{provider}_{oauth_id}")

        username = username.strip().lower().replace(' ', '_')[:150]
        first_name = (user_info.get('first_name') or '').strip()[:150] or None
        last_name = (user_info.get('last_name') or '').strip()[:150] or None

        user = User.objects.create_user(
            email=email,
            username=username,
            first_name=first_name,
            last_name=last_name,
            oauth_provider=provider,
            oauth_id=oauth_id
        )
        return user
