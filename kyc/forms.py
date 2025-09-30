# kyc/forms.py
from django import forms
from .models import KYCDocument

class KYCForm(forms.ModelForm):
    class Meta:
        model = KYCDocument
        fields = [
            # Institution Information
            'institution_name', 'business_type',
            
            # Location Information
            'main_town', 'sub_town', 'road', 'building', 'shop_number',
            
            # Institution Documents
            'business_registration_certificate', 'kra_pin_certificate',
            
            # Contact Persons
            'procurement_manager_name', 'procurement_manager_email', 'procurement_manager_phone',
            'accountant_name', 'accountant_email', 'accountant_phone',
            'owner_director_name', 'owner_director_email',
            
            # Payment Terms
            'payment_terms'
        ]
        widgets = {
            'road': forms.TextInput(attrs={'placeholder': 'Optional'}),
            'shop_number': forms.TextInput(attrs={'placeholder': 'Optional'}),
            'procurement_manager_phone': forms.TextInput(attrs={'placeholder': 'e.g., +254712345678'}),
            'accountant_phone': forms.TextInput(attrs={'placeholder': 'e.g., +254712345678'}),
        }
        labels = {
            'institution_name': 'Name of Institution',
            'business_type': 'Type of Institution',
            'shop_number': 'Shop Number or Stall Number',
            'business_registration_certificate': 'Business Registration Certificate / CR12',
            'kra_pin_certificate': 'KRA Pin Certificate',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add Bootstrap classes to form fields
        for field_name, field in self.fields.items():
            if field_name not in ['business_registration_certificate', 'kra_pin_certificate']:
                field.widget.attrs.update({'class': 'form-control'})
            else:
                field.widget.attrs.update({'class': 'form-control-file'})
        
        # Make required fields more explicit
        self.fields['institution_name'].required = True
        self.fields['business_type'].required = True
        self.fields['main_town'].required = True
        self.fields['sub_town'].required = True
        self.fields['building'].required = True
        self.fields['business_registration_certificate'].required = True
        self.fields['kra_pin_certificate'].required = True
        self.fields['procurement_manager_name'].required = True
        self.fields['procurement_manager_email'].required = True
        self.fields['procurement_manager_phone'].required = True
        self.fields['accountant_name'].required = True
        self.fields['accountant_email'].required = True
        self.fields['accountant_phone'].required = True
        self.fields['owner_director_name'].required = True
        self.fields['owner_director_email'].required = True