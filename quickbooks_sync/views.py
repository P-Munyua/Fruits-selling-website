# views.py - Updated to handle realm_id properly

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib import messages
from django.http import HttpResponse
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from .models import QuickBooksToken, QuickBooksInvoice, QuickBooksSyncLog
from .services import QuickBooksService, create_quickbooks_invoice
from orders.models import Order
import logging
import secrets

logger = logging.getLogger(__name__)

def staff_required(user):
    """Check if user is staff or superuser"""
    return user.is_authenticated and (user.is_staff or user.is_superuser)

@login_required
@user_passes_test(staff_required)
def quickbooks_connect(request):
    """
    Initiate QuickBooks OAuth connection
    """
    service = QuickBooksService()
    
    # Generate state for CSRF protection
    state = secrets.token_urlsafe(32)
    request.session['quickbooks_oauth_state'] = state
    
    # Get auth URL
    auth_url, error = service.get_auth_url(state=state)
    
    if error:
        messages.error(request, f"Failed to generate auth URL: {error}")
        return render(request, 'quickbooks_sync/connect.html', {'error': error})
    
    # Check if already connected
    try:
        token = QuickBooksToken.objects.filter(user=request.user, is_active=True).first()
        is_connected = token is not None and not token.is_expired()
        token_expires = token.expires_at if token else None
    except Exception as e:
        logger.error(f"Error checking token status: {str(e)}")
        is_connected = False
        token_expires = None
    
    context = {
        'auth_url': auth_url,
        'is_connected': is_connected,
        'token_expires': token_expires,
        'redirect_uri': settings.QUICKBOOKS_REDIRECT_URI,
        'environment': settings.QUICKBOOKS_ENVIRONMENT,
    }
    
    return render(request, 'quickbooks_sync/connect.html', context)

@login_required
@user_passes_test(staff_required)
def quickbooks_callback(request):
    """
    Handle QuickBooks OAuth callback
    """
    # Get parameters from the callback
    code = request.GET.get('code')
    realm_id = request.GET.get('realmId')
    state = request.GET.get('state')
    error = request.GET.get('error')
    error_description = request.GET.get('error_description')
    
    logger.info(f"Callback received - Code: {bool(code)}, Realm ID: {realm_id}")
    logger.info(f"Error: {error}, Description: {error_description}")
    
    # Check for errors from QuickBooks
    if error:
        messages.error(request, f"QuickBooks error: {error_description or error}")
        return redirect('quickbooks_sync:connect')
    
    # Validate state parameter
    expected_state = request.session.get('quickbooks_oauth_state')
    if not expected_state or state != expected_state:
        messages.error(request, "Security verification failed. Please try again.")
        request.session.pop('quickbooks_oauth_state', None)
        return redirect('quickbooks_sync:connect')
    
    # Clean up session
    request.session.pop('quickbooks_oauth_state', None)
    
    # Check for authorization code
    if not code:
        messages.error(request, "No authorization code provided")
        return redirect('quickbooks_sync:connect')
    
    try:
        # Exchange code for tokens
        service = QuickBooksService()
        token_data = service.exchange_code_for_tokens(code)
        
        # Use realm_id from callback if not in token response
        if not token_data.get('realm_id') and realm_id:
            token_data['realm_id'] = realm_id
            logger.info(f"Using realm_id from callback: {realm_id}")
        
        if not token_data.get('realm_id'):
            logger.warning("No realm_id available. The token will be created without it.")
        
        # Save or update token
        token, created = QuickBooksToken.objects.get_or_create(
            user=request.user,
            defaults={
                'access_token': token_data['access_token'],
                'refresh_token': token_data['refresh_token'],
                'realm_id': token_data.get('realm_id', ''),  # Use empty string if None
                'expires_at': timezone.now() + timedelta(seconds=token_data['expires_in']),
                'is_active': True,
            }
        )
        
        if not created:
            token.access_token = token_data['access_token']
            token.refresh_token = token_data['refresh_token']
            token.realm_id = token_data.get('realm_id', token.realm_id or '')
            token.expires_at = timezone.now() + timedelta(seconds=token_data['expires_in'])
            token.is_active = True
            token.save()
        
        messages.success(request, "✅ QuickBooks connected successfully!")
        return redirect('quickbooks_sync:dashboard')
        
    except Exception as e:
        logger.error(f"Callback error: {str(e)}")
        messages.error(request, f"Failed to connect to QuickBooks: {str(e)}")
        return redirect('quickbooks_sync:connect')

