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
        ('individual', 'Individual'),
        ('sole_proprietorship', 'Sole Proprietorship'),
        ('partnership', 'Partnership'),
        ('limited_company', 'Limited Company'),
        ('ngo', 'NGO'),
        ('government', 'Government Institution'),
        ('school', 'School'),
        ('hospital', 'Hospital'),
        ('restaurant', 'Restaurant'),
        ('hotel', 'Hotel'),
        ('other', 'Other'),
    )
    
    PAYMENT_TERMS = (
        ('cod', 'Cash on Delivery'),
        ('7_days', '7 Days Credit'),
        ('15_days', '15 Days Credit'),
        ('30_days', '30 Days Credit'),
        ('60_days', '60 Days Credit'),
    )
    
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='kyc_document')
    
    # Business Information
    business_type = models.CharField(max_length=50, choices=BUSINESS_TYPES)
    business_name = models.CharField(max_length=255)
    registration_number = models.CharField(max_length=100, blank=True)
    business_description = models.TextField(blank=True)
    
    # Location Information
    county = models.CharField(max_length=100)
    sub_county = models.CharField(max_length=100)
    ward = models.CharField(max_length=100, blank=True)
    building = models.CharField(max_length=100, blank=True)
    floor = models.CharField(max_length=50, blank=True)
    
    # Contact Information
    contact_person_name = models.CharField(max_length=255)
    contact_person_email = models.EmailField()
    contact_person_phone = models.CharField(max_length=20)
    contact_person_position = models.CharField(max_length=100)
    
    # Documents
    business_registration_certificate = models.FileField(upload_to='kyc/documents/brc/')
    kra_pin_certificate = models.FileField(upload_to='kyc/documents/kra/')
    id_document = models.FileField(upload_to='kyc/documents/id/', blank=True)
    
    # Payment Terms
    payment_terms = models.CharField(max_length=20, choices=PAYMENT_TERMS, default='cod')
    
    # Status and metadata
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    submitted_at = models.DateTimeField(default=timezone.now)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-submitted_at']
    
    def __str__(self):
        return f"KYC - {self.user.username} ({self.get_status_display()})"
    
    def is_approved(self):
        return self.status == 'approved'
    
    def send_submission_notification(self):
        """Send email notification to admin about new KYC submission"""
        subject = f"New KYC Submission from {self.user.username}"
        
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
        elif document_type == 'id' and self.id_document:
           return self.id_document.url
        return None