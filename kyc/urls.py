# kyc/urls.py
from django.urls import path
from . import views

app_name = 'kyc'

urlpatterns = [
    path('submit/', views.kyc_submission, name='submit'),
    path('status/', views.kyc_status, name='status'),
    path('admin/dashboard/', views.kyc_dashboard, name='dashboard'),
    path('admin/review/<str:status>/', views.kyc_review_list, name='review_list'),
    path('admin/review/detail/<int:kyc_id>/', views.kyc_review_detail, name='review_detail'),
    path('admin/document/<int:kyc_id>/<str:document_type>/download/', views.download_document, name='download_document'),
    
]