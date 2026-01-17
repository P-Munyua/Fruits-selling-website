# accounts/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.conf import settings
from django.utils import timezone   


class CustomUser(AbstractUser):
    USER_TYPES = (
        ('admin', 'Admin'),
        ('Hotel', 'Hotel'),
        ('restaurant', 'Restaurant'),
        ('hospital', 'Hospital'),
        ('school/Institution', 'School/Institution'),
        ('ngo/organization', 'NGO/Organization'),
        ('co_working spaces', 'Co-working Spaces'),
        ('Vegetable stores/supermarkets', 'Vegetable Stores/Supermarkets'),
        ('catterers', 'Catterers'),
        ('cloud kitchen', 'Cloud Kitchen'),
        ('bakery', 'Bakery'),
        ('exporters', 'Exporters'),
        ('farmer', 'Farmer'),
        ('individual', 'Individual Customer'),
    )
    
    user_type = models.CharField(max_length=30, choices=USER_TYPES, default='individual')
    phone_number = models.CharField(max_length=15, blank=True)
    email_verified = models.BooleanField(default=False)
    phone_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.username} ({self.get_user_type_display()})"
    
    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'


class PaymentTerms(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='payment_terms')
    current_balance = models.DecimalField(max_digits=12, decimal_places=2, default=0, help_text="Current outstanding balance")
    last_payment_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Payment Terms - {self.user.username}"
    
    @property
    def payment_days(self):
        """Get payment days from KYC or default to 30"""
        if hasattr(self.user, 'kyc_document') and self.user.kyc_document:
            kyc = self.user.kyc_document
            payment_terms_mapping = {
                'cod': 0,
                '7_days': 7,
                '14_days': 14,
                '30_days': 30,
                '60_days': 60,
            }
            return payment_terms_mapping.get(kyc.payment_terms, 30)
        return 30  # Default to 30 days if no KYC
    
    @property
    def days_overdue(self):
        if self.last_payment_date and self.payment_days > 0:
            days_since_last_payment = (timezone.now().date() - self.last_payment_date).days
            return max(0, days_since_last_payment - self.payment_days)
        return 0
    
    @property
    def has_overdue_payments(self):
        return self.days_overdue > 0
    
    def can_place_order(self):
        """Check if user can place new orders based on payment terms"""
        if not self.is_active:
            return True
        
        # If payment days is 0 (COD), always allow orders
        if self.payment_days == 0:
            return True
        
        # Check if user has overdue payments
        return not self.has_overdue_payments
    
    def get_payment_status(self):
        if self.payment_days == 0:
            return "COD - No credit terms"
        elif self.has_overdue_payments:
            return f"OVERDUE - {self.days_overdue} days overdue"
        elif self.last_payment_date:
            days_remaining = self.payment_days - (timezone.now().date() - self.last_payment_date).days
            return f"Current - {days_remaining} days remaining"
        else:
            return "No payments recorded"


class PaymentTracking(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='payment_tracking')
    order = models.ForeignKey('orders.Order', on_delete=models.CASCADE, null=True, blank=True)
    invoice_number = models.CharField(max_length=50, unique=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    due_date = models.DateField()
    payment_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=(
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('overdue', 'Overdue'),
    ), default='pending')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Payment - {self.invoice_number} - {self.user.username}"
    
    @property
    def is_overdue(self):
        return self.status == 'overdue' or (self.status == 'pending' and timezone.now().date() > self.due_date)
    
    @property
    def days_overdue(self):
        if self.is_overdue:
            return (timezone.now().date() - self.due_date).days
        return 0
    
    def mark_as_paid(self, payment_date=None):
        self.status = 'paid'
        self.payment_date = payment_date or timezone.now().date()
        self.save()
        
        # Update user's payment terms last payment date
        if hasattr(self.user, 'payment_terms'):
            self.user.payment_terms.last_payment_date = self.payment_date
            self.user.payment_terms.save()