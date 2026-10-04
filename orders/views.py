# orders/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from .models import Cart, CartItem, Order, OrderItem, BulkOrderTemplate, BulkOrderItem
from products.models import Product
import random
import string
from django.contrib.auth.decorators import user_passes_test
from django.db.models import F
from accounts.decorators import farmer_shop_restriction

from django.contrib.auth.decorators import user_passes_test

def staff_required(user):
    return user.is_staff

@farmer_shop_restriction
@login_required
def cart_view(request):
    cart, created = Cart.objects.get_or_create(user=request.user)
    context = {
        'cart': cart,
        'cart_items': cart.items.all()
    }
    return render(request, 'orders/cart.html', context)


@farmer_shop_restriction
@login_required
def add_to_cart(request, product_id):
    if request.method == 'POST':
        product = get_object_or_404(Product, id=product_id, is_active=True)
        cart, created = Cart.objects.get_or_create(user=request.user)
        
        quantity = int(request.POST.get('quantity', 1))
        
        # Check if product is already in cart
        cart_item, created = CartItem.objects.get_or_create(
            cart=cart, 
            product=product,
            defaults={'quantity': quantity}
        )
        
        if not created:
            cart_item.quantity += quantity
            cart_item.save()
        
        messages.success(request, f'{product.name} added to cart!')
        
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': True,
                'cart_count': cart.total_items,
                'message': f'{product.name} added to cart!'
            })
        
        return redirect('products:shop')
    
    return redirect('products:shop')

@farmer_shop_restriction
@login_required
def update_cart_item(request, item_id):
    if request.method == 'POST':
        cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
        action = request.POST.get('action')
        
        if action == 'increase':
            cart_item.quantity += 1
        elif action == 'decrease' and cart_item.quantity > 1:
            cart_item.quantity -= 1
        elif action == 'remove':
            cart_item.delete()
            messages.success(request, 'Item removed from cart')
            return redirect('orders:cart')
        
        cart_item.save()
        messages.success(request, 'Cart updated')
    
    return redirect('orders:cart')
@farmer_shop_restriction
@login_required
def remove_from_cart(request, item_id):
    cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    cart_item.delete()
    messages.success(request, 'Item removed from cart')
    return redirect('orders:cart')

def generate_order_number():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=10))

# orders/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.template.loader import render_to_string
from django.utils import timezone
from .models import Cart, CartItem, Order, OrderItem
from products.models import Product
import random
import string
from weasyprint import HTML, CSS
from django.conf import settings
import os

# orders/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.template.loader import render_to_string
from django.utils import timezone
from decimal import Decimal
from .models import Cart, CartItem, Order, OrderItem
from products.models import Product
import random
import string
from weasyprint import HTML
from django.conf import settings

# orders/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.template.loader import render_to_string
from django.utils import timezone
from decimal import Decimal
from .models import Cart, CartItem, Order, OrderItem
from products.models import Product
import random
import string
from weasyprint import HTML
from django.conf import settings

from quickbooks_sync.services import create_quickbooks_invoice
import logging

logger = logging.getLogger(__name__)

# orders/views.py - Updated checkout with QuickBooks integration

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, HttpResponse
from django.template.loader import render_to_string
from django.utils import timezone
from decimal import Decimal
from .models import Cart, CartItem, Order, OrderItem
from products.models import Product
import random
import string
from weasyprint import HTML
from django.conf import settings

# Import QuickBooks service
from quickbooks_sync.services import create_quickbooks_invoice, check_quickbooks_connection
from quickbooks_sync.models import QuickBooksToken
import logging

logger = logging.getLogger(__name__)

# ... other imports and functions ...

@farmer_shop_restriction
@login_required
def checkout(request):
    try:
        cart = Cart.objects.get(user=request.user)
    except Cart.DoesNotExist:
        messages.error(request, 'Your cart is empty')
        return redirect('products:shop')
    
    if cart.items.count() == 0:
        messages.error(request, 'Your cart is empty')
        return redirect('orders:cart')
    
    # Check if user has exceeded payment terms
    if hasattr(request.user, 'payment_terms') and request.user.payment_terms.has_exceeded_limit():
        messages.error(request, 'Your account has exceeded payment terms. Please clear your outstanding balance to place new orders.')
        return redirect('orders:cart')
    
    if request.method == 'POST':
        # Get form data
        first_name = request.POST.get('first_name')
        last_name = request.POST.get('last_name')
        email = request.POST.get('email')
        phone = request.POST.get('phone')
        shipping_address = request.POST.get('shipping_address')
        billing_address = request.POST.get('billing_address', shipping_address)
        payment_method = request.POST.get('payment_method')
        notes = request.POST.get('notes', '')
        
        # Calculate totals using Decimal
        subtotal = cart.total_price
        shipping_cost = Decimal('200.00')
        tax_rate = Decimal('0.14')
        tax = subtotal * tax_rate
        total_amount = subtotal + shipping_cost + tax
        
        # Generate order number (now properly shortened for QuickBooks)
        order_number = generate_order_number()
        
        # Create order with all the required fields
        order = Order.objects.create(
            user=request.user,
            order_number=order_number,  # Now using the shortened format
            first_name=first_name,
            last_name=last_name,
            email=email,
            phone=phone,
            shipping_address=shipping_address,
            billing_address=billing_address,
            payment_method=payment_method,
            notes=notes,
            subtotal=subtotal,
            shipping_cost=shipping_cost,
            tax_amount=tax,
            total_amount=total_amount,
            status='confirmed'  # Auto-confirm orders
        )
        
        # Create order items
        for cart_item in cart.items.all():
            OrderItem.objects.create(
                order=order,
                product=cart_item.product,
                quantity=cart_item.quantity,
                price=cart_item.product.price,
            )
        
        # Clear the cart
        cart.items.all().delete()
        
        # ===== CREATE QUICKBOOKS INVOICE AUTOMATICALLY =====
        # Using the new unified function that handles everything
        from quickbooks_sync.services import create_order_with_quickbooks_invoice
        
        quickbooks_result = None
        try:
            logger.info(f"Processing QuickBooks invoice for order #{order.order_number}")
            
            # Use the unified function that creates the invoice
            result = create_order_with_quickbooks_invoice(order)
            
            if result.get('success'):
                logger.info(f"✅ QuickBooks invoice created: {result.get('message')}")
                quickbooks_result = {
                    'created': True,
                    'invoice_number': result.get('invoice_number', 'N/A'),
                    'invoice_id': result.get('invoice_id', 'N/A'),
                    'message': result.get('message')
                }
            else:
                logger.warning(f"⚠️ QuickBooks invoice creation had issues: {result.get('message')}")
                quickbooks_result = {
                    'created': False,
                    'message': result.get('message', 'QuickBooks invoice creation failed')
                }
                
        except Exception as e:
            logger.error(f"Error creating QuickBooks invoice: {str(e)}")
            quickbooks_result = {
                'created': False,
                'message': f'QuickBooks sync error: {str(e)}'
            }
        
        # Store QuickBooks result in session
        request.session['quickbooks_invoice'] = quickbooks_result
        
        # Success message
        success_message = f'Order #{order.order_number} placed successfully!'
        if quickbooks_result and quickbooks_result.get('created'):
            success_message += f' Invoice #{quickbooks_result.get("invoice_number")} created in QuickBooks.'
        else:
            success_message += ' QuickBooks invoice will be created later.'
        
        messages.success(request, success_message)
        return redirect('orders:order_confirmation', order_id=order.id)
    
    # GET request - display checkout form
    # Calculate order summary for the template
    subtotal = cart.total_price
    shipping_cost = Decimal('200.00')
    tax_rate = Decimal('0.14')
    tax = subtotal * tax_rate
    total_amount = subtotal + shipping_cost + tax
    
    # Auto-fill form with user data
    user_profile = request.user
    initial_data = {
        'first_name': user_profile.first_name or user_profile.username,
        'last_name': user_profile.last_name or '',
        'email': user_profile.email or '',
        'phone': getattr(user_profile, 'phone_number', '') or getattr(user_profile, 'phone', '') or '',
    }
    
    # Check QuickBooks connection status for display
    from quickbooks_sync.services import check_quickbooks_connection
    qb_status = check_quickbooks_connection()
    
    context = {
        'cart': cart,
        'cart_items': cart.items.all(),
        'subtotal': subtotal,
        'shipping_cost': shipping_cost,
        'tax': tax,
        'total_amount': total_amount,
        'initial_data': initial_data,
        'quickbooks_connected': qb_status.get('connected', False),
        'quickbooks_message': qb_status.get('message', ''),
    }
    return render(request, 'orders/checkout.html', context)
