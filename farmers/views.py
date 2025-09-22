# farmers/views.py
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Farmer
from .forms import FarmerRegistrationForm

@login_required
def farmer_registration(request):
    if request.method == 'POST':
        form = FarmerRegistrationForm(request.POST, request.FILES)
        if form.is_valid():
            farmer = form.save(commit=False)
            farmer.user = request.user
            farmer.save()
            messages.success(request, 'Farmer registration submitted for verification!')
            return redirect('home')
    else:
        form = FarmerRegistrationForm()
    
    return render(request, 'farmers/registration.html', {'form': form})

@login_required
def farmer_dashboard(request):
    try:
        farmer = Farmer.objects.get(user=request.user)
        products = farmer.product_set.all()
        
        context = {
            'farmer': farmer,
            'products': products,
        }
        return render(request, 'farmers/dashboard.html', context)
    except Farmer.DoesNotExist:
        messages.warning(request, 'Please complete your farmer registration first.')
        return redirect('farmers:registration')