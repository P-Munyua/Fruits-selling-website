from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from .models import Farmer, Harvest, FarmerProduct
from .forms import HarvestForm, FarmerProductForm

@login_required
def farmer_dashboard(request):
    """Farmer dashboard with overview of harvests and products"""
    try:
        farmer = Farmer.objects.get(user=request.user)
    except Farmer.DoesNotExist:
        # Auto-create farmer profile if it doesn't exist
        farmer = Farmer.objects.create(
            user=request.user,
            farm_name=f"{request.user.username}'s Farm",
            location="Not specified"
        )
        messages.info(request, "Welcome to your farmer dashboard! Please update your farm details.")
    
    # Get harvest data
    upcoming_harvests = farmer.harvests.filter(
        harvest_date__gte=timezone.now().date()
    ).order_by('harvest_date')[:5]
    
    recent_harvests = farmer.harvests.order_by('-created_at')[:5]
    farmer_products = farmer.farmer_products.filter(is_available=True)
    
    # Harvest statistics
    total_upcoming = farmer.upcoming_harvests.count()
    overdue_harvests = farmer.harvests.filter(
        harvest_date__lt=timezone.now().date(),
        status='planned'
    ).count()
    
    context = {
        'farmer': farmer,
        'upcoming_harvests': upcoming_harvests,
        'recent_harvests': recent_harvests,
        'farmer_products': farmer_products,
        'total_upcoming': total_upcoming,
        'overdue_harvests': overdue_harvests,
    }
    return render(request, 'farmers/dashboard.html', context)

@login_required
def add_harvest(request):
    """Add a new harvest"""
    farmer = get_object_or_404(Farmer, user=request.user)
    
    if request.method == 'POST':
        form = HarvestForm(request.POST, request.FILES)
        if form.is_valid():
            harvest = form.save(commit=False)
            harvest.farmer = farmer
            harvest.save()
            messages.success(request, f'Harvest for {harvest.product_name} added successfully!')
            return redirect('farmers:dashboard')
    else:
        form = HarvestForm()
    
    context = {
        'form': form,
        'farmer': farmer,
    }
    return render(request, 'farmers/add_harvest.html', context)

@login_required
def harvest_list(request):
    """List all harvests for the farmer"""
    farmer = get_object_or_404(Farmer, user=request.user)
    harvests = farmer.harvests.all().order_by('-harvest_date')
    
    context = {
        'harvests': harvests,
        'farmer': farmer,
    }
    return render(request, 'farmers/harvest_list.html', context)

@login_required
def add_product(request):
    """Add a farmer product"""
    farmer = get_object_or_404(Farmer, user=request.user)
    
    if request.method == 'POST':
        form = FarmerProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.farmer = farmer
            product.save()
            messages.success(request, f'Product {product.name} added successfully!')
            return redirect('farmers:dashboard')
    else:
        form = FarmerProductForm()
    
    context = {
        'form': form,
        'farmer': farmer,
    }
    return render(request, 'farmers/add_product.html', context)

@login_required
def product_list(request):
    """List all farmer products"""
    farmer = get_object_or_404(Farmer, user=request.user)
    products = farmer.products.all().order_by('-created_at')
    
    context = {
        'products': products,
        'farmer': farmer,
    }
    return render(request, 'farmers/product_list.html', context)

@login_required
def harvest_calendar(request):
    """Harvest calendar view"""
    farmer = get_object_or_404(Farmer, user=request.user)
    harvests = farmer.harvests.filter(harvest_date__gte=timezone.now().date())
    
    # Format for fullcalendar
    calendar_events = []
    for harvest in harvests:
        calendar_events.append({
            'title': f"{harvest.product_name} - {harvest.expected_volume}kg",
            'start': harvest.harvest_date.isoformat(),
            'url': f"#harvest-{harvest.id}",
            'className': 'harvest-event',
        })
    
    context = {
        'farmer': farmer,
        'calendar_events': calendar_events,
    }
    return render(request, 'farmers/calendar.html', context)