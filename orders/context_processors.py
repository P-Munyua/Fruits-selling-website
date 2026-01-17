# orders/context_processors.py
from .models import Cart

def cart_item_count(request):
    if request.user.is_authenticated:
        try:
            cart = Cart.objects.get(user=request.user)
            return {'cart_item_count': cart.total_items}
        except Cart.DoesNotExist:
            return {'cart_item_count': 0}
    return {'cart_item_count': 0}



# orders/context_processors.py
from .models import Order

def order_status_choices(request):
    return {
        'status_choices': Order.STATUS_CHOICES,
    }


from farmers.models import Harvest, Farmer
from orders.models import Order

def admin_counts(request):
    if request.user.is_authenticated and (request.user.is_staff or request.user.is_superuser):
        return {
            'pending_orders_count': Order.objects.filter(status='pending').count(),
            'upcoming_harvests_count': Harvest.objects.filter_upcoming().count(),
            'critical_harvests_count': Harvest.objects.filter_critical().count(),
            'total_farmers': Farmer.objects.count(),
        }
    return {}   