# models.py - Updated to allow nullable realm_id

from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone

User = get_user_model()

class QuickBooksToken(models.Model):
    """Store QuickBooks OAuth tokens"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='quickbooks_token')
    access_token = models.TextField()
    refresh_token = models.TextField()
    realm_id = models.CharField(max_length=255, null=True, blank=True)  # Made nullable
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    
    def is_expired(self):
        return timezone.now() >= self.expires_at
    
    def __str__(self):
        return f"QB Token - {self.user.email}"

class QuickBooksInvoice(models.Model):
    """Track QuickBooks invoices"""
    order = models.OneToOneField('orders.Order', on_delete=models.CASCADE, related_name='quickbooks_invoice')
    invoice_id = models.CharField(max_length=255)
    invoice_number = models.CharField(max_length=50, null=True, blank=True)
    customer_id = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    sync_status = models.CharField(max_length=20, default='success')
    error_message = models.TextField(null=True, blank=True)
    
    def __str__(self):
        return f"Invoice #{self.invoice_number} for Order #{self.order.order_number}"

class QuickBooksSyncLog(models.Model):
    """Log all sync attempts"""
    order = models.ForeignKey('orders.Order', on_delete=models.CASCADE, related_name='qb_sync_logs', null=True)
    action = models.CharField(max_length=50)
    status = models.CharField(max_length=20, choices=[('success', 'Success'), ('error', 'Error')])
    message = models.TextField()
    error_details = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']