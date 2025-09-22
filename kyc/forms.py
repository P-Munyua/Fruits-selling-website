# kyc/forms.py
from django import forms
from .models import KYCDocument

class KYCForm(forms.ModelForm):
    class Meta:
        model = KYCDocument
        fields = [
            'business_type', 'business_name', 'registration_number', 
            'business_description', 'county', 'sub_county', 'ward', 
            'building', 'floor', 'contact_person_name', 'contact_person_email',
            'contact_person_phone', 'contact_person_position',
            'business_registration_certificate', 'kra_pin_certificate', 
            'id_document', 'payment_terms'
        ]
        widgets = {
            'business_description': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Describe your business activities'}),
            'registration_number': forms.TextInput(attrs={'placeholder': 'If applicable'}),
            'ward': forms.TextInput(attrs={'placeholder': 'Optional'}),
            'building': forms.TextInput(attrs={'placeholder': 'Optional'}),
            'floor': forms.TextInput(attrs={'placeholder': 'Optional'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Add Bootstrap classes to form fields
        for field_name, field in self.fields.items():
            if field_name not in ['business_registration_certificate', 'kra_pin_certificate', 'id_document']:
                field.widget.attrs.update({'class': 'form-control'})
            else:
                field.widget.attrs.update({'class': 'form-control-file'})