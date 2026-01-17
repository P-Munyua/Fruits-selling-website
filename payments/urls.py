from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    path('management/', views.payment_management, name='management'),
    path('mark-paid/<int:payment_id>/', views.mark_payment_paid, name='mark_paid'),
    path('client-accounts/', views.client_accounts, name='client_accounts'),
]