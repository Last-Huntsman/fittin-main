# orders/views.py
from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.core.exceptions import ValidationError
from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiTypes
from .serializers import OrderCreateSerializer, OrderResponseSerializer, OrderItemResponseSerializer
from .services import OrderService


class OrderViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=OrderCreateSerializer,
        responses=OrderResponseSerializer,
        description="Создание заказа из корзины пользователя"
    )
    def create(self, request):
        serializer = OrderCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            order = OrderService.create_order(
                user=request.user,
                order_data=serializer.validated_data
            )

            return Response(
                OrderResponseSerializer(order).data,
                status=status.HTTP_201_CREATED
            )

        except ValidationError as e:
            return Response({'detail': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        except Exception as e:
            return Response(
                {'detail': f'Ошибка при создании заказа: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @extend_schema(
        parameters=[
            OpenApiParameter(name='skip', type=OpenApiTypes.INT, required=False),
            OpenApiParameter(name='limit', type=OpenApiTypes.INT, required=False)
        ],
        responses=OrderResponseSerializer,
        description="Список заказов текущего пользователя"
    )
    def list(self, request):
        skip = int(request.query_params.get('skip', 0))
        limit = int(request.query_params.get('limit', 20))

        orders = OrderService.get_user_orders(
            user=request.user,
            skip=skip,
            limit=limit
        )

        serializer = OrderResponseSerializer(orders, many=True)
        return Response(serializer.data)

    @extend_schema(
        parameters=[OpenApiParameter(name='id', required=True, type=OpenApiTypes.INT)],
        responses=OrderResponseSerializer,
        description="Получение заказа по ID (только свои заказы)"
    )
    def retrieve(self, request, pk=None):
        order = OrderService.get_order_by_id(int(pk), request.user)

        if not order:
            return Response(
                {'detail': 'Заказ не найден'},
                status=status.HTTP_404_NOT_FOUND
            )

        return Response(OrderResponseSerializer(order).data)
