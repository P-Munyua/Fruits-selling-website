# farmers/urls.py
from django.urls import path
from . import views

app_name = 'farmers'

urlpatterns = [
    path('register/', views.farmer_registration, name='registration'),
    path('dashboard/', views.farmer_dashboard, name='dashboard'),
]