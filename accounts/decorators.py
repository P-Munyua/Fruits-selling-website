# accounts/decorators.py
from django.http import HttpResponseForbidden
from django.contrib import messages
from django.shortcuts import redirect

def farmer_shop_restriction(view_func):
    """
    Decorator to restrict farmers from accessing shop-related pages.
    Redirects farmers to their dashboard with an error message.
    """
    def wrapper(request, *args, **kwargs):
        if request.user.is_authenticated and request.user.user_type == 'farmer':
            messages.error(request, 'Farmers cannot access the shop. Please use your farmer dashboard.')
            return redirect('farmers:dashboard')
        return view_func(request, *args, **kwargs)
    return wrapper