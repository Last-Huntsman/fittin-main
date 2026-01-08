"""
Celery задачи для интеграций.

Эти задачи выполняются асинхронно в фоновом режиме через Celery + Redis.

Используется для:
- Отправки email уведомлений (неблокирующая отправка)
- Очистки старых данных (периодические задачи через Celery Beat)

Преимущества асинхронных задач:
1. Не блокируют HTTP запросы - пользователь получает быстрый ответ
2. Можно обрабатывать большие объемы данных в фоне
3. Автоматический retry при ошибках
4. Масштабируемость - можно запустить несколько workers

Настройка:
- Celery Worker обрабатывает задачи из очереди Redis
- Celery Beat запускает периодические задачи по расписанию
- Все настройки в config/celery.py и config/settings.py
"""

from celery import shared_task
from django.utils import timezone
from datetime import timedelta
from .services import SMTPService
from apps.orders.models import Order, OrderItem
from apps.cart.models import Cart, CartItem


@shared_task(name='send_welcome_email')
def send_welcome_email_task(to_email: str, username: str):
    """
    Отправляет welcome email новому пользователю.
    
    Выполняется асинхронно через Celery для неблокирующей отправки email.
    """
    smtp_service = SMTPService()
    success = smtp_service.send_welcome_email(to_email=to_email, username=username)
    
    return {
        'status': 'sent' if success else 'failed',
        'to': to_email
    }


@shared_task(name='send_order_confirmation')
def send_order_confirmation(order_id: int, user_email: str):
    """
    Отправляет email подтверждения заказа.
    
    Получает данные заказа из БД и отправляет красивое HTML письмо.
    """
    try:
        order = Order.objects.prefetch_related('items__product').get(id=order_id)
        
        # Получаем товары заказа
        order_items = OrderItem.objects.filter(order=order).select_related('product')
        
        items_list = [{
            'product_name': item.product.name,
            'quantity': item.quantity,
            'subtotal': float(item.price_at_purchase * item.quantity)
        } for item in order_items]
        
        # Отправка email
        smtp_service = SMTPService()
        success = smtp_service.send_order_confirmation(
            to_email=user_email,
            order_number=order.order_number,
            total_amount=float(order.total_amount),
            items=items_list
        )
        
        return {
            'status': 'sent' if success else 'failed',
            'order_id': order_id
        }
    except Order.DoesNotExist:
        return {
            'status': 'error',
            'message': 'Order not found'
        }
    except Exception as e:
        return {
            'status': 'error',
            'message': str(e)
        }


@shared_task(name='cleanup_expired_carts')
def cleanup_expired_carts():
    """
    Очищает корзины, которые не обновлялись более 30 дней.
    
    Выполняется периодически через Celery Beat для очистки старых данных.
    """
    cutoff_date = timezone.now() - timedelta(days=30)
    
    old_carts = Cart.objects.filter(updated_at__lt=cutoff_date)
    cart_ids = list(old_carts.values_list('id', flat=True))
    
    if cart_ids:
        # Удаляем товары из корзин
        CartItem.objects.filter(cart_id__in=cart_ids).delete()
        # Удаляем корзины
        old_carts.delete()
    
    return {'cleaned_carts': len(cart_ids)}



