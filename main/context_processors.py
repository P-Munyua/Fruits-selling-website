# main/context_processors.py
from orders.models import Cart

def cart_item_count(request):
    count = 0
    if request.user.is_authenticated:
        try:
            cart = Cart.objects.get(user=request.user)
            count = cart.total_items
        except Cart.DoesNotExist:
            count = 0
    else:
        # For anonymous users - get count from session
        cart = request.session.get('cart', {})
        count = sum(item.get('quantity', 0) for item in cart.values())
    return {'cart_item_count': count}