# ... rest of your views ...

# ... rest of your views ...
# orders/views.py - Updated order_confirmation

@farmer_shop_restriction
@login_required
def order_confirmation(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    
    # Get QuickBooks invoice info from session
    quickbooks_info = request.session.pop('quickbooks_invoice', None)
    
    context = {
        'order': order,
        'quickbooks_info': quickbooks_info,
    }
    return render(request, 'orders/order_confirmation.html', context)

@login_required
def generate_invoice_pdf(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    
    # Render HTML template
    html_string = render_to_string('orders/invoice_pdf.html', {
        'order': order,
        'company': {
            'name': 'Veg Galore Africa',
            'address': 'Nairobi, Kenya',
            'phone': '+25406178795',
            'email': 'info@veggaloreafrica.com'
        }
    })
    
    # Generate PDF
    html = HTML(string=html_string)
    pdf_file = html.write_pdf()
    
    # Create response
    response = HttpResponse(pdf_file, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="invoice_{order.order_number}.pdf"'
    
    return response

def generate_order_number():
    """
    Generate a unique order number for QuickBooks compatibility.
    QuickBooks requires max 21 characters for DocNumber.
    Format: VGA + YYMMDD + 4-digit random = 13 characters
    """
    import random
    from django.utils import timezone
    from orders.models import Order
    
    # Use 2-digit year, 2-digit month, 2-digit day (6 chars)
    date_part = timezone.now().strftime('%y%m%d')  # e.g., 260812
    random_part = str(random.randint(1000, 9999))  # e.g., 0001
    
    # 3 + 6 + 4 = 13 characters (well within 21 char limit)
    order_number = f"VGA{date_part}{random_part}"
    
    # Check for uniqueness
    while Order.objects.filter(order_number=order_number).exists():
        random_part = str(random.randint(1000, 9999))
        order_number = f"VGA{date_part}{random_part}"
    
    return order_number

@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    context = {
        'orders': orders
    }
    return render(request, 'orders/order_history.html', context)


from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from .models import Order

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from .models import Order

@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    
    # Pagination
    paginator = Paginator(orders, 10)  # Show 10 orders per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'orders': page_obj,
    }
    return render(request, 'orders/order_history.html', context)

@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    context = {
        'order': order,
    }
    return render(request, 'orders/order_detail.html', context)

# orders/views.py (ensure this part is correct)
@user_passes_test(staff_required)
def admin_order_detail(request, order_id):
    order = get_object_or_404(Order.objects.select_related('user').prefetch_related('items'), id=order_id)
    
    if request.method == 'POST':
        # Handle status updates
        new_status = request.POST.get('status')
        tracking_number = request.POST.get('tracking_number')
        shipping_carrier = request.POST.get('shipping_carrier')
        estimated_delivery = request.POST.get('estimated_delivery')
        notes = request.POST.get('admin_notes')
        
        if new_status in dict(Order.STATUS_CHOICES):
            order.status = new_status
        
        if tracking_number:
            order.tracking_number = tracking_number
        
        if shipping_carrier:
            order.shipping_carrier = shipping_carrier
        
        if estimated_delivery:
            order.estimated_delivery = estimated_delivery
        
        if notes:
            order.notes = notes
        
        order.save()
        messages.success(request, f'Order #{order.order_number} updated successfully.')
        return redirect('admin_dashboard:order_detail', order_id=order.id)
    
    context = {
        'order': order,
    }
    return render(request, 'admin/order_detail.html', context)


# orders/views.py (add these views)
from django.contrib.auth.decorators import user_passes_test

def staff_required(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)

@user_passes_test(staff_required)
def order_management(request):
    orders = Order.objects.all().order_by('-created_at')
    
    # Filtering
    status_filter = request.GET.get('status')
    if status_filter:
        orders = orders.filter(status=status_filter)
    
    # Search
    search_query = request.GET.get('search')
    if search_query:
        orders = orders.filter(
            Q(order_number__icontains=search_query) |
            Q(user__username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(phone__icontains=search_query)
        )
    
    context = {
        'orders': orders,
        'status_filter': status_filter,
        'search_query': search_query or '',
    }
    return render(request, 'orders/order_management.html', context)

@user_passes_test(staff_required)
def update_order_status(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    
    if request.method == 'POST':
        new_status = request.POST.get('status')
        tracking_number = request.POST.get('tracking_number')
        shipping_carrier = request.POST.get('shipping_carrier')
        estimated_delivery = request.POST.get('estimated_delivery')
        
        if new_status in dict(Order.STATUS_CHOICES):
            order.status = new_status
            
            if tracking_number:
                order.tracking_number = tracking_number
            if shipping_carrier:
                order.shipping_carrier = shipping_carrier
            if estimated_delivery:
                try:
                    order.estimated_delivery = estimated_delivery
                except (ValueError, ValidationError):
                    pass  # Handle invalid date format
            
            order.save()
            messages.success(request, f'Order #{order.order_number} status updated to {order.get_status_display()}')
        else:
            messages.error(request, 'Invalid status selected')
        
        return redirect('orders:admin_order_management')
    
    return redirect('orders:admin_order_management')






# orders/views.py (add these views)
from django.contrib.auth.decorators import user_passes_test
from django.db.models import Count, Sum, Q
from datetime import datetime, timedelta
from decimal import Decimal


from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import user_passes_test
from django.contrib import messages
from django.utils import timezone
from django.db.models import Count, Sum, Q, F
from datetime import datetime, timedelta
from decimal import Decimal

# Import your models
from orders.models import Order, OrderItem
from farmers.models import Farmer, Harvest, FarmerProduct
from products.models import Product
from accounts.models import CustomUser

def staff_required(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)

@user_passes_test(staff_required)
def admin_dashboard(request):
    today = timezone.now().date()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    
    # Order statistics
    total_orders = Order.objects.count()
    today_orders = Order.objects.filter(created_at__date=today).count()
    
    # Revenue statistics
    total_revenue = Order.objects.aggregate(
        total=Sum('total_amount')
    )['total'] or Decimal('0')
    
    # Order status distribution
    status_counts = Order.objects.values('status').annotate(
        count=Count('id')
    ).order_by('-count')
    
    # Calculate percentages
    total_order_count = sum(item['count'] for item in status_counts)
    for item in status_counts:
        item['percentage'] = round((item['count'] / total_order_count) * 100, 1) if total_order_count > 0 else 0
    
    # Recent orders
    recent_orders = Order.objects.select_related('user').order_by('-created_at')[:5]
    
    # Top products
    top_products = OrderItem.objects.values(
        'product__name'
    ).annotate(
        total_sold=Sum('quantity'),
        total_revenue=Sum(F('price') * F('quantity'))
    ).order_by('-total_sold')[:5]
    
    # Pending orders (instead of orders needing approval)
    pending_orders = Order.objects.filter(status='pending').order_by('-created_at')[:5]
    
    # Farmer statistics
    total_farmers = Farmer.objects.count()
    recent_farmers = Farmer.objects.select_related('user').prefetch_related(
        'harvests', 'farmer_products'
    ).order_by('-created_at')[:5]
    
    # Harvest reminders
    upcoming_harvests = Harvest.objects.filter_upcoming()[:8]
    critical_harvests = Harvest.objects.filter_critical()
    
    # Additional farmer stats
    active_farmers = Farmer.objects.filter(
        harvests__harvest_date__gte=today
    ).distinct().count()
    verified_farmers = Farmer.objects.filter(is_verified=True).count()
    
    context = {
        # Order stats
        'total_orders': total_orders,
        'today_orders': today_orders,
        'total_revenue': total_revenue,
        'status_counts': status_counts,
        'recent_orders': recent_orders,
        'top_products': top_products,
        'pending_orders': pending_orders,
        
        # Farmer stats
        'total_farmers': total_farmers,
        'recent_farmers': recent_farmers,
        'active_farmers': active_farmers,
        'verified_farmers': verified_farmers,
        
        # Harvest stats
        'upcoming_harvests': upcoming_harvests,
        'critical_harvests': critical_harvests,
        'current_date': today,
    }
    
    return render(request, 'admin/dashboard.html', context)

@user_passes_test(staff_required)
def farmer_management(request):
    """Admin view to manage all farmers"""
    farmers = Farmer.objects.select_related('user').prefetch_related(
        'harvests', 'farmer_products'
    ).all()
    
    # Filter parameters
    status_filter = request.GET.get('status', 'all')
    search_query = request.GET.get('search', '')
    
    # Apply filters
    if status_filter == 'verified':
        farmers = farmers.filter(is_verified=True)
    elif status_filter == 'pending':
        farmers = farmers.filter(is_verified=False)
    
    if search_query:
        farmers = farmers.filter(
            Q(farm_name__icontains=search_query) |
            Q(user__email__icontains=search_query) |
            Q(location__icontains=search_query)
        )
    
    # Statistics
    total_farmers = farmers.count()
    verified_farmers = farmers.filter(is_verified=True).count()
    active_farmers = farmers.filter(
        harvests__harvest_date__gte=timezone.now().date()
    ).distinct().count()
    
    # Farmers with critical harvests
    farmers_with_critical = farmers.filter(
        harvests__in=Harvest.objects.filter_critical()
    ).distinct()
    
    context = {
        'farmers': farmers,
        'total_farmers': total_farmers,
        'verified_farmers': verified_farmers,
        'active_farmers': active_farmers,
        'farmers_with_critical': farmers_with_critical,
        'status_filter': status_filter,
        'search_query': search_query,
    }
    return render(request, 'admin/farmer_management.html', context)

@user_passes_test(staff_required)
def farmer_detail(request, farmer_id):
    """Admin view for individual farmer details"""
    farmer = get_object_or_404(Farmer.objects.select_related('user').prefetch_related(
        'harvests', 'farmer_products'
    ), id=farmer_id)
    
    # Get farmer's upcoming harvests
    upcoming_harvests = farmer.harvests.filter_upcoming()
    critical_harvests = farmer.harvests.filter_critical()
    overdue_harvests = farmer.harvests.filter_overdue()
    
    # Get farmer's products
    farmer_products = farmer.farmer_products.all()
    
    # Harvest statistics
    total_harvests = farmer.harvests.count()
    completed_harvests = farmer.harvests.filter(status='completed').count()
    
    context = {
        'farmer': farmer,
        'upcoming_harvests': upcoming_harvests,
        'critical_harvests': critical_harvests,
        'overdue_harvests': overdue_harvests,
        'farmer_products': farmer_products,
        'total_harvests': total_harvests,
        'completed_harvests': completed_harvests,
    }
    return render(request, 'admin/farmer_detail.html', context)

@user_passes_test(staff_required)
def verify_farmer(request, farmer_id):
    """Verify a farmer account"""
    farmer = get_object_or_404(Farmer, id=farmer_id)
    
    if request.method == 'POST':
        farmer.is_verified = True
        farmer.save()
        messages.success(request, f'Farmer {farmer.farm_name} has been verified successfully!')
    
    return redirect('admin_dashboard:farmer_management')

@user_passes_test(staff_required)
def harvest_management(request):
    """Admin view for harvest calendar and management"""
    # Filter parameters
    status_filter = request.GET.get('status', 'all')
    time_filter = request.GET.get('time', 'upcoming')
    farmer_filter = request.GET.get('farmer', '')
    
    # Base queryset - use Harvest.objects directly for custom manager methods
    harvests = Harvest.objects.select_related('farmer').all()
    
    # Apply status filter
    if status_filter != 'all':
        harvests = harvests.filter(status=status_filter)
    
    # Apply time filter - FIXED: Call manager methods on Harvest.objects, not on queryset
    if time_filter == 'critical':
        harvests = Harvest.objects.filter_critical()
    elif time_filter == 'upcoming':
        harvests = Harvest.objects.filter_upcoming()
    elif time_filter == 'overdue':
        harvests = Harvest.objects.filter_overdue()
    elif time_filter == 'completed':
        harvests = harvests.filter(status='completed')
    
    # Apply farmer filter to the results from manager methods
    if farmer_filter:
        harvests = harvests.filter(farmer_id=farmer_filter)
    
    # Apply status filter if needed (after manager methods)
    if status_filter != 'all':
        harvests = harvests.filter(status=status_filter)
    
    # Get all farmers for filter dropdown
    all_farmers = Farmer.objects.all()
    
    # Statistics - FIXED: Use Harvest.objects for manager methods
    total_upcoming = Harvest.objects.filter_upcoming().count()
    total_critical = Harvest.objects.filter_critical().count()
    total_overdue = Harvest.objects.filter_overdue().count()
    total_completed = Harvest.objects.filter(status='completed').count()
    
    # Harvests by status for the sidebar
    planned_harvests = harvests.filter(status='planned')
    in_progress_harvests = harvests.filter(status='in_progress')
    completed_harvests = harvests.filter(status='completed').order_by('-harvest_date')[:10]
    
    context = {
        'harvests': harvests,
        'all_farmers': all_farmers,
        'planned_harvests': planned_harvests,
        'in_progress_harvests': in_progress_harvests,
        'completed_harvests': completed_harvests,
        'total_upcoming': total_upcoming,
        'total_critical': total_critical,
        'total_overdue': total_overdue,
        'total_completed': total_completed,
        'status_filter': status_filter,
        'time_filter': time_filter,
        'farmer_filter': farmer_filter,
    }
    return render(request, 'admin/harvest_management.html', context)


@user_passes_test(staff_required)
def harvest_detail(request, harvest_id):
    """Admin view for individual harvest details"""
    harvest = get_object_or_404(Harvest.objects.select_related('farmer'), id=harvest_id)
    
    if request.method == 'POST':
        # Update harvest status
        new_status = request.POST.get('status')
        if new_status in dict(Harvest.STATUS_CHOICES):
            harvest.status = new_status
            harvest.save()
            messages.success(request, f'Harvest status updated to {harvest.get_status_display()}')
        return redirect('admin_dashboard:harvest_detail', harvest_id=harvest_id)
    
    context = {
        'harmer': harvest,
    }
    return render(request, 'admin/harvest_detail.html', context)

@user_passes_test(staff_required)
def update_harvest_status(request, harvest_id):
    """Update harvest status via AJAX or form"""
    harvest = get_object_or_404(Harvest, id=harvest_id)
    
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in dict(Harvest.STATUS_CHOICES):
            old_status = harvest.get_status_display()
            harvest.status = new_status
            harvest.save()
            messages.success(request, f'Harvest status changed from {old_status} to {harvest.get_status_display()}')
    
    return redirect('admin_dashboard:harvest_management')

@user_passes_test(staff_required)
def farmer_products(request, farmer_id=None):
    """Admin view for managing farmer products"""
    if farmer_id:
        farmer = get_object_or_404(Farmer, id=farmer_id)
        products = farmer.farmer_products.all()
    else:
        farmer = None
        products = FarmerProduct.objects.select_related('farmer').all()
    
    # Filter parameters
    availability_filter = request.GET.get('availability', 'all')
    search_query = request.GET.get('search', '')
    
    # Apply filters
    if availability_filter == 'available':
        products = products.filter(is_available=True)
    elif availability_filter == 'unavailable':
        products = products.filter(is_available=False)
    
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(variety__icontains=search_query) |
            Q(farmer__farm_name__icontains=search_query)
        )
    
    context = {
        'products': products,
        'farmer': farmer,
        'availability_filter': availability_filter,
        'search_query': search_query,
    }
    return render(request, 'admin/farmer_products.html', context)

@user_passes_test(staff_required)
def toggle_product_availability(request, product_id):
    """Toggle product availability"""
    product = get_object_or_404(FarmerProduct, id=product_id)
    
    if request.method == 'POST':
        product.is_available = not product.is_available
        product.save()
        status = "available" if product.is_available else "unavailable"
        messages.success(request, f'Product {product.name} is now {status}')
    
    return redirect('admin_dashboard:farmer_products')

@user_passes_test(staff_required)
def harvest_calendar(request):
    """Calendar view for all harvests"""
    # FIXED: Use Harvest.objects for manager method
    harvests = Harvest.objects.filter_upcoming()
    
    # Format for fullcalendar
    calendar_events = []
    for harvest in harvests:
        calendar_events.append({
            'title': f"{harvest.product_name} - {harvest.farmer.farm_name}",
            'start': harvest.harvest_date.isoformat(),
            'end': harvest.harvest_date.isoformat(),
            'className': f'harvest-event {harvest.status}',
            'extendedProps': {
                'farmer': harvest.farmer.farm_name,
                'volume': str(harvest.expected_volume),
                'location': harvest.location,
                'status': harvest.status,
            }
        })
    
    context = {
        'calendar_events': calendar_events,
    }
    return render(request, 'admin/harvest_calendar.html', context)

@user_passes_test(staff_required)
def farmer_reports(request):
    """Generate reports for farmers"""
    # Time period filter
    period = request.GET.get('period', 'month')
    
    if period == 'week':
        start_date = timezone.now().date() - timedelta(days=7)
    elif period == 'month':
        start_date = timezone.now().date() - timedelta(days=30)
    else:  # year
        start_date = timezone.now().date() - timedelta(days=365)
    
    # Farmer statistics
    farmer_stats = Farmer.objects.annotate(
        total_harvests=Count('harvests'),
        upcoming_harvests=Count('harvests', filter=Q(harvests__harvest_date__gte=timezone.now().date())),
        completed_harvests=Count('harvests', filter=Q(harvests__status='completed')),
        total_products=Count('farmer_products'),
        active_products=Count('farmer_products', filter=Q(farmer_products__is_available=True)),
    ).order_by('-total_harvests')
    
    # Harvest statistics by product
    harvest_by_product = Harvest.objects.values(
        'product_name'
    ).annotate(
        total_volume=Sum('expected_volume'),
        count=Count('id')
    ).order_by('-total_volume')
    
    # Farmer registration trend
    registration_trend = Farmer.objects.extra(
        select={'month': "DATE_FORMAT(created_at, '%%Y-%%m')"}
    ).values('month').annotate(
        count=Count('id')
    ).order_by('month')
    
    context = {
        'farmer_stats': farmer_stats,
        'harvest_by_product': harvest_by_product,
        'registration_trend': registration_trend,
        'period': period,
        'start_date': start_date,
    }
    return render(request, 'admin/farmer_reports.html', context)


def staff_required(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)

# orders/views.py (fix the admin_dashboard function)
@user_passes_test(staff_required)
def admin_dashboard(request):
    # Get statistics for the dashboard
    today = timezone.now().date()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    
    # Order statistics
    total_orders = Order.objects.count()
    today_orders = Order.objects.filter(created_at__date=today).count()
    week_orders = Order.objects.filter(created_at__date__gte=week_ago).count()
    month_orders = Order.objects.filter(created_at__date__gte=month_ago).count()
    
    # Revenue statistics - use annotation to calculate total from price and quantity
    total_revenue = Order.objects.aggregate(
        total=Sum('total_amount')
    )['total'] or Decimal('0')
    
    today_revenue = Order.objects.filter(created_at__date=today).aggregate(
        total=Sum('total_amount')
    )['total'] or Decimal('0')
    
    week_revenue = Order.objects.filter(created_at__date__gte=week_ago).aggregate(
        total=Sum('total_amount')
    )['total'] or Decimal('0')
    
    month_revenue = Order.objects.filter(created_at__date__gte=month_ago).aggregate(
        total=Sum('total_amount')
    )['total'] or Decimal('0')
    
    # Order status distribution
    status_counts = Order.objects.values('status').annotate(
        count=Count('id')
    ).order_by('-count')
    
    # Recent orders
    recent_orders = Order.objects.select_related('user').prefetch_related('items').order_by('-created_at')[:10]
    
    # Top products - FIXED: Use annotation to calculate total revenue
    top_products = OrderItem.objects.values(
        'product__name', 'product__category__name'
    ).annotate(
        total_sold=Sum('quantity'),
        total_revenue=Sum(F('price') * F('quantity'))  # Calculate revenue from price * quantity
    ).order_by('-total_sold')[:10]
    
    # Pending orders for approval
    pending_orders = Order.objects.filter(status='pending').order_by('-created_at')[:5]
    
    context = {
        'total_orders': total_orders,
        'today_orders': today_orders,
        'week_orders': week_orders,
        'month_orders': month_orders,
        'total_revenue': total_revenue,
        'today_revenue': today_revenue,
        'week_revenue': week_revenue,
        'month_revenue': month_revenue,
        'status_counts': status_counts,
        'recent_orders': recent_orders,
        'top_products': top_products,
        'pending_orders': pending_orders,
        'current_date': today,
    }
    return render(request, 'admin/dashboard.html', context)








# orders/views.py (update the admin_order_management function)
@user_passes_test(staff_required)
def admin_order_management(request):
    orders = Order.objects.all().order_by('-created_at')
    
    # Filtering by status instead of is_approved
    status_filter = request.GET.get('status')
    if status_filter:
        orders = orders.filter(status=status_filter)
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        orders = orders.filter(
            Q(order_number__icontains=search_query) |
            Q(user__username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(phone__icontains=search_query)
        )
    
    # Pagination
    paginator = Paginator(orders, 20)  # 20 orders per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'orders': page_obj,
        'status_filter': status_filter,
        'search_query': search_query or '',
        'status_choices': Order.STATUS_CHOICES,
    }
    return render(request, 'admin/order_management.html', context)

@user_passes_test(staff_required)
def admin_order_detail(request, order_id):
    order = get_object_or_404(Order.objects.select_related('user').prefetch_related('items'), id=order_id)
    
    if request.method == 'POST':
        # Handle status updates
        new_status = request.POST.get('status')
        tracking_number = request.POST.get('tracking_number')
        notes = request.POST.get('admin_notes')
        
        if new_status in dict(Order.STATUS_CHOICES):
            order.status = new_status
        
        if tracking_number:
            order.tracking_number = tracking_number
        
        if notes:
            order.notes = notes
        
        order.save()
        messages.success(request, f'Order #{order.order_number} updated successfully.')
        return redirect('admin:order_detail', order_id=order.id)
    
    context = {
        'order': order,
    }
    return render(request, 'admin/order_detail.html', context)

# orders/views.py (alternative fix)
@user_passes_test(staff_required)
def admin_generate_invoice(request, order_id):
    """Admin version of invoice generation"""
    order = get_object_or_404(Order, id=order_id)
    
    # Render HTML template
    html_string = render_to_string('orders/invoice_pdf.html', {
        'order': order,
        'company': {
            'name': 'Veg Galore Africa',
            'address': 'Nairobi, Kenya',
            'phone': '+25406178795',
            'email': 'info@veggaloreafrica.com'
        }
    })
    
    # Generate PDF
    html = HTML(string=html_string)
    pdf_file = html.write_pdf()
    
    # Create response
    response = HttpResponse(pdf_file, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="invoice_{order.order_number}.pdf"'
    
    return response

# orders/views.py (update the admin_reports function)
@user_passes_test(staff_required)
def admin_reports(request):
    """Reports dashboard with various report options"""
    # Get date range for default display (last 30 days)
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=30)
    
    # Get basic stats for the default period
    orders = Order.objects.filter(created_at__date__range=[start_date, end_date])
    total_orders = orders.count()
    total_revenue = orders.aggregate(total=Sum('total_amount'))['total'] or Decimal('0')
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'total_orders': total_orders,
        'total_revenue': total_revenue,
    }
    return render(request, 'admin/reports.html', context)


# orders/views.py (add these functions)
@user_passes_test(staff_required)
def export_orders_csv(request):
    import csv
    from django.http import HttpResponse
    from .models import Order
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="orders_export.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'Order Number', 'Customer Name', 'Email', 'Phone', 
        'Total Amount', 'Status', 'Payment Status', 'Created Date'
    ])
    
    orders = Order.objects.all()
    for order in orders:
        writer.writerow([
            order.order_number,
            f"{order.first_name} {order.last_name}",
            order.email,
            order.phone,
            order.total_amount,
            order.get_status_display(),
            'Paid' if order.payment_status else 'Pending',
            order.created_at.strftime('%Y-%m-%d %H:%M')
        ])
    
    return response

