from django.db import models
from django.urls import reverse
from accounts.models import CustomUser
from django.utils import timezone
from django.core.validators import MinValueValidator

class HarvestManager(models.Manager):
    def filter_upcoming(self):
        """Filter upcoming harvests (within next 30 days)"""
        return self.filter(
            harvest_date__gte=timezone.now().date(),
            harvest_date__lte=timezone.now().date() + timezone.timedelta(days=30),
            status__in=['planned', 'in_progress']
        ).order_by('harvest_date')
    
    def filter_status(self, status):
        """Filter harvests by status"""
        return self.filter(status=status)
    
    def filter_critical(self):
        """Filter critical harvests (within next 3 days)"""
        return self.filter(
            harvest_date__range=[
                timezone.now().date(),
                timezone.now().date() + timezone.timedelta(days=3)
            ],
            status__in=['planned', 'in_progress']
        ).order_by('harvest_date')
    
    def filter_overdue(self):
        """Filter overdue harvests"""
        return self.filter(
            harvest_date__lt=timezone.now().date(),
            status__in=['planned', 'in_progress']
        ).order_by('harvest_date')

class Farmer(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE)
    farm_name = models.CharField(max_length=200)
    location = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.farm_name
    
    def get_absolute_url(self):
        return reverse('farmers:dashboard')
    
    @property
    def upcoming_harvests(self):
        """Get upcoming harvests in the next 30 days"""
        return self.harvests.filter_upcoming()
    
    @property
    def total_upcoming_volume(self):
        """Total volume of upcoming harvests"""
        return self.upcoming_harvests.aggregate(
            total_volume=models.Sum('expected_volume')
        )['total_volume'] or 0
    
    @property
    def critical_harvests(self):
        """Get critical harvests (within 3 days)"""
        return self.harvests.filter_critical()
    
    @property
    def overdue_harvests(self):
        """Get overdue harvests"""
        return self.harvests.filter_overdue()
    
    @property
    def active_products_count(self):
        """Count of active products"""
        return self.farmer_products.filter(is_available=True).count()

class Harvest(models.Model):
    STATUS_CHOICES = (
        ('planned', 'Planned'),
        ('in_progress', 'Harvesting in Progress'),
        ('completed', 'Harvest Completed'),
        ('cancelled', 'Cancelled'),
    )
    
    farmer = models.ForeignKey(Farmer, on_delete=models.CASCADE, related_name='harvests')
    product_name = models.CharField(max_length=200)
    product_variety = models.CharField(max_length=100, blank=True)
    harvest_date = models.DateField()
    expected_volume = models.DecimalField(
        max_digits=10, 
        decimal_places=2,
        validators=[MinValueValidator(0)],
        help_text="Expected volume in kilograms"
    )
    location = models.CharField(max_length=200, help_text="Specific farm location")
    description = models.TextField(blank=True)
    photo = models.ImageField(upload_to='harvests/', blank=True, null=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='planned')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    objects = HarvestManager()
    
    class Meta:
        ordering = ['harvest_date']
        verbose_name_plural = "Harvests"
        indexes = [
            models.Index(fields=['harvest_date', 'status']),
            models.Index(fields=['farmer', 'harvest_date']),
        ]
    
    def __str__(self):
        return f"{self.product_name} - {self.harvest_date}"
    
    def get_absolute_url(self):
        return reverse('farmers:harvest_detail', kwargs={'pk': self.pk})
    
    @property
    def days_until_harvest(self):
        """Days until harvest date"""
        delta = self.harvest_date - timezone.now().date()
        return delta.days
    
    @property
    def is_upcoming(self):
        """Check if harvest is upcoming (within next 30 days)"""
        return 0 <= self.days_until_harvest <= 30
    
    @property
    def is_critical(self):
        """Check if harvest is critical (within next 3 days)"""
        return 0 <= self.days_until_harvest <= 3
    
    @property
    def is_overdue(self):
        """Check if harvest date has passed but not completed"""
        return self.days_until_harvest < 0 and self.status in ['planned', 'in_progress']
    
    @property
    def status_badge_class(self):
        """Get Bootstrap badge class based on status and timing"""
        if self.status == 'completed':
            return 'bg-success'
        elif self.status == 'cancelled':
            return 'bg-secondary'
        elif self.is_overdue:
            return 'bg-danger'
        elif self.is_critical:
            return 'bg-warning'
        elif self.is_upcoming:
            return 'bg-info'
        else:
            return 'bg-primary'

class FarmerProduct(models.Model):
    UNIT_CHOICES = (
        ('kg', 'Kilogram'),
        ('g', 'Gram'),
        ('piece', 'Piece'),
        ('bunch', 'Bunch'),
        ('box', 'Box'),
        ('punnet', 'Punnet'),
    )
    
    farmer = models.ForeignKey(
        Farmer, 
        on_delete=models.CASCADE, 
        related_name='farmer_products'  # Changed from 'products' to avoid clash
    )
    name = models.CharField(max_length=200)
    variety = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    unit = models.CharField(max_length=10, choices=UNIT_CHOICES)
    unit_weight = models.CharField(max_length=50, blank=True)
    is_available = models.BooleanField(default=True)
    photo = models.ImageField(upload_to='farmer_products/')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = "Farmer Products"
        indexes = [
            models.Index(fields=['farmer', 'is_available']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.name} - {self.farmer.farm_name}"
    
    def get_absolute_url(self):
        return reverse('farmers:product_detail', kwargs={'pk': self.pk})
    
    @property
    def display_price(self):
        """Formatted price with unit"""
        return f"KES {self.price} / {self.get_unit_display()}"
    
    @property
    def full_name(self):
        """Full product name with variety"""
        if self.variety:
            return f"{self.name} - {self.variety}"
        return self.name