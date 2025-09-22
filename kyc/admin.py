from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from .models import KYCDocument

@admin.register(KYCDocument)
class KYCDocumentAdmin(admin.ModelAdmin):
    list_display = ['user', 'business_name', 'business_type', 'status', 'submitted_at', 'reviewed_at', 'kyc_actions']
    list_filter = ['status', 'business_type', 'submitted_at']
    search_fields = ['user__username', 'user__email', 'business_name', 'contact_person_name']
    readonly_fields = ['submitted_at']
    
    def kyc_actions(self, obj):
        return format_html(
            '<a class="button" href="{}">Review</a>',
            reverse('kyc:review_detail', args=[obj.id])
        )
    kyc_actions.short_description = 'Actions'