# orders/urls.py


# orders/urls.py
from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    # Shopping Cart
    path('cart/', views.cart_view, name='cart'),
    path('add-to-cart/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('update-cart/<int:item_id>/', views.update_cart_item, name='update_cart'),
    path('remove-from-cart/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    
    # Checkout and Orders
    path('checkout/', views.checkout, name='checkout'),
    path('order-confirmation/<int:order_id>/', views.order_confirmation, name='order_confirmation'),
    path('order-history/', views.order_history, name='order_history'),
    path('order-detail/<int:order_id>/', views.order_detail, name='order_detail'),
    path('invoice/<int:order_id>/pdf/', views.generate_invoice_pdf, name='generate_invoice_pdf'),
    path("orders/", views.order_management, name="order_management"),
    path("orders/<int:order_id>/update/", views.update_order_status, name="update_order_status"),  # ✅ add this
    path('bulk-upload/', views.bulk_order_upload, name='bulk_upload'),
    path('bulk-upload/results/', views.bulk_upload_results, name='bulk_upload_results'),
    path('bulk-upload/template/', views.download_bulk_order_template, name='download_template'),
    path('bulk-upload/quick/', views.quick_bulk_order, name='quick_bulk_order'),
    path('bulk-upload/search-products/', views.search_products_ajax, name='search_products'),
    
    # Template URLs
    path('templates/create/', views.create_bulk_order_template, name='create_template'),
    path('templates/use/<int:template_id>/', views.use_bulk_order_template, name='use_template'),
    path('templates/', views.create_bulk_order_template, name='bulk_order_templates'),
]