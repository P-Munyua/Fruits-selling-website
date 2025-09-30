# kyc/models.py
from django.db import models
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.urls import reverse

User = get_user_model()

class KYCDocument(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending Review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('needs_revision', 'Needs Revision'),
    )
    
    BUSINESS_TYPES = (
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
    )
    
    PAYMENT_TERMS = (
        ('cod', 'Cash on Delivery'),
        ('7_days', 'Weekly (7 Days)'),
        ('14_days', 'Bi-Weekly (14 Days)'),
        ('30_days', 'Monthly (30 Days)'),
        ('60_days', '2 Months (60 Days)'),
    )
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='kyc_document')
    
    # Institution Information
    institution_name = models.CharField(max_length=255, verbose_name="Name of Institution")
    business_type = models.CharField(max_length=50, choices=BUSINESS_TYPES, verbose_name="Type of Institution")
    
    # Location Information
    main_town = models.CharField(max_length=100, verbose_name="Main Town")
    sub_town = models.CharField(max_length=100, verbose_name="Sub Town")
    road = models.CharField(max_length=100, blank=True, verbose_name="Road")
    building = models.CharField(max_length=100, verbose_name="Building")
    shop_number = models.CharField(max_length=50, blank=True, verbose_name="Shop Number or Stall Number")
    
    # Institution Documents
    business_registration_certificate = models.FileField(
        upload_to='kyc/documents/brc/', 
        verbose_name="Business Registration Certificate / CR12"
    )
    kra_pin_certificate = models.FileField(
        upload_to='kyc/documents/kra/', 
        verbose_name="KRA Pin Certificate"
    )
    
    # Contact Persons
    # Procurement Manager
    procurement_manager_name = models.CharField(max_length=255, verbose_name="Procurement Manager Name")
    procurement_manager_email = models.EmailField(verbose_name="Procurement Manager Email")
    procurement_manager_phone = models.CharField(max_length=20, verbose_name="Procurement Manager Phone")
    
    # Accountant
    accountant_name = models.CharField(max_length=255, verbose_name="Accountant Name")
    accountant_email = models.EmailField(verbose_name="Accountant Email")
    accountant_phone = models.CharField(max_length=20, verbose_name="Accountant Phone")
    
    # Owner/Director
    owner_director_name = models.CharField(max_length=255, verbose_name="Owner/Director Name")
    owner_director_email = models.EmailField(verbose_name="Owner/Director Email")
    
    # Payment Terms
    payment_terms = models.CharField(
        max_length=20, 
        choices=PAYMENT_TERMS, 
        default='cod',
        verbose_name="Preferred Payment Terms"
    )
    
    # Status and metadata
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    submitted_at = models.DateTimeField(default=timezone.now)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-submitted_at']
        verbose_name = "KYC Document"
        verbose_name_plural = "KYC Documents"
    
    def __str__(self):
        return f"KYC - {self.institution_name} ({self.get_status_display()})"
    
    def is_approved(self):
        return self.status == 'approved'
    
    def send_submission_notification(self):
        """Send email notification to admin about new KYC submission"""
        subject = f"New KYC Submission from {self.institution_name}"
        
        # Build admin URL for the KYC review
        admin_url = settings.SITE_URL + reverse('kyc:review_detail', kwargs={'kyc_id': self.id})
        
        message = render_to_string('kyc/emails/admin_submission_notification.html', {
            'kyc': self,
            'admin_url': admin_url,
        })
        
        # Send to all admin emails
        admin_emails = [admin[1] for admin in settings.ADMINS]
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            admin_emails,
            fail_silently=True,
            html_message=message
        )
    
    def send_status_notification(self):
        """Send email notification to user about status change"""
        subject = f"Your KYC Application Status - {self.get_status_display()}"
        
        message = render_to_string('kyc/emails/user_status_notification.html', {
            'kyc': self,
            'user': self.user,
        })
        
        send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [self.user.email],
            fail_silently=True,
            html_message=message
        )
    
    def save(self, *args, **kwargs):
        # Check if this is a new submission
        is_new = self._state.adding
        
        super().save(*args, **kwargs)
        
        # Send notification for new submissions
        if is_new:
            self.send_submission_notification()

    def get_document_url(self, document_type):
        """Get URL for a specific document"""
        if document_type == 'brc' and self.business_registration_certificate:
            return self.business_registration_certificate.url
        elif document_type == 'kra' and self.kra_pin_certificate:
            return self.kra_pin_certificate.url
        return None