@user_passes_test(staff_required) 
def admin_product_management(request):
    # This would typically be in products app, but adding here for completeness
    from products.models import Product
    products = Product.objects.all()
    context = {'products': products}
    return render(request, 'admin/product_management.html', context)



# orders/views.py (add this function)
@user_passes_test(staff_required)
def generate_report(request):
    """Generate various reports based on parameters"""
    report_type = request.GET.get('type', 'sales')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    # Filter orders based on date range
    orders = Order.objects.all()
    if date_from:
        orders = orders.filter(created_at__date__gte=date_from)
    if date_to:
        orders = orders.filter(created_at__date__lte=date_to)
    
    context = {
        'report_type': report_type,
        'date_from': date_from,
        'date_to': date_to,
        'orders': orders,
        'total_orders': orders.count(),
        'total_revenue': orders.aggregate(total=Sum('total_amount'))['total'] or Decimal('0'),
    }
    
    return render(request, 'admin/report_output.html', context)



    # Remove or update the approve_order function since you don't have is_approved field
@user_passes_test(staff_required)
def confirm_order(request, order_id):
    """Mark order as confirmed instead of approved"""
    order = get_object_or_404(Order, id=order_id)
    
    if order.status == 'pending':
        order.status = 'confirmed'
        order.save()
        messages.success(request, f'Order #{order.order_number} confirmed successfully.')
    else:
        messages.error(request, f'Order #{order.order_number} cannot be confirmed in its current status.')
    
    return redirect('orders:admin_order_management')

