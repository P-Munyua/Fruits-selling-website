from django.contrib.auth.decorators import user_passes_test
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.db.models import Q, Sum
from accounts.models import PaymentTracking
from accounts.models import CustomUser

def staff_required(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)

@user_passes_test(staff_required)
def payment_management(request):
    # Get filter parameters
    status_filter = request.GET.get('status', '')
    user_filter = request.GET.get('user', '')
    
    payments = PaymentTracking.objects.select_related('user').all()
    
    if status_filter:
        payments = payments.filter(status=status_filter)
    
    if user_filter:
        payments = payments.filter(
            Q(user__username__icontains=user_filter) |
            Q(user__kyc_document__institution_name__icontains=user_filter)
        )
    
    # Statistics
    total_outstanding = payments.filter(status__in=['pending', 'overdue']).aggregate(
        total=Sum('amount')
    )['total'] or 0
    
    overdue_payments = payments.filter(status='overdue')
    total_overdue = overdue_payments.aggregate(total=Sum('amount'))['total'] or 0
    
    context = {
        'payments': payments,
        'status_filter': status_filter,
        'user_filter': user_filter,
        'total_outstanding': total_outstanding,
        'total_overdue': total_overdue,
        'overdue_count': overdue_payments.count(),
    }
    return render(request, 'payments/management.html', context)

@user_passes_test(staff_required)
def mark_payment_paid(request, payment_id):
    payment = get_object_or_404(PaymentTracking, id=payment_id)
    
    if request.method == 'POST':
        payment.mark_as_paid()
        messages.success(request, f'Payment {payment.invoice_number} marked as paid.')
        return redirect('payments:management')
    
    return redirect('payments:management')

@user_passes_test(staff_required)
def client_accounts(request):
    """View all client accounts with their payment status"""
    # Get filter parameters
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    
    clients = CustomUser.objects.filter(
        Q(user_type__in=['Hotel', 'restaurant', 'hospital', 'school/Institution', 
                        'ngo/organization', 'Vegetable stores/supermarkets']) |
        Q(kyc_document__isnull=False)
    ).distinct()
    
    # Apply search filter
    if search_query:
        clients = clients.filter(
            Q(username__icontains=search_query) |
            Q(first_name__icontains=search_query) |
            Q(last_name__icontains=search_query) |
            Q(kyc_document__institution_name__icontains=search_query) |
            Q(email__icontains=search_query)
        )
    
    # Add payment status to each client
    total_outstanding = 0
    overdue_clients = []
    current_clients = []
    cod_clients = []
    
    for client in clients:
        if hasattr(client, 'payment_terms'):
            client.payment_status = client.payment_terms.get_payment_status()
            client.outstanding_balance = client.payment_tracking.filter(
                status__in=['pending', 'overdue']
            ).aggregate(total=Sum('amount'))['total'] or 0
            
            total_outstanding += client.outstanding_balance
            
            # Categorize clients
            if "OVERDUE" in client.payment_status:
                overdue_clients.append(client)
            elif "COD" in client.payment_status:
                cod_clients.append(client)
            else:
                current_clients.append(client)
        else:
            client.payment_status = "No payment terms"
            client.outstanding_balance = 0
            current_clients.append(client)
    
    # Apply status filter
    if status_filter == 'overdue':
        clients = [c for c in clients if c in overdue_clients]
    elif status_filter == 'cod':
        clients = [c for c in clients if c in cod_clients]
    elif status_filter == 'current':
        clients = [c for c in clients if c in current_clients]
    
    # Calculate statistics
    active_clients_count = len([c for c in clients if hasattr(c, 'payment_terms') and c.payment_terms.is_active])
    overdue_clients_count = len(overdue_clients)
    cod_clients_count = len(cod_clients)
    current_clients_count = len(current_clients)
    pending_kyc_count = clients.filter(kyc_document__status='pending').count()
    blocked_clients_count = len([c for c in clients if hasattr(c, 'payment_terms') and not c.payment_terms.can_place_order()])
    
    context = {
        'clients': clients,
        'search_query': search_query,
        'status_filter': status_filter,
        'total_outstanding': total_outstanding,
        'active_clients_count': active_clients_count,
        'overdue_clients_count': overdue_clients_count,
        'cod_clients_count': cod_clients_count,
        'current_clients_count': current_clients_count,
        'pending_kyc_count': pending_kyc_count,
        'blocked_clients_count': blocked_clients_count,
        'overdue_clients': overdue_clients[:5],  # Top 5 overdue for quick view
    }
    return render(request, 'payments/client_accounts.html', context)


