from django import forms
from .models import Product, Category, Purchase, PurchaseItem, Supplier


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['name', 'category', 'description', 'price', 'unit', 'unit_weight', 'image', 'origin', 'variety']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter product name'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Enter product description'}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'unit': forms.Select(attrs={'class': 'form-control'}),
            'unit_weight': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., 16-18KGS, 125GMS'}),
            'image': forms.FileInput(attrs={'class': 'form-control-file'}),
            'origin': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Local, Imported'}),
            'variety': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., Green, Red, Big Size'}),
        }
        labels = {
            'name': 'Product Name',
            'category': 'Category',
            'description': 'Description',
            'price': 'Price (KES)',
            'unit': 'Unit',
            'unit_weight': 'Unit Weight/Size',
            'image': 'Product Image',
            'origin': 'Origin',
            'variety': 'Variety/Type',
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = Category.objects.filter(is_active=True)




class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ['name', 'contact_person', 'phone', 'email', 'address', 'description', 'is_active']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
            'description': forms.Textarea(attrs={'rows': 3, 'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields:
            self.fields[field].widget.attrs.update({'class': 'form-control'})

class PurchaseForm(forms.ModelForm):
    class Meta:
        model = Purchase
        fields = ['supplier', 'purchase_date', 'reference_number', 'notes']
        widgets = {
            'purchase_date': forms.DateInput(attrs={'type': 'date'}),
        }

class PurchaseItemForm(forms.ModelForm):
    class Meta:
        model = PurchaseItem
        fields = ['product', 'quantity', 'unit_price']
        
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['product'].queryset = Product.objects.filter(is_active=True)

PurchaseItemFormSet = forms.inlineformset_factory(
    Purchase, 
    PurchaseItem, 
    form=PurchaseItemForm, 
    extra=5,
    can_delete=True
)