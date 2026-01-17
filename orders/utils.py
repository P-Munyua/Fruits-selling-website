# orders/utils.py
from io import BytesIO
from django.http import HttpResponse
from django.template.loader import render_to_string
from weasyprint import HTML
from decimal import Decimal

def generate_invoice_pdf(order):
    """Generate PDF invoice for an order"""
    html_string = render_to_string('orders/admin_invoice_pdf.html', {
        'order': order,
        'company': {
            'name': 'Veg Galore Africa',
            'address': 'Nairobi, Kenya',
            'phone': '+25406178795',
            'email': 'info@veggaloreafrica.com',
            'website': 'www.veggaloreafrica.com'
        }
    })
    
    html = HTML(string=html_string)
    pdf_file = html.write_pdf()
    
    response = HttpResponse(pdf_file, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="invoice_{order.order_number}.pdf"'
    return response




# orders/utils.py

def calculate_shipping_cost(order):
    """Calculate shipping cost based on order total or items"""
    # Simple implementation - adjust as needed
    if order.subtotal > 5000:
        return 0  # Free shipping for large orders
    elif order.subtotal > 2000:
        return 200
    else:
        return 500



# orders/utils.py - Fix the get_customer_info function

def get_customer_info(customer):
    """Safely get customer information with fallbacks"""
    shipping_address = getattr(customer, 'shipping_address', '') or ''
    
    # Get billing_address safely
    billing_address = getattr(customer, 'billing_address', '')
    if not billing_address:
        billing_address = shipping_address  # Fallback to shipping address
    
    return {
        'phone': getattr(customer, 'phone_number', '') or getattr(customer, 'phone', '') or '',
        'shipping_address': shipping_address,
        'billing_address': billing_address,
        'first_name': customer.first_name or customer.username,
        'last_name': customer.last_name or '',
        'email': customer.email,
    }