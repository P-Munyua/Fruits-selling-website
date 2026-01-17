from django.contrib import admin
from accounts.models import PaymentTracking

@admin.register(PaymentTracking)
class PaymentTrackingAdmin(admin.ModelAdmin):
    list_display = ['invoice_number', 'user', 'amount', 'due_date', 'payment_date', 'status', 'is_overdue']
    list_filter = ['status', 'due_date', 'payment_date']
    search_fields = ['user__username', 'invoice_number', 'user__kyc_document__institution_name']
    readonly_fields = ['created_at', 'updated_at']
    actions = ['mark_as_paid']
    
    def mark_as_paid(self, request, queryset):
        updated = queryset.update(status='paid', payment_date=timezone.now().date())
        self.message_user(request, f'{updated} payments marked as paid.')
    mark_as_paid.short_description = "Mark selected payments as paid"