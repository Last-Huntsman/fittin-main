"""
Views для заказов.

Обрабатывает запросы на создание и получение заказов.
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.core.exceptions import ValidationError
from .models import Order
from .serializers import OrderCreateSerializer, OrderResponseSerializer
from .services import OrderService
from apps.integrations.services import PaymentService


class OrderViewSet(viewsets.ViewSet):
    """
    ViewSet для заказов.
    
    Пример использования:
    @RestController
    @RequestMapping("/api/v1/orders")
    @PreAuthorize("isAuthenticated()")
    public class OrderController {
        @PostMapping
        public OrderResponse createOrder(@RequestBody OrderCreateDto dto) { ... }
        
        @GetMapping
        public List<OrderResponse> getUserOrders() { ... }
    }
    """
    
    permission_classes = [IsAuthenticated]  # Только для авторизованных пользователей
    
    def create(self, request):
        """
        POST /api/orders/
        
        Создает заказ из корзины пользователя и очищает корзину.
        
        Жизненный цикл запроса:
        1. Клиент отправляет POST запрос с данными доставки
        2. DRF проверяет аутентификацию
        3. Serializer валидирует данные заказа (адрес, контакты)
        4. Service получает корзину пользователя
        5. Service проверяет наличие всех товаров на складе
        6. Service создает заказ в транзакции:
           - Создает запись Order
           - Создает записи OrderItem с сохранением цены на момент покупки
           - Уменьшает количество товаров на складе
           - Очищает корзину (удаляет все CartItem)
        7. Service создает платеж в YooKassa
        8. Celery задача отправляет email уведомление асинхронно
        9. Возвращается информация о заказе с URL для оплаты
        
        Безопасность:
        - Пользователь может создать заказ ТОЛЬКО из своей корзины
        - Автоматическая проверка принадлежности корзины пользователю
        - Транзакция гарантирует целостность данных
        
        Бизнес-логика:
        - Сохранение цены товара на момент покупки (price_at_purchase)
        - Автоматическое уменьшение количества на складе
        - Автоматическая очистка корзины после создания заказа
        """
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            # Создание заказа через сервис
            order = OrderService.create_order(
                user=request.user,
                order_data=serializer.validated_data
            )
            
            # Создание платежа
            payment_service = PaymentService()
            payment = payment_service.create_payment(
                amount=order.total_amount,
                order_id=order.order_number,
                description=f"Заказ {order.order_number}"
            )
            
            # Обновление заказа с информацией о платеже
            order.payment_id = payment.get('id')
            order.payment_url = payment.get('confirmation_url')
            order.save(update_fields=['payment_id', 'payment_url'])
            
            # Отправка email уведомления через Celery
            from apps.integrations.tasks import send_order_confirmation
            send_order_confirmation.delay(order.id, request.user.email)
            
            # Получение товаров заказа
            order_items = OrderService.get_order_items(order)
            
            # Сериализация ответа
            response_serializer = OrderResponseSerializer(order)
            response_data = response_serializer.data
            
            # Добавляем товары в ответ
            from .serializers import OrderItemResponseSerializer
            items_serializer = OrderItemResponseSerializer(order_items, many=True)
            response_data['items'] = items_serializer.data
            
            return Response(response_data, status=status.HTTP_201_CREATED)
            
        except ValidationError as e:
            return Response(
                {'detail': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                {'detail': f'Ошибка при создании заказа: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    def list(self, request):
        """
        GET /api/v1/orders/
        
        Возвращает список заказов текущего пользователя.
        """
        skip = int(request.query_params.get('skip', 0))
        limit = int(request.query_params.get('limit', 20))
        
        orders = OrderService.get_user_orders(request.user, skip=skip, limit=limit)
        
        # Сериализация заказов с товарами
        result = []
        for order in orders:
            order_items = OrderService.get_order_items(order)
            
            order_serializer = OrderResponseSerializer(order)
            order_data = order_serializer.data
            
            from .serializers import OrderItemResponseSerializer
            items_serializer = OrderItemResponseSerializer(order_items, many=True)
            order_data['items'] = items_serializer.data
            
            result.append(order_data)
        
        return Response(result)
    
    def retrieve(self, request, pk=None):
        """
        GET /api/v1/orders/{id}/
        
        Возвращает заказ по ID (только свои заказы).
        """
        order = OrderService.get_order_by_id(int(pk), request.user)
        
        if not order:
            return Response(
                {'detail': 'Заказ не найден'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Получение товаров заказа
        order_items = OrderService.get_order_items(order)
        
        # Сериализация
        order_serializer = OrderResponseSerializer(order)
        order_data = order_serializer.data
        
        from .serializers import OrderItemResponseSerializer
        items_serializer = OrderItemResponseSerializer(order_items, many=True)
        order_data['items'] = items_serializer.data
        
        return Response(order_data)

