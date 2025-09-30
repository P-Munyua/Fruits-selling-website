# accounts/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models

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