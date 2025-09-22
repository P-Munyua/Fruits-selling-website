# farmers/forms.py
from django import forms
from .models import Farmer

class FarmerRegistrationForm(forms.ModelForm):
    class Meta:
        model = Farmer
        fields = ['farm_name', 'location', 'description']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
        }