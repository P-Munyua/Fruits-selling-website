# main/views.py
from django.shortcuts import render
from products.models import Category, Product

def home(request):
    categories = Category.objects.all()[:6]
    featured_products = Product.objects.filter(is_active=True)[:8]
    
    context = {
        'categories': categories,
        'featured_products': featured_products,
    }
    return render(request, 'index.html', context)


def about(request):
    return render(request, 'about.html')


def blog(request):
    return render(request, 'blog.html')


def contact(request):
    return render(request, 'contact.html')