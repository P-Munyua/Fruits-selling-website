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
    path('reports/', views.admin_reports, name='reports'),
    
    # NEW: Add product management URL
    path('products/', views.admin_product_management, name='admin_product_management'),
    
    # Additional admin endpoints
    path('export-orders/', views.export_orders_csv, name='export_orders'),
    path('reports/generate/', views.generate_report, name='generate_report'),
    path('farmers/', views.farmer_management, name='farmer_management'),
    path('farmers/<int:farmer_id>/', views.farmer_detail, name='farmer_detail'),
    path('farmers/<int:farmer_id>/verify/', views.verify_farmer, name='verify_farmer'),
    
    # Harvest Management
    path('harvests/', views.harvest_management, name='harvest_management'),
    path('harvests/<int:harvest_id>/', views.harvest_detail, name='harvest_detail'),
    path('harvests/<int:harvest_id>/update-status/', views.update_harvest_status, name='update_harvest_status'),
    path('harvests/calendar/', views.harvest_calendar, name='harvest_calendar'),
    
    # Farmer Products
    path('farmer-products/', views.farmer_products, name='farmer_products'),
    path('farmer-products/<int:farmer_id>/', views.farmer_products, name='farmer_products_by_farmer'),
    path('farmer-products/<int:product_id>/toggle-availability/', views.toggle_product_availability, name='toggle_product_availability'),
    
    # Reports
    path('farmer-reports/', views.farmer_reports, name='farmer_reports'),
]