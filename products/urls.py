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
    path('mass-upload/', views.mass_upload_products, name='mass_upload'),
    path('download-template/', views.download_template, name='download_template'),
    path('purchases/', views.purchase_list, name='purchase_list'),
    path('purchases/create/', views.create_purchase, name='create_purchase'),
    path('purchases/<int:purchase_id>/', views.purchase_detail, name='purchase_detail'),
    path('inventory/dashboard/', views.inventory_dashboard, name='inventory_dashboard'),
    path('inventory/update/<int:product_id>/', views.update_inventory, name='update_inventory'),
    path('inventory/adjust/<int:product_id>/', views.adjust_inventory, name='adjust_inventory'),
    path('ajax/product/<int:product_id>/', views.get_product_details, name='get_product_details'),
    # Supplier Management URLs
    path('suppliers/', views.supplier_list, name='supplier_list'),
    path('suppliers/create/', views.create_supplier, name='create_supplier'),
    path('suppliers/<int:supplier_id>/', views.supplier_detail, name='supplier_detail'),
    path('suppliers/<int:supplier_id>/update/', views.update_supplier, name='update_supplier'),
    path('suppliers/<int:supplier_id>/toggle-status/', views.toggle_supplier_status, name='toggle_supplier_status'),
    path('product/<int:product_id>/edit/', views.edit_product, name='edit_product'),
    
]