@login_required
@user_passes_test(staff_required)
def quickbooks_dashboard(request):
    """
    QuickBooks sync dashboard
    """
    # Check connection status
    try:
        token = QuickBooksToken.objects.filter(is_active=True).first()
        is_connected = token is not None and not token.is_expired()
    except Exception as e:
        logger.error(f"Error checking connection: {str(e)}")
        is_connected = False
    
    # Get statistics
    total_invoices = QuickBooksInvoice.objects.count()
    synced_orders = Order.objects.filter(quickbooks_invoice__isnull=False).count()
    total_orders = Order.objects.count()
    sync_logs = QuickBooksSyncLog.objects.all()[:20]
    
    # Get pending orders
    pending_orders = Order.objects.filter(
        status__in=['confirmed', 'processing', 'completed'],
        quickbooks_invoice__isnull=True
    )
    
    context = {
        'is_connected': is_connected,
        'total_invoices': total_invoices,
        'synced_orders': synced_orders,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'pending_count': pending_orders.count(),
        'sync_logs': sync_logs,
        'environment': settings.QUICKBOOKS_ENVIRONMENT,
    }
    
    return render(request, 'quickbooks_sync/dashboard.html', context)

@login_required
@user_passes_test(staff_required)
def sync_order(request, order_id):
    """
    Manually sync a specific order to QuickBooks
    """
    order = get_object_or_404(Order, id=order_id)
    
    # Check if already synced
    if hasattr(order, 'quickbooks_invoice') and order.quickbooks_invoice:
        messages.warning(request, f"Order #{order.order_number} already has a QuickBooks invoice")
        return redirect('quickbooks_sync:dashboard')
    
    # Check if order is eligible for sync
    if order.status not in ['confirmed', 'processing', 'completed']:
        messages.warning(request, f"Order #{order.order_number} is not in a syncable status")
        return redirect('quickbooks_sync:dashboard')
    
    # Sync the order
    result = create_quickbooks_invoice(order)
    
    if result['success']:
        messages.success(request, f"✅ Invoice created for order #{order.order_number}: {result['message']}")
    else:
        messages.error(request, f"❌ Failed to sync order #{order.order_number}: {result['message']}")
    
    return redirect('quickbooks_sync:dashboard')

@login_required
@user_passes_test(staff_required)
def sync_all_pending(request):
    """
    Sync all pending orders to QuickBooks
    """
    # Get pending orders
    pending_orders = Order.objects.filter(
        status__in=['confirmed', 'processing', 'completed'],
        quickbooks_invoice__isnull=True
    )
    
    if not pending_orders.exists():
        messages.info(request, "No pending orders to sync")
        return redirect('quickbooks_sync:dashboard')
    
    # Sync each order
    synced = 0
    failed = 0
    errors = []
    
    for order in pending_orders:
        result = create_quickbooks_invoice(order)
        if result['success']:
            synced += 1
        else:
            failed += 1
            errors.append(f"Order #{order.order_number}: {result['message']}")
    
    # Show results
    if synced > 0:
        messages.success(request, f"✅ Synced {synced} orders successfully")
    
    if failed > 0:
        for error in errors[:5]:  # Show first 5 errors
            messages.error(request, f"❌ {error}")
        if len(errors) > 5:
            messages.warning(request, f"And {len(errors) - 5} more errors...")
    
    return redirect('quickbooks_sync:dashboard')

@login_required
@user_passes_test(staff_required)
def quickbooks_disconnect(request):
    """
    Disconnect QuickBooks
    """
    if request.method == 'POST':
        try:
            # Deactivate the token
            token = QuickBooksToken.objects.filter(user=request.user).first()
            if token:
                token.is_active = False
                token.save()
                messages.success(request, "✅ QuickBooks disconnected successfully")
            else:
                messages.info(request, "No active QuickBooks connection found")
        except Exception as e:
            logger.error(f"Error disconnecting: {str(e)}")
            messages.error(request, f"Failed to disconnect: {str(e)}")
        
        return redirect('quickbooks_sync:dashboard')
    
    return render(request, 'quickbooks_sync/disconnect.html')

@login_required
@user_passes_test(staff_required)
def quickbooks_test_connection(request):
    """
    Test the QuickBooks connection
    """
    try:
        # Get active token
        token = QuickBooksToken.objects.filter(is_active=True).first()
        if not token:
            messages.error(request, "No active QuickBooks connection found")
            return redirect('quickbooks_sync:dashboard')
        
        # Check if token is expired
        if token.is_expired():
            messages.warning(request, "Token is expired. Please reconnect.")
            return redirect('quickbooks_sync:connect')
        
        # Test the connection
        service = QuickBooksService(
            access_token=token.access_token,
            refresh_token=token.refresh_token,
            realm_id=token.realm_id
        )
        
        if service.test_connection():
            messages.success(request, "✅ QuickBooks connection is working!")
        else:
            messages.error(request, "❌ QuickBooks connection test failed")
            
    except Exception as e:
        logger.error(f"Connection test error: {str(e)}")
        messages.error(request, f"Connection test failed: {str(e)}")
    
    return redirect('quickbooks_sync:dashboard')