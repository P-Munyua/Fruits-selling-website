# products/urls.py
from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    path('shop/', views.shop, name='shop'),
    path('wishlist/', views.wishlist, name='wishlist'),
    path('product/<int:product_id>/', views.product_detail, name='product_detail'),
    path('products/', views.product_list, name='product_list'),  # Add this line
    path('category/<slug:category_slug>/', views.category, name='category'),
    path('sample-product/', views.sample_product, name='sample_product'),
    path("wishlist/toggle/<int:product_id>/", views.toggle_wishlist, name="toggle_wishlist"),
    path('add/', views.add_product, name='add_product'),
    
]