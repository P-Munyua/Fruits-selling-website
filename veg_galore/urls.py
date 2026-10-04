# veg_galore/urls.py
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('main.urls')),
    path('products/', include('products.urls')),
    path('accounts/', include('accounts.urls')),
    path('orders/', include('orders.urls')),
    path('admin-dashboard/', include('orders.admin_urls')),  # Admin dashboard URLs
    path('payments/', include('payments.urls')),
    path('farmers/', include('farmers.urls')),
    path('kyc/', include('kyc.urls')),
    path('quickbooks/', include('quickbooks_sync.urls')), 
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)