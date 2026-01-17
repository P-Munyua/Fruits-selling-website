from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.db.models import Q, F, Sum, Count, Avg
from django.core.paginator import Paginator
from django.http import JsonResponse
from .models import Product, Category, Inventory
from .forms import ProductForm, PurchaseForm, PurchaseItemFormSet, SupplierForm
from .models import Supplier
from .models import Purchase, PurchaseItem
from accounts.decorators import farmer_shop_restriction



def staff_required(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)

@farmer_shop_restriction
@login_required
def shop(request):
    products = Product.objects.filter(is_active=True).select_related('category', 'inventory')
    categories = Category.objects.filter(is_active=True)
    
    # Filter by category if provided
    category_slug = request.GET.get('category')
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug, is_active=True)
        products = products.filter(category=category)
        selected_category = category_slug
    else:
        selected_category = None
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(category__name__icontains=search_query) |
            Q(variety__icontains=search_query)
        )
    
    # Filter by price range
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    if min_price:
        products = products.filter(price__gte=min_price)
    if max_price:
        products = products.filter(price__lte=max_price)
    
    # Sorting
    sort_by = request.GET.get('sort_by', 'name')
    if sort_by == 'price_low':
        products = products.order_by('price')
    elif sort_by == 'price_high':
        products = products.order_by('-price')
    elif sort_by == 'newest':
        products = products.order_by('-created_at')
    elif sort_by == 'name':
        products = products.order_by('name')
    
    # Pagination
    paginator = Paginator(products, 12)  # Show 12 products per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'products': page_obj,
        'categories': categories,
        'selected_category': selected_category,
        'search_query': search_query,
        'min_price': min_price,
        'max_price': max_price,
        'sort_by': sort_by,
    }
    return render(request, 'products/shop.html', context)

@farmer_shop_restriction
@login_required
def product_detail(request, product_id):
    product = get_object_or_404(
        Product.objects.select_related('category', 'inventory', 'farmer'), 
        id=product_id, 
        is_active=True
    )
    
    related_products = Product.objects.filter(
        category=product.category, 
        is_active=True
    ).exclude(id=product_id).select_related('inventory')[:4]
    
    # Check inventory
    in_stock = True
    if hasattr(product, 'inventory'):
        in_stock = not product.inventory.is_out_of_stock()
    
    context = {
        'product': product,
        'related_products': related_products,
        'in_stock': in_stock,
    }
    return render(request, 'products/product_detail.html', context)

@farmer_shop_restriction
def category(request, category_slug):
    category = get_object_or_404(Category, slug=category_slug, is_active=True)
    products = Product.objects.filter(category=category, is_active=True).select_related('inventory')
    
    # Pagination
    paginator = Paginator(products, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'category': category,
        'products': page_obj,
    }
    return render(request, 'products/category.html', context)

@farmer_shop_restriction
@login_required
def wishlist(request):
    # This will be implemented with user authentication
    return render(request, 'products/wishlist.html')

@farmer_shop_restriction
@login_required
def toggle_wishlist(request, product_id):
    if request.method == 'POST':
        product = get_object_or_404(Product, id=product_id)
        # Simple wishlist implementation - you might want to use a Wishlist model
        # For now, we'll just return a JSON response
        added = True  # This would be your actual wishlist logic
        
        return JsonResponse({
            'added': added,
            'message': 'Product added to wishlist!' if added else 'Product removed from wishlist!'
        })
    return JsonResponse({'error': 'Invalid request'}, status=400)


def sample_product(request):
    # Redirect to the first product or a specific product
    try:
        first_product = Product.objects.filter(is_active=True).first()
        if first_product:
            return redirect('products:product_detail', product_id=first_product.id)
    except:
        pass
    return redirect('products:shop')

@farmer_shop_restriction
@login_required
def product_list(request):
    products = Product.objects.filter(is_active=True).select_related('inventory')
    context = {
        'products': products,
    }
    return render(request, 'products/product_list.html', context)

