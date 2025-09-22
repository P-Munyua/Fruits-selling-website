# users/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models

class CustomUser(AbstractUser):
    USER_TYPES = (
        ('admin', 'Administrator'),
        ('farmer', 'Farmer'),
        ('buyer', 'Buyer/Restaurant'),
        ('institution', 'Institution'),
        ('procurement', 'Procurement Manager'),
        ('accountant', 'Accountant Manager'),
        ('pos', 'POS Cashier'),
    )
    
    user_type = models.CharField(max_length=20, choices=USER_TYPES, default='buyer')
    phone_number = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)
    business_name = models.CharField(max_length=100, blank=True)
    registration_number = models.CharField(max_length=50, blank=True)
    is_verified = models.BooleanField(default=False)
    
    def __str__(self):
        return f"{self.username} ({self.get_user_type_display()})"

class UserProfile(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE)
    profile_picture = models.ImageField(upload_to='profiles/', blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username}'s Profile"

