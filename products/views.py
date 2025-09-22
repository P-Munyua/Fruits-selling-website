# products/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Q
from django.core.paginator import Paginator
from .models import Product, Category

from django.contrib.auth.decorators import login_required

@login_required
def shop(request):
    products = Product.objects.filter(is_active=True)
    categories = Category.objects.filter(is_active=True)
    
    # Filter by category if provided
    category_slug = request.GET.get('category')
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug, is_active=True)
        products = products.filter(category=category)
    
    # Search functionality
    search_query = request.GET.get('search')
    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(category__name__icontains=search_query)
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
        'selected_category': category_slug,
        'search_query': search_query,
        'min_price': min_price,
        'max_price': max_price,
        'sort_by': sort_by,
        'can_add_product': staff_required(request.user) if request.user.is_authenticated else False,
    }
    return render(request, 'products/shop.html', context)

def product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    related_products = Product.objects.filter(
        category=product.category, 
        is_active=True
    ).exclude(id=product_id)[:4]
    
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

def category(request, category_slug):
    category = get_object_or_404(Category, slug=category_slug, is_active=True)
    products = Product.objects.filter(category=category, is_active=True)
    
    # Pagination
    paginator = Paginator(products, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'category': category,
        'products': page_obj,
    }
    return render(request, 'products/category.html', context)

@login_required
def wishlist(request):
    # This will be implemented with user authentication
    return render(request, 'products/wishlist.html')

def sample_product(request):
    # Redirect to the first product or a specific product
    try:
        first_product = Product.objects.filter(is_active=True).first()
        if first_product:
            return redirect('products:product_detail', product_id=first_product.id)
    except:
        pass
    return redirect('products:shop')



# products/views.py
def product_list(request):
    products = Product.objects.filter(is_active=True)
    context = {
        'products': products,
    }
    return render(request, 'products/product_list.html', context)


from django.shortcuts import redirect, get_object_or_404
from .models import Product

@login_required
def toggle_wishlist(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    # Your wishlist logic here (e.g., add/remove product)
    return redirect('shop')  # adjust to your shop page name



from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db.models import Q
from django.core.paginator import Paginator
from .models import Product, Category
from .forms import ProductForm  # We'll create this form next

# Add this function to your views
def add_product(request):
    if not request.user.is_staff:
        messages.error(request, "You don't have permission to add products.")
        return redirect('products:shop')
    
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.added_by = request.user
            product.save()
            messages.success(request, f'Product "{product.name}" added successfully!')
            return redirect('products:product_detail', product_id=product.id)
    else:
        form = ProductForm()
    
    context = {
        'form': form,
    }
    return render(request, 'products/add_product.html', context)


# products/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import user_passes_test
from django.contrib import messages
from django.db.models import Q
from django.core.paginator import Paginator
from .models import Product, Category
from .forms import ProductForm

def staff_required(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)

@user_passes_test(staff_required, login_url='/accounts/login/')
def add_product(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.added_by = request.user
            product.save()
            messages.success(request, f'Product "{product.name}" added successfully!')
            return redirect('products:product_detail', product_id=product.id)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = ProductForm()
    
    context = {
        'form': form,
    }
    return render(request, 'products/add_product.html', context)