@user_passes_test(staff_required)
def cancel_order(request, order_id):
    """Cancel an order"""
    order = get_object_or_404(Order, id=order_id)
    
    if order.status not in ['delivered', 'cancelled']:
        order.status = 'cancelled'
        order.save()
        messages.success(request, f'Order #{order.order_number} has been cancelled.')
    else:
        messages.error(request, f'Cannot cancel order in {order.get_status_display()} status.')
    
    return redirect('orders:admin_order_management')



# orders/views.py

from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.views.decorators.http import require_POST
from django.db import transaction
import json
from .forms import BulkOrderUploadForm


# orders/views.py - Replace the entire bulk_order_upload function


# orders/views.py - Update the bulk_order_upload function

# orders/views.py - Update the bulk_order_upload function

from decimal import Decimal  # Make sure this is imported at the top

# orders/views.py - Fix the bulk_order_upload function

# orders/views.py - Simplified bulk_order_upload without utility functions

# orders/views.py - Update bulk_order_upload function with debugging

from django.core.exceptions import ValidationError
import traceback

@login_required
def bulk_order_upload(request):
    """View for customers to upload their own bulk orders"""
    
    if request.method == 'POST':
        form = BulkOrderUploadForm(request.POST, request.FILES)
        
        if form.is_valid():
            try:
                df = form.cleaned_data['dataframe']
                customer = request.user
                
                orders_created = []
                errors = []
                products_not_found = []
                
                print(f"DEBUG: Processing bulk upload for {customer.email}")
                print(f"DEBUG: DataFrame shape: {df.shape}")
                print(f"DEBUG: DataFrame columns: {df.columns.tolist()}")
                
                # Safely get customer attributes
                phone = getattr(customer, 'phone_number', '') or getattr(customer, 'phone', '') or ''
                shipping_address = getattr(customer, 'shipping_address', '') or ''
                billing_address = getattr(customer, 'billing_address', '') or shipping_address
                
                print(f"DEBUG: Customer info - Phone: {phone}, Shipping: {shipping_address}")
                
                # Create order for the customer
                order_number = generate_order_number()
                print(f"DEBUG: Generated order number: {order_number}")
                
                order = Order.objects.create(
                    user=customer,
                    order_number=order_number,
                    first_name=customer.first_name or customer.username,
                    last_name=customer.last_name or '',
                    email=customer.email,
                    phone=phone,
                    shipping_address=shipping_address,
                    billing_address=billing_address,
                    payment_method='mpesa',
                    notes=form.cleaned_data.get('notes', '') + "\nCreated via bulk upload",
                    status='pending'
                )
                
                print(f"DEBUG: Order created with ID: {order.id}")
                
                # Add all items to this order
                items_added = 0
                for index, row in df.iterrows():
                    try:
                        product_name = str(row['product_name']).strip()
                        print(f"DEBUG: Processing row {index+2}: Product: '{product_name}'")
                        
                        # Find product - try multiple strategies
                        product = None
                        
                        # Strategy 1: Exact match (case-insensitive)
                        try:
                            product = Product.objects.get(name__iexact=product_name)
                            print(f"DEBUG: Found product via exact match: {product.name}")
                        except Product.DoesNotExist:
                            pass
                        
                        # Strategy 2: Contains match
                        if not product:
                            products = Product.objects.filter(name__icontains=product_name)
                            if products.exists():
                                product = products.first()
                                print(f"DEBUG: Found product via contains match: {product.name}")
                        
                        # Strategy 3: Try with parentheses/extra text removed
                        if not product and '(' in product_name:
                            base_name = product_name.split('(')[0].strip()
                            products = Product.objects.filter(name__icontains=base_name)
                            if products.exists():
                                product = products.first()
                                print(f"DEBUG: Found product via base name: {product.name}")
                        
                        if not product:
                            products_not_found.append(product_name)
                            error_msg = f"Row {index+2}: Product not found: '{product_name}'"
                            errors.append(error_msg)
                            print(f"DEBUG: {error_msg}")
                            continue
                        
                        # Validate quantity
                        try:
                            quantity = int(float(row['quantity']))
                            if quantity <= 0:
                                error_msg = f"Row {index+2}: Quantity must be positive (got {quantity})"
                                errors.append(error_msg)
                                print(f"DEBUG: {error_msg}")
                                continue
                        except (ValueError, TypeError) as e:
                            error_msg = f"Row {index+2}: Invalid quantity: {row['quantity']}"
                            errors.append(error_msg)
                            print(f"DEBUG: {error_msg}")
                            continue
                        
                        # Check inventory
                        if hasattr(product, 'inventory'):
                            if product.inventory.quantity < quantity:
                                error_msg = f"Row {index+2}: Only {product.inventory.quantity} units available of {product.name} (requested {quantity})"
                                errors.append(error_msg)
                                print(f"DEBUG: {error_msg}")
                                continue
                        
                        # Create order item
                        OrderItem.objects.create(
                            order=order,
                            product=product,
                            quantity=quantity,
                            price=product.price
                        )
                        items_added += 1
                        print(f"DEBUG: Added item: {product.name} x {quantity}")
                        
                    except Exception as e:
                        error_msg = f"Row {index+2}: Error: {str(e)}"
                        errors.append(error_msg)
                        print(f"DEBUG: {error_msg}")
                        traceback.print_exc()
                
                print(f"DEBUG: Total items added: {items_added}")
                
                # Update order totals
                if items_added > 0:
                    from decimal import Decimal
                    
                    # Calculate subtotal
                    subtotal = sum(item.total_price for item in order.items.all())
                    print(f"DEBUG: Subtotal: {subtotal}")
                    
                    # Ensure subtotal is Decimal
                    if not isinstance(subtotal, Decimal):
                        subtotal = Decimal(str(subtotal))
                    
                    # Calculate tax (16% VAT)
                    tax_rate = Decimal('0.16')
                    tax_amount = subtotal * tax_rate
                    
                    # Shipping cost
                    shipping_cost = Decimal('0.00')
                    
                    # Total amount
                    total_amount = subtotal + shipping_cost + tax_amount
                    
                    print(f"DEBUG: Tax: {tax_amount}, Total: {total_amount}")
                    
                    # Update order
                    order.subtotal = subtotal
                    order.shipping_cost = shipping_cost
                    order.tax_amount = tax_amount
                    order.total_amount = total_amount
                    order.save()
                    
                    orders_created.append(order)
                    
                    # Success message
                    messages.success(
                        request, 
                        f"Order #{order.order_number} created successfully with {items_added} items. Total: KES {total_amount:.2f}"
                    )
                    
                    # Warning messages
                    if errors:
                        messages.warning(
                            request,
                            f"{len(errors)} warnings occurred during processing."
                        )
                    
                    if products_not_found:
                        unique_not_found = list(set(products_not_found))[:3]
                        messages.warning(
                            request,
                            f"Some products were not found: {', '.join(unique_not_found)}"
                            + (f" and {len(set(products_not_found))-3} more..." if len(set(products_not_found)) > 3 else "")
                        )
                    
                    # Store results in session
                    request.session['bulk_upload_results'] = {
                        'orders_created': [order.id],
                        'errors': errors[:10],
                        'products_not_found': list(set(products_not_found)),
                        'total_orders': 1,
                    }
                    
                    print(f"DEBUG: Redirecting to results page")
                    return redirect('orders:bulk_upload_results')
                else:
                    order.delete()
                    messages.error(request, "No valid products were added to the order. Please check your file and try again.")
                    print(f"DEBUG: No items added, order deleted")
                
            except Exception as e:
                messages.error(request, f"Error processing bulk order: {str(e)}")
                print(f"DEBUG: Exception in bulk order processing: {str(e)}")
                traceback.print_exc()
        else:
            messages.error(request, "Please fix the errors in the form")
            print(f"DEBUG: Form errors: {form.errors}")
    else:
        form = BulkOrderUploadForm()
    
    # Get recent products for reference
    recent_products = Product.objects.filter(is_active=True).select_related('inventory')[:10]
    
    # Also get product names for debugging
    all_product_names = list(Product.objects.filter(is_active=True).values_list('name', flat=True))
    print(f"DEBUG: Available products: {all_product_names[:10]}...")
    
    return render(request, 'orders/bulk_upload.html', {
        'form': form,
        'recent_products': recent_products,
        'is_customer_self_service': True,
        'all_product_names': all_product_names[:20],  # For debugging in template
    })