@farmer_shop_restriction
@user_passes_test(staff_required, login_url='/accounts/login/')
def add_product(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            # If you have an added_by field, uncomment the next line
            # product.added_by = request.user
            product.save()
            
            # Create inventory record for the new product
            Inventory.objects.create(product=product, quantity=0)
            
            messages.success(request, f'Product "{product.get_full_name()}" added successfully!')
            return redirect('products:product_detail', product_id=product.id)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = ProductForm()
    
    context = {
        'form': form,
    }
    return render(request, 'products/add_product.html', context)


import pandas as pd
import os
from django.core.files import File
from django.shortcuts import render, redirect
from django.contrib import messages
from django.conf import settings

@user_passes_test(staff_required, login_url='/accounts/login/')
def mass_upload_products(request):
    if request.method == 'POST' and request.FILES.get('csv_file'):
        csv_file = request.FILES['csv_file']
        images_files = request.FILES.getlist('product_images')
        
        try:
            # Save uploaded images temporarily
            image_mapping = {}
            for image_file in images_files:
                image_mapping[image_file.name] = image_file
            
            # Read CSV
            df = pd.read_csv(csv_file)
            success_count = 0
            error_count = 0
            
            for index, row in df.iterrows():
                try:
                    # Get or create category
                    category, created = Category.objects.get_or_create(
                        name=row['category'],
                        defaults={'description': f'{row["category"]} category'}
                    )
                    
                    # Create product
                    product = Product(
                        name=row['name'],
                        category=category,
                        description=row.get('description', ''),
                        price=row['price'],
                        unit=row['unit'],
                        unit_weight=row.get('unit_weight', ''),
                        variety=row.get('variety', ''),
                        origin=row.get('origin', ''),
                        is_active=True
                    )
                    
                    # Handle image
                    image_filename = row.get('image_filename')
                    if image_filename and image_filename in image_mapping:
                        product.image.save(
                            image_filename, 
                            image_mapping[image_filename],
                            save=False
                        )
                    
                    product.save()
                    
                    # Create inventory
                    Inventory.objects.create(
                        product=product,
                        quantity=row.get('quantity', 0),
                        low_stock_threshold=row.get('low_stock_threshold', 10)
                    )
                    
                    success_count += 1
                    
                except Exception as e:
                    error_count += 1
                    messages.error(request, f'Error with {row.get("name", "unknown")}: {str(e)}')
            
            messages.success(request, f'Successfully imported {success_count} products. Errors: {error_count}')
            return redirect('products:product_list')
            
        except Exception as e:
            messages.error(request, f'Error processing upload: {str(e)}')
    
    return render(request, 'products/mass_upload.html')


import csv
from django.http import HttpResponse

def download_template(request):
    # Create CSV template
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="product_upload_template.csv"'
    
    writer = csv.writer(response)
    writer.writerow([
        'name', 'category', 'description', 'price', 'unit', 
        'unit_weight', 'variety', 'origin', 'image_filename', 'quantity'
    ])
    
    # Add sample rows
    writer.writerow([
        'Arrow Roots Washed', 'Root Vegetables', 'Fresh washed arrow roots', 
        '150.00', 'kg', '1KG', 'WASHED', 'Local', 'arrow_roots_washed.jpg', '100'
    ])
    writer.writerow([
        'Bell Peppers Green', 'Vegetables', 'Fresh green bell peppers', 
        '100.00', 'kg', '1KG', 'GREEN', 'Local', 'bell_pepper_green.jpg', '75'
    ])
    
    return response




# ===== PURCHASE AND INVENTORY MANAGEMENT =====

@farmer_shop_restriction
@user_passes_test(staff_required, login_url='/accounts/login/')
def purchase_list(request):
    purchases = Purchase.objects.all().select_related('supplier').order_by('-purchase_date')
    
    # Filter by date range
    start_date = request.GET.get('start_date')
    end_date = request.GET.get('end_date')
    if start_date:
        purchases = purchases.filter(purchase_date__gte=start_date)
    if end_date:
        purchases = purchases.filter(purchase_date__lte=end_date)
    
    # Pagination
    paginator = Paginator(purchases, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'purchases': page_obj,
        'start_date': start_date,
        'end_date': end_date,
    }
    return render(request, 'products/purchase_list.html', context)

@farmer_shop_restriction
@user_passes_test(staff_required, login_url='/accounts/login/')
def create_purchase(request):
    if request.method == 'POST':
        form = PurchaseForm(request.POST)
        formset = PurchaseItemFormSet(request.POST)
        
        if form.is_valid() and formset.is_valid():
            purchase = form.save(commit=False)
            purchase.created_by = request.user
            purchase.save()
            
            # Save purchase items
            instances = formset.save(commit=False)
            for instance in instances:
                instance.purchase = purchase
                instance.save()
                
                # Update inventory
                product = instance.product
                if hasattr(product, 'inventory'):
                    product.inventory.quantity += instance.quantity
                    product.inventory.save()
                else:
                    # Create inventory if it doesn't exist
                    Inventory.objects.create(product=product, quantity=instance.quantity)
            
            messages.success(request, f'Purchase #{purchase.id} created successfully! Inventory updated.')
            return redirect('products:purchase_detail', purchase_id=purchase.id)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = PurchaseForm()
        formset = PurchaseItemFormSet(queryset=PurchaseItem.objects.none())
    
    context = {
        'form': form,
        'formset': formset,
    }
    return render(request, 'products/create_purchase.html', context)

@farmer_shop_restriction
@user_passes_test(staff_required, login_url='/accounts/login/')
def purchase_detail(request, purchase_id):
    purchase = get_object_or_404(Purchase.objects.select_related('supplier', 'created_by'), id=purchase_id)
    items = purchase.items.select_related('product', 'product__inventory')
    
    context = {
        'purchase': purchase,
        'items': items,
    }
    return render(request, 'products/purchase_detail.html', context)

@farmer_shop_restriction
@user_passes_test(staff_required, login_url='/accounts/login/')
def inventory_dashboard(request):
    # Low stock items
    low_stock_items = Inventory.objects.filter(
        quantity__lte=F('low_stock_threshold')
    ).select_related('product').order_by('quantity')
    
    # Out of stock items
    out_of_stock_items = Inventory.objects.filter(quantity=0).select_related('product')
    
    # Inventory summary
    total_products = Product.objects.filter(is_active=True).count()
    total_value = Inventory.objects.aggregate(
        total_value=Sum(F('product__price') * F('quantity'))
    )['total_value'] or 0
    
    # Recent purchases
    recent_purchases = Purchase.objects.all().select_related('supplier').order_by('-purchase_date')[:5]
    
    context = {
        'low_stock_items': low_stock_items,
        'out_of_stock_items': out_of_stock_items,
        'total_products': total_products,
        'total_value': total_value,
        'recent_purchases': recent_purchases,
    }
    return render(request, 'products/inventory_dashboard.html', context)

@farmer_shop_restriction
@user_passes_test(staff_required, login_url='/accounts/login/')
def update_inventory(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    inventory = get_object_or_404(Inventory, product=product)
    
    if request.method == 'POST':
        new_quantity = request.POST.get('quantity')
        try:
            old_quantity = inventory.quantity
            inventory.quantity = int(new_quantity)
            inventory.save()
            
            messages.success(request, f'Inventory for {product.get_full_name()} updated from {old_quantity} to {new_quantity}')
            return redirect('products:inventory_dashboard')
        except ValueError:
            messages.error(request, 'Please enter a valid quantity')
    
    context = {
        'product': product,
        'inventory': inventory,
    }
    return render(request, 'products/update_inventory.html', context)

@farmer_shop_restriction
@user_passes_test(staff_required, login_url='/accounts/login/')
def adjust_inventory(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    inventory = get_object_or_404(Inventory, product=product)
    
    if request.method == 'POST':
        adjustment_type = request.POST.get('adjustment_type')  # 'add' or 'remove'
        quantity = request.POST.get('quantity')
        reason = request.POST.get('reason', '')
        
        try:
            quantity = int(quantity)
            if adjustment_type == 'add':
                inventory.quantity += quantity
                action = 'added'
            else:
                if inventory.quantity >= quantity:
                    inventory.quantity -= quantity
                    action = 'removed'
                else:
                    messages.error(request, 'Cannot remove more than available quantity')
                    return redirect('products:inventory_dashboard')
            
            inventory.save()
            
            # Log the adjustment (you could create an InventoryAdjustment model for this)
            messages.success(request, f'{quantity} units {action} from {product.get_full_name()}. Reason: {reason}')
            return redirect('products:inventory_dashboard')
            
        except ValueError:
            messages.error(request, 'Please enter a valid quantity')
    
    context = {
        'product': product,
        'inventory': inventory,
    }
    return render(request, 'products/adjust_inventory.html', context)

# AJAX view for getting product details
@login_required
def get_product_details(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    inventory = get_object_or_404(Inventory, product=product)
    
    return JsonResponse({
        'id': product.id,
        'name': product.get_full_name(),
        'price': float(product.price),
        'unit': product.unit,
        'current_stock': inventory.quantity,
    })


# ===== SUPPLIER MANAGEMENT =====

@farmer_shop_restriction
@user_passes_test(staff_required, login_url='/accounts/login/')
def supplier_list(request):
    suppliers = Supplier.objects.all().annotate(
        total_purchases_count=Count('purchases'),
        total_purchase_amount=Sum('purchases__total_amount')
    ).order_by('name')
    
    # Filter by active status
    active_filter = request.GET.get('active')
    if active_filter == 'true':
        suppliers = suppliers.filter(is_active=True)
    elif active_filter == 'false':
        suppliers = suppliers.filter(is_active=False)
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        suppliers = suppliers.filter(
            Q(name__icontains=search_query) |
            Q(contact_person__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(phone__icontains=search_query)
        )
    
    context = {
        'suppliers': suppliers,
        'active_filter': active_filter,
        'search_query': search_query,
    }
    return render(request, 'products/supplier_list.html', context)

@farmer_shop_restriction
@user_passes_test(staff_required, login_url='/accounts/login/')
def supplier_detail(request, supplier_id):
    supplier = get_object_or_404(Supplier, id=supplier_id)
    purchases = supplier.purchases.select_related('created_by').order_by('-purchase_date')
    
    # Purchase statistics
    purchase_stats = purchases.aggregate(
        total_purchases=Count('id'),
        total_amount=Sum('total_amount'),
        avg_purchase=Avg('total_amount')
    )
    
    # Recent purchases
    recent_purchases = purchases[:10]
    
    context = {
        'supplier': supplier,
        'purchases': recent_purchases,
        'purchase_stats': purchase_stats,
        'total_purchases_count': purchases.count(),
    }
    return render(request, 'products/supplier_detail.html', context)

@farmer_shop_restriction
@user_passes_test(staff_required, login_url='/accounts/login/')
def create_supplier(request):
    if request.method == 'POST':
        form = SupplierForm(request.POST)
        if form.is_valid():
            supplier = form.save()
            messages.success(request, f'Supplier "{supplier.name}" created successfully!')
            return redirect('products:supplier_detail', supplier_id=supplier.id)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = SupplierForm()
    
    context = {
        'form': form,
        'title': 'Create New Supplier',
    }
    return render(request, 'products/supplier_form.html', context)

@farmer_shop_restriction
@user_passes_test(staff_required, login_url='/accounts/login/')
def update_supplier(request, supplier_id):
    supplier = get_object_or_404(Supplier, id=supplier_id)
    
    if request.method == 'POST':
        form = SupplierForm(request.POST, instance=supplier)
        if form.is_valid():
            supplier = form.save()
            messages.success(request, f'Supplier "{supplier.name}" updated successfully!')
            return redirect('products:supplier_detail', supplier_id=supplier.id)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = SupplierForm(instance=supplier)
    
    context = {
        'form': form,
        'supplier': supplier,
        'title': f'Update {supplier.name}',
    }
    return render(request, 'products/supplier_form.html', context)

@farmer_shop_restriction
@user_passes_test(staff_required, login_url='/accounts/login/')
def toggle_supplier_status(request, supplier_id):
    supplier = get_object_or_404(Supplier, id=supplier_id)
    
    if request.method == 'POST':
        supplier.is_active = not supplier.is_active
        supplier.save()
        
        action = "activated" if supplier.is_active else "deactivated"
        messages.success(request, f'Supplier "{supplier.name}" has been {action}.')
        
        return redirect('products:supplier_list')
    
    return redirect('products:supplier_detail', supplier_id=supplier.id)


@farmer_shop_restriction
@user_passes_test(staff_required, login_url='/accounts/login/')
def edit_product(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    inventory = get_object_or_404(Inventory, product=product)
    
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            # Handle image deletion if requested
            delete_image = request.POST.get('delete_image', False)
            if delete_image and product.image:
                product.image.delete(save=False)
            
            product = form.save()
            
            # Update inventory if quantity is provided
            new_quantity = request.POST.get('inventory_quantity')
            if new_quantity:
                try:
                    inventory.quantity = int(new_quantity)
                    inventory.save()
                except ValueError:
                    messages.error(request, 'Please enter a valid quantity for inventory')
            
            messages.success(request, f'Product "{product.get_full_name()}" updated successfully!')
            return redirect('products:product_detail', product_id=product.id)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = ProductForm(instance=product)
    
    context = {
        'form': form,
        'product': product,
        'inventory': inventory,
        'title': f'Edit {product.get_full_name()}',
    }
    return render(request, 'products/edit_product.html', context)