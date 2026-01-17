# orders/forms.py

from django import forms
from django.core.validators import FileExtensionValidator
import pandas as pd
import io
from accounts.models import CustomUser

# orders/forms.py - Update the form

class BulkOrderUploadForm(forms.Form):
    FORMAT_CHOICES = (
        ('csv', 'CSV File'),
        ('excel', 'Excel File'),
    )
    
    file_format = forms.ChoiceField(
        choices=FORMAT_CHOICES,
        initial='csv',
        widget=forms.RadioSelect
    )
    file = forms.FileField(
        label="Upload File",
        help_text="Upload CSV or Excel file with columns: 'product_name', 'quantity', 'notes' (optional)",
        validators=[FileExtensionValidator(allowed_extensions=['csv', 'xlsx', 'xls'])]
    )
    notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={'rows': 3}),
        help_text="Notes for this order (applied to all items)"
    )
    
    def clean_file(self):
        file = self.cleaned_data['file']
        file_format = self.cleaned_data.get('file_format', 'csv')
        
        try:
            if file_format == 'csv':
                # Read CSV
                df = pd.read_csv(io.StringIO(file.read().decode('utf-8')))
            else:
                # Read Excel
                file.seek(0)  # Reset file pointer
                df = pd.read_excel(file)
            
            # Check required columns
            required_columns = ['product_name', 'quantity']
            missing_columns = [col for col in required_columns if col not in df.columns]
            
            if missing_columns:
                raise forms.ValidationError(
                    f"Missing required columns: {', '.join(missing_columns)}"
                )
            
            # Store the DataFrame for later use
            self.cleaned_data['dataframe'] = df
            
            # Validate data
            for index, row in df.iterrows():
                if pd.isna(row['quantity']) or float(row['quantity']) <= 0:
                    raise forms.ValidationError(
                        f"Row {index + 2}: Quantity must be a positive number"
                    )
                
        except pd.errors.EmptyDataError:
            raise forms.ValidationError("The file is empty")
        except Exception as e:
            raise forms.ValidationError(f"Error reading file: {str(e)}")
        
        # Reset file pointer for later use
        file.seek(0)
        return file


def generate_order_number():
    """Generate unique order number"""
    import datetime
    import random
    timestamp = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
    random_str = ''.join(random.choices('0123456789', k=4))
    return f"ORD-{timestamp}-{random_str}"