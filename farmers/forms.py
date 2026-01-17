from django import forms
from .models import Farmer, Harvest, FarmerProduct
from django.utils import timezone

class HarvestForm(forms.ModelForm):
    harvest_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'min': timezone.now().date()}),
        help_text="Select the expected harvest date"
    )
    
    class Meta:
        model = Harvest
        fields = ['product_name', 'product_variety', 'harvest_date', 'expected_volume', 'location', 'description', 'photo']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Describe the product, growing conditions, etc.'}),
            'location': forms.TextInput(attrs={'placeholder': 'Specific location within your farm'}),
            'product_name': forms.TextInput(attrs={'placeholder': 'e.g., Tomatoes, Kale, Avocados'}),
            'expected_volume': forms.NumberInput(attrs={'step': '0.01', 'min': '0'}),
        }
        labels = {
            'expected_volume': 'Expected Volume (kg)',
        }

class FarmerProductForm(forms.ModelForm):
    class Meta:
        model = FarmerProduct
        fields = ['name', 'variety', 'description', 'price', 'unit', 'unit_weight', 'photo']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Describe your product...'}),
            'name': forms.TextInput(attrs={'placeholder': 'Product name'}),
            'variety': forms.TextInput(attrs={'placeholder': 'e.g., Organic, Local, Hybrid'}),
            'price': forms.NumberInput(attrs={'step': '0.01', 'min': '0'}),
            'unit_weight': forms.TextInput(attrs={'placeholder': 'e.g., 1kg, 500g, per piece'}),
        }