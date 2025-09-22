# accounts/views.py
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import login, authenticate
from django.contrib.auth.forms import UserCreationForm
from .forms import CustomUserCreationForm, LoginForm
from orders.models import Order 

def register(request):
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            
            # Log the user in after registration
            login(request, user)
            
            messages.success(request, 'Registration successful! Please complete your KYC verification.')
            return redirect('kyc:submit')  # Redirect to KYC form
    else:
        form = CustomUserCreationForm()
    
    return render(request, 'accounts/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'Welcome back, {username}!')
                return redirect('home')
    else:
        form = LoginForm()
    
    return render(request, 'accounts/login.html', {'form': form})

def send_verification(request):
    # This will handle sending verification codes via email/SMS
    if request.method == 'POST':
        email_or_phone = request.POST.get('emailOrPhone')
        # Implement verification code generation and sending logic
        messages.success(request, 'Verification code sent!')
        return render(request, 'accounts/verify_code.html')
    
    return redirect('accounts:login')

def verify_code(request):
    # This will handle verification code validation
    if request.method == 'POST':
        verification_code = request.POST.get('verificationCode')
        # Implement verification logic
        messages.success(request, 'Verification successful!')
        return redirect('home')
    
    return render(request, 'accounts/verify_code.html')



from django.contrib.auth import logout
from django.shortcuts import redirect

def logout_view(request):
    logout(request)
    return redirect('home')


from django.contrib.auth.decorators import login_required

@login_required
def profile(request):
    if request.method == 'POST':
        # Handle profile update logic here
        pass
    
    # Get order stats for the user
    orders = Order.objects.filter(user=request.user).order_by('-created_at')[:5]
    total_orders = Order.objects.filter(user=request.user).count()
    pending_orders = Order.objects.filter(user=request.user, status__in=['pending', 'confirmed', 'processing']).count()
    completed_orders = Order.objects.filter(user=request.user, status='delivered').count()
    
    context = {
        'orders': orders,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'completed_orders': completed_orders,
    }
    return render(request, 'accounts/profile.html', context)


from django.contrib.auth.decorators import login_required

@login_required
def address_book(request):
    # Fetch the user's saved addresses here
    return render(request, 'accounts/address_book.html')
