"""
Serializers для пользователей.

Serializers в Django REST Framework преобразуют модели Django в JSON и обратно, а также валидируют данные.

Жизненный цикл запроса с serializer:
1. Клиент отправляет JSON данные
2. Serializer валидирует данные
3. Serializer преобразует JSON в объект модели (serializer.save())
4. View обрабатывает объект
5. Serializer преобразует объект обратно в JSON для ответа
"""

from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from .models import User


class UserRegisterSerializer(serializers.ModelSerializer):
    """
    Serializer для регистрации пользователя.
    
    Пример использования:
    @PostMapping("/register")
    public ResponseEntity<User> register(@Valid @RequestBody UserRegisterDto dto) {
        // валидация и создание пользователя
    }
    """
    
    password = serializers.CharField(
        write_only=True,
        required=True,
        validators=[validate_password],
        style={'input_type': 'password'},
        help_text='Пароль должен быть минимум 8 символов'
    )
    password_confirm = serializers.CharField(
        write_only=True,
        required=True,
        style={'input_type': 'password'},
        help_text='Подтверждение пароля'
    )
    
    class Meta:
        model = User
        fields = ('email', 'username', 'password', 'password_confirm', 'first_name', 'last_name')
        extra_kwargs = {
            'email': {'required': True},
            'username': {'required': False},
        }
    
    def validate(self, attrs):
        """Валидация: проверка совпадения паролей."""
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({"password": "Пароли не совпадают"})
        return attrs

    def create(self, validated_data):
        """Создание пользователя с хешированием пароля."""
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        # Передаем пароль в create_user, он автоматически хешируется
        user = User.objects.create_user(password=password, **validated_data)
        return user


class UserResponseSerializer(serializers.ModelSerializer):
    """
    Serializer для ответа с данными пользователя.
    
    Используется для возврата информации о пользователе в API.
    """
    
    class Meta:
        model = User
        fields = ('id', 'email', 'username', 'first_name', 'last_name', 'is_active', 'created_at')
        read_only_fields = ('id', 'is_active', 'created_at')

