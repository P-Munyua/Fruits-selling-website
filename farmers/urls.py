from django.urls import path
from . import views

app_name = 'farmers'

urlpatterns = [
    path('dashboard/', views.farmer_dashboard, name='dashboard'),
    path('harvests/add/', views.add_harvest, name='add_harvest'),
    path('harvests/', views.harvest_list, name='harvest_list'),
    path('products/add/', views.add_product, name='add_product'),
    path('products/', views.product_list, name='product_list'),
    path('calendar/', views.harvest_calendar, name='calendar'),
]