# orders/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from .models import Cart, CartItem, Order, OrderItem
from products.models import Product
import random
import string
from django.contrib.auth.decorators import user_passes_test
from django.db.models import F

from django.contrib.auth.decorators import user_passes_test

def staff_required(user):
    return user.is_staff

@login_required
def cart_view(request):
    cart, created = Cart.objects.get_or_create(user=request.user)
    context = {
        'cart': cart,
        'cart_items': cart.items.all()
    }
    return render(request, 'orders/cart.html', context)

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
        
        # Calculate totals using Decimal throughout
        subtotal = cart.total_price
        shipping_cost = Decimal('200.00')
        tax_rate = Decimal('0.14')
        tax = subtotal * tax_rate
        total_amount = subtotal + shipping_cost + tax
        
        # Create order with all the required fields
        order = Order.objects.create(
            user=request.user,
            order_number=generate_order_number(),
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
            status='pending'
        )
        
        # Create order items (don't try to set total_price as it's a property)
        for cart_item in cart.items.all():
            OrderItem.objects.create(
                order=order,
                product=cart_item.product,
                quantity=cart_item.quantity,
                price=cart_item.product.price,  # Set price, not total_price
                # total_price is calculated automatically by the property
            )
        
        # Clear the cart
        cart.items.all().delete()
        
        messages.success(request, f'Order #{order.order_number} placed successfully!')
        return redirect('orders:order_confirmation', order_id=order.id)
    
    # Calculate order summary for the template
    subtotal = cart.total_price
    shipping_cost = Decimal('200.00')
    tax_rate = Decimal('0.14')
    tax = subtotal * tax_rate
    total_amount = subtotal + shipping_cost + tax
    
    # Pre-fill form with user data if available
    initial_data = {}
    if request.user.is_authenticated:
        initial_data = {
            'first_name': request.user.first_name,
            'last_name': request.user.last_name,
            'email': request.user.email,
        }
    
    context = {
        'cart': cart,
        'cart_items': cart.items.all(),
        'subtotal': subtotal,
        'shipping_cost': shipping_cost,
        'tax': tax,
        'total_amount': total_amount,
        'initial_data': initial_data,
    }
    return render(request, 'orders/checkout.html', context)

# ... rest of your views ...

# ... rest of your views ...

@login_required
def order_confirmation(request, order_id):
    order = get_object_or_404(Order, id=order_id, user=request.user)
    context = {
        'order': order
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
    return f"VGA{timezone.now().strftime('%Y%m%d')}{random.randint(1000, 9999)}"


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
                order.estimated_delivery = estimated_delivery
            
            order.save()
            messages.success(request, f'Order #{order.order_number} status updated to {order.get_status_display()}')
        
        return redirect('orders:order_management')
    
    return redirect('orders:order_management')

@user_passes_test(staff_required)
def approve_order(request, order_id):
    order = get_object_or_404(Order, id=order_id)
    
    if order.can_be_approved:
        order.is_approved = True
        order.approved_by = request.user
        order.approved_at = timezone.now()
        order.status = 'confirmed'
        order.save()
        messages.success(request, f'Order #{order.order_number} approved successfully.')
    else:
        messages.error(request, f'Order #{order.order_number} cannot be approved.')
    
    return redirect('orders:order_management')



# orders/views.py (add these views)
from django.contrib.auth.decorators import user_passes_test
from django.db.models import Count, Sum, Q
from datetime import datetime, timedelta
from decimal import Decimal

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
    orders = Order.objects.select_related('user').prefetch_related('items').all()
    
    # Filtering
    status_filter = request.GET.get('status')
    if status_filter:
        orders = orders.filter(status=status_filter)
    
    payment_status_filter = request.GET.get('payment_status')
    if payment_status_filter:
        orders = orders.filter(payment_status=(payment_status_filter == 'paid'))
    
    # Approval status filter
    approval_status = request.GET.get('approval_status')
    if approval_status == 'approved':
        orders = orders.filter(is_approved=True)
    elif approval_status == 'pending_approval':
        orders = orders.filter(is_approved=False, status='pending')
    
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    if date_from:
        orders = orders.filter(created_at__date__gte=date_from)
    if date_to:
        orders = orders.filter(created_at__date__lte=date_to)
    
    search = request.GET.get('search')
    if search:
        orders = orders.filter(
            Q(order_number__icontains=search) |
            Q(user__username__icontains=search) |
            Q(first_name__icontains=search) |
            Q(last_name__icontains=search) |
            Q(email__icontains=search) |
            Q(phone__icontains=search)
        )
    
    # Count pending approvals
    pending_approval_count = Order.objects.filter(is_approved=False, status='pending').count()
    
    # Pagination
    paginator = Paginator(orders, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'orders': page_obj,
        'status_filter': status_filter,
        'payment_status_filter': payment_status_filter,
        'date_from': date_from,
        'date_to': date_to,
        'search_query': search,
        'pending_approval_count': pending_approval_count,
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