# Add this function to your views.py if not already there

import random
import string
from datetime import datetime

def generate_order_number():
    """Generate unique order number"""
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_str = ''.join(random.choices(string.digits, k=4))
    return f"VGA{timestamp}{random_str}"

def bulk_upload_results(request):
    """Display results of bulk upload"""
    results = request.session.get('bulk_upload_results', {})
    
    orders = Order.objects.filter(id__in=results.get('orders_created', []))
    
    return render(request, 'orders/bulk_upload_results.html', {
        'orders': orders,
        'errors': results.get('errors', []),
        'products_not_found': results.get('products_not_found', []),
        'total_orders': results.get('total_orders', 0),
    })


def bulk_upload_results(request):
    """Show results of bulk upload"""
    results = request.session.get('bulk_order_result', {})
    
    orders = Order.objects.filter(id__in=results.get('orders', []))
    
    return render(request, 'orders/bulk_upload_results.html', {
        'orders': orders,
        'errors': results.get('errors', []),
        'products_not_found': results.get('products_not_found', []),
    })


def download_bulk_order_template(request):
    """Download a template CSV/Excel file for bulk orders"""
    import csv
    from django.http import HttpResponse
    
    # Create a CSV template
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="bulk_order_template.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['product_name', 'quantity', 'customer_email', 'notes'])
    writer.writerow(['Tomatoes', '10', 'customer@example.com', 'Fresh red tomatoes'])
    writer.writerow(['Onions', '5', 'customer@example.com', ''])
    writer.writerow(['Kale', '3', 'another@example.com', 'Organic kale'])
    
    return response


