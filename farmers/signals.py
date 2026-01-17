from django.db.models.signals import post_save
from django.dispatch import receiver
from accounts.models import CustomUser
from .models import Farmer

@receiver(post_save, sender=CustomUser)
def create_farmer_profile(sender, instance, created, **kwargs):
    """Automatically create farmer profile when user registers as farmer"""
    if created and instance.user_type == 'farmer':
        Farmer.objects.create(
            user=instance,
            farm_name=f"{instance.username}'s Farm",
            location="Not specified"
        )

@receiver(post_save, sender=CustomUser)
def save_farmer_profile(sender, instance, **kwargs):
    """Save farmer profile when user is saved"""
    if instance.user_type == 'farmer':
        try:
            instance.farmer.save()
        except Farmer.DoesNotExist:
            Farmer.objects.create(
                user=instance,
                farm_name=f"{instance.username}'s Farm",
                location="Not specified"
            )