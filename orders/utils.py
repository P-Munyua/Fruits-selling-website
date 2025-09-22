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