# orders/views.py - Update quick_bulk_order function

@login_required
def quick_bulk_order(request):
    """Quick bulk order entry for customers"""
    
    if request.method == 'POST':
        products_data = request.POST.get('products_data', '')
        notes = request.POST.get('notes', '')
        
        if not products_data.strip():
            messages.error(request, "Please enter at least one product")
            return redirect('orders:quick_bulk_order')
        
        customer = request.user  # Current logged-in customer
        
        try:
            # Safely get customer attributes with fallbacks
            phone = getattr(customer, 'phone_number', '') or getattr(customer, 'phone', '') or ''
            shipping_address = getattr(customer, 'shipping_address', '') or ''
            billing_address = getattr(customer, 'billing_address', '') or ''
            
            # Create order
            order = Order.objects.create(
                user=customer,
                order_number=generate_order_number(),
                first_name=customer.first_name or customer.username,
                last_name=customer.last_name or '',
                email=customer.email,
                phone=phone,
                shipping_address=shipping_address,
                billing_address=billing_address,
                payment_method='mpesa',
                notes=notes + '\nCreated via quick bulk order',
                status='pending'
            )
            
            # Parse products data (format: "product1:5, product2:3" or one per line)
            items_added = 0
            errors = []
            
            # Handle both comma-separated and line-separated formats
            if '\n' in products_data:
                lines = products_data.split('\n')
            else:
                lines = products_data.split(',')
            
            for line in lines:
                line = line.strip()
                if ':' in line:
                    try:
                        product_name, quantity_str = line.split(':', 1)
                        product_name = product_name.strip()
                        quantity = int(quantity_str.strip())
                        
                        # Find product
                        product = Product.objects.filter(
                            name__icontains=product_name
                        ).first()
                        
                        if product and quantity > 0:
                            # Check inventory
                            if hasattr(product, 'inventory'):
                                if product.inventory.quantity < quantity:
                                    errors.append(f"Insufficient stock for {product.name}: only {product.inventory.quantity} available")
                                    continue
                            
                            OrderItem.objects.create(
                                order=order,
                                product=product,
                                quantity=quantity,
                                price=product.price
                            )
                            items_added += 1
                        else:
                            errors.append(f"Product not found: {product_name}")
                            
                    except (ValueError, Product.DoesNotExist):
                        errors.append(f"Invalid format or product: {line}")
                        continue
            
            if items_added > 0:
                # Update order totals
                subtotal = sum(item.total_price for item in order.items.all())
                order.subtotal = subtotal
                order.shipping_cost = 0
                order.tax_amount = subtotal * 0.16
                order.total_amount = subtotal + order.shipping_cost + order.tax_amount
                order.save()
                
                messages.success(request, f"Order #{order.order_number} created with {items_added} items")
                
                if errors:
                    messages.warning(request, f"Some items could not be added: {', '.join(errors[:3])}")
                
                return redirect('orders:order_confirmation', order_id=order.id)
            else:
                order.delete()
                error_msg = "No valid products were found. " + ("Errors: " + ', '.join(errors[:3]) if errors else "")
                messages.error(request, error_msg)
                return redirect('orders:quick_bulk_order')
            
        except Exception as e:
            messages.error(request, f"Error creating order: {str(e)}")
    
    # GET request - show the form
    products = Product.objects.filter(is_active=True).select_related('category', 'inventory')[:20]
    
    return render(request, 'orders/quick_bulk_order.html', {
        'products': products,
        'is_customer_self_service': True,  # Flag to modify template
    })

