# orders/admin_urls.py
from django.urls import path
from . import views

app_name = 'admin_dashboard'

urlpatterns = [
    # Admin Dashboard
    path('', views.admin_dashboard, name='dashboard'),
    path('orders/', views.admin_order_management, name='order_management'),
    path('orders/<int:order_id>/', views.admin_order_detail, name='order_detail'),
    path('orders/<int:order_id>/invoice/', views.admin_generate_invoice, name='generate_invoice'),
    path('orders/<int:order_id>/update-status/', views.update_order_status, name='update_order_status'),
    path('orders/<int:order_id>/approve/', views.approve_order, name='approve_order'),
    path('reports/', views.admin_reports, name='reports'),
    
    # NEW: Add product management URL
    path('products/', views.admin_product_management, name='admin_product_management'),
    
    # Additional admin endpoints
    path('export-orders/', views.export_orders_csv, name='export_orders'),
    path('reports/generate/', views.generate_report, name='generate_report'),
]