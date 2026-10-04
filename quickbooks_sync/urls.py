# urls.py - Add the test connection URL

from django.urls import path
from . import views

app_name = 'quickbooks_sync'

urlpatterns = [
    path('connect/', views.quickbooks_connect, name='connect'),
    path('callback/', views.quickbooks_callback, name='callback'),
    path('dashboard/', views.quickbooks_dashboard, name='dashboard'),
    path('sync/<int:order_id>/', views.sync_order, name='sync_order'),
    path('sync-all/', views.sync_all_pending, name='sync_all'),
    path('disconnect/', views.quickbooks_disconnect, name='disconnect'),
    path('test/', views.quickbooks_test_connection, name='test_connection'),  # Add this
]