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