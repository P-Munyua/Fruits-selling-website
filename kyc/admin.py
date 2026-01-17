# kyc/admin.py
from django.contrib import admin
from django.utils.html import format_html
from .models import KYCDocument
from django.urls import reverse
from django.utils import timezone
from django.contrib import messages
from django.shortcuts import redirect
from django.utils.html import format_html


@admin.register(KYCDocument)
class KYCDocumentAdmin(admin.ModelAdmin):
    list_display = [
        'institution_name', 
        'business_type', 
        'main_town', 
        'status', 
        'submitted_at', 
        'reviewed_at', 
        'kyc_actions'
    ]
    list_filter = ['status', 'business_type', 'submitted_at']
    search_fields = [
        'institution_name', 
        'user__username', 
        'user__email', 
        'procurement_manager_name',
        'accountant_name',
        'owner_director_name'
    ]
    readonly_fields = ['submitted_at']
    
    fieldsets = (
        ('Institution Information', {
            'fields': (
                'user',
                'institution_name', 
                'business_type',
            )
        }),
        ('Location Information', {
            'fields': (
                'main_town',
                'sub_town', 
                'road',
                'building',
                'shop_number',
            )
        }),
        ('Institution Documents', {
            'fields': (
                'business_registration_certificate',
                'kra_pin_certificate',
            )
        }),
        ('Contact Persons', {
            'fields': (
                ('procurement_manager_name', 'procurement_manager_email', 'procurement_manager_phone'),
                ('accountant_name', 'accountant_email', 'accountant_phone'),
                ('owner_director_name', 'owner_director_email'),
            )
        }),
        ('Payment Terms', {
            'fields': ('payment_terms',)
        }),
        ('Status and Review', {
            'fields': (
                'status',
                'submitted_at',
                'reviewed_at',
                'review_notes'
            )
        }),
    )
    
    def kyc_actions(self, obj):
        return format_html(
            '<a class="button" href="{}">Review</a>',
            reverse('kyc:review_detail', args=[obj.id])
        )
    kyc_actions.short_description = 'Actions'