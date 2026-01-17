# accounts/views.py
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from .forms import CustomUserCreationForm, LoginForm, ProfileUpdateForm
from orders.models import Order

def register(request):
    if request.user.is_authenticated:
        messages.info(request, 'You are already logged in.')
        return redirect('home')
    
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            
            # Log the user in after registration
            login(request, user)
            
            messages.success(request, f'Welcome {user.username}! Registration successful.')
            
            # Redirect based on user type
            if user.user_type == 'farmer':
                messages.info(request, 'Welcome to your farmer dashboard! Please complete your KYC verification to access all features.')
                return redirect('farmers:dashboard')  # Redirect farmers to farmer dashboard
            elif user.user_type != 'individual':
                messages.info(request, 'Please complete your KYC verification to access all features.')
                return redirect('kyc:submit')
            else:
                return redirect('home')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = CustomUserCreationForm()
    
    return render(request, 'accounts/register.html', {
        'form': form,
        'title': 'Register - Veg Galore Africa'
    })

def login_view(request):
    if request.user.is_authenticated:
        messages.info(request, 'You are already logged in.')
        return redirect('home')
    
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            
            # Set a welcome message
            messages.success(request, f'Welcome back, {user.username}!')
            
            # Redirect based on user type
            if user.user_type == 'farmer':
                # Redirect farmers to their dashboard
                next_page = request.GET.get('next', 'farmers:dashboard')
                return redirect(next_page)
            else:
                # Redirect other users to home or next page
                next_page = request.GET.get('next', 'home')
                return redirect(next_page)
        else:
            messages.error(request, 'Invalid username/email or password.')
    else:
        form = LoginForm()
    
    return render(request, 'accounts/login.html', {
        'form': form,
        'title': 'Login - Veg Galore Africa'
    })

def logout_view(request):
    if request.user.is_authenticated:
        username = request.user.username
        logout(request)
        messages.success(request, f'You have been logged out successfully. Come back soon, {username}!')
    return redirect('home')

@login_required
def profile(request):
    if request.method == 'POST':
        form = ProfileUpdateForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated successfully!')
            return redirect('accounts:profile')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = ProfileUpdateForm(instance=request.user)
    
    # Get order stats for the user
    orders = Order.objects.filter(user=request.user).order_by('-created_at')[:5]
    total_orders = Order.objects.filter(user=request.user).count()
    pending_orders = Order.objects.filter(user=request.user, status__in=['pending', 'confirmed', 'processing']).count()
    completed_orders = Order.objects.filter(user=request.user, status='delivered').count()
    
    context = {
        'form': form,
        'orders': orders,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'completed_orders': completed_orders,
        'title': 'My Profile - Veg Galore Africa'
    }
    return render(request, 'accounts/profile.html', context)

@login_required
def change_password(request):
    if request.method == 'POST':
        form = PasswordChangeForm(request.user, request.POST)
        if form.is_valid():
            user = form.save()
            update_session_auth_hash(request, user)  # Important!
            messages.success(request, 'Your password was successfully updated!')
            return redirect('accounts:profile')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = PasswordChangeForm(request.user)
    
    return render(request, 'accounts/change_password.html', {
        'form': form,
        'title': 'Change Password - Veg Galore Africa'
    })

@login_required
def address_book(request):
    # This would typically fetch from an Address model
    # For now, we'll just render the template
    return render(request, 'accounts/address_book.html', {
        'title': 'Address Book - Veg Galore Africa'
    })