@require_POST

def search_products_ajax(request):
    """AJAX endpoint for product search in bulk order"""
    query = request.POST.get('query', '')
    
    products = Product.objects.filter(
        Q(name__icontains=query) |
        Q(variety__icontains=query)
    ).filter(is_active=True)[:10]
    
    results = []
    for product in products:
        results.append({
            'id': product.id,
            'name': product.get_full_name(),
            'price': str(product.price),
            'unit': product.unit,
            'available': product.inventory.quantity if hasattr(product, 'inventory') else 0
        })
    
    return JsonResponse({'products': results})

def create_bulk_order_template(request):
    """Create a template for frequently ordered items"""
    if request.method == 'POST':
        name = request.POST.get('name')
        product_ids = request.POST.getlist('products[]')
        quantities = request.POST.getlist('quantities[]')
        
        template = BulkOrderTemplate.objects.create(
            name=name,
            description=request.POST.get('description', ''),
            created_by=request.user
        )
        
        for product_id, quantity in zip(product_ids, quantities):
            try:
                product = Product.objects.get(id=product_id)
                BulkOrderItem.objects.create(
                    template=template,
                    product=product,
                    quantity=int(quantity)
                )
            except (Product.DoesNotExist, ValueError):
                continue
        
        messages.success(request, f"Template '{name}' created successfully")
        return redirect('orders:bulk_order_templates')
    
    products = Product.objects.filter(is_active=True)
    return render(request, 'orders/create_template.html', {'products': products})


def use_bulk_order_template(request, template_id):
    """Use an existing template to create orders"""
    template = get_object_or_404(BulkOrderTemplate, id=template_id)
    
    if request.method == 'POST':
        customer_id = request.POST.get('customer')
        multiplier = float(request.POST.get('multiplier', 1))
        
        try:
            customer = CustomUser.objects.get(id=customer_id)
            
            # Create order
            order = Order.objects.create(
                user=customer,
                order_number=generate_order_number(),
                first_name=customer.first_name or customer.username,
                last_name=customer.last_name or '',
                email=customer.email,
                phone_number=customer.phone_number or '',
                shipping_address=customer.shipping_address or '',
                billing_address=customer.billing_address or '',
                payment_method='mpesa',
                notes=f"Created from template: {template.name}",
                status='confirmed'
            )
            
            # Add template items to order
            for template_item in template.items.all():
                adjusted_quantity = int(template_item.quantity * multiplier)
                
                OrderItem.objects.create(
                    order=order,
                    product=template_item.product,
                    quantity=adjusted_quantity,
                    price=template_item.product.price
                )
            
            messages.success(request, f"Order created from template: {template.name}")
            return redirect('orders:order_detail', order_id=order.id)
            
        except Exception as e:
            messages.error(request, f"Error creating order: {str(e)}")
    
    customers = CustomUser.objects.filter(
        user_type__in=['Hotel', 'restaurant', 'hospital', 'school/Institution', 
                      'ngo/organization', 'Vegetable stores/supermarkets']
    )
    
    return render(request, 'orders/use_template.html', {
        'template': template,
        'customers': customers
    })