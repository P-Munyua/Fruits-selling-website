# signals.py - Complete QuickBooks Sync Signals

from django.db.models.signals import post_save, pre_save, post_delete
from django.dispatch import receiver
from django.conf import settings
from django.utils import timezone
from django.contrib.auth import get_user_model
from orders.models import Order, OrderItem
from .models import QuickBooksToken, QuickBooksInvoice, QuickBooksSyncLog
import logging

logger = logging.getLogger(__name__)

User = get_user_model()


# ============ HELPER FUNCTIONS ============

def has_active_quickbooks_connection() -> bool:
    """
    Check if there's an active QuickBooks connection
    
    Returns:
        True if a valid connection exists
    """
    try:
        token = QuickBooksToken.objects.filter(is_active=True).first()
        if token and not token.is_expired():
            return True
        return False
    except Exception as e:
        logger.error(f"Error checking QuickBooks connection: {str(e)}")
        return False


def should_sync_order(order) -> bool:
    """
    Determine if an order should be synced to QuickBooks
    
    Args:
        order: Order instance
        
    Returns:
        True if order should be synced
    """
    # Only sync orders with these statuses
    syncable_statuses = ['confirmed', 'processing', 'completed']
    
    if order.status not in syncable_statuses:
        return False
    
    # Don't sync if already has an invoice
    if hasattr(order, 'quickbooks_invoice') and order.quickbooks_invoice:
        return False
    
    # Don't sync if total is zero
    if order.total_amount <= 0:
        logger.info(f"Order #{order.order_number} has zero total - skipping sync")
        return False
    
    # Don't sync if no items
    if not order.items.exists():
        logger.info(f"Order #{order.order_number} has no items - skipping sync")
        return False
    
    return True


# ============ ORDER SYNC SIGNALS ============

@receiver(post_save, sender=Order)
def auto_sync_order_to_quickbooks(sender, instance, created, **kwargs):
    """
    Automatically sync order to QuickBooks when it's created or updated
    """
    # Check if QuickBooks is configured and connected
    if not has_active_quickbooks_connection():
        logger.debug("QuickBooks not connected - skipping auto-sync")
        return
    
    # Check if order should be synced
    if should_sync_order(instance):
        logger.info(f"Auto-syncing order #{instance.order_number} to QuickBooks...")
        
        try:
            # Import here to avoid circular imports
            from .services import create_quickbooks_invoice, sync_order_status_to_quickbooks
            
            # Check if order already has a QuickBooks invoice
            if hasattr(instance, 'quickbooks_invoice') and instance.quickbooks_invoice:
                # If status changed to cancelled/refunded, void the invoice
                if instance.status in ['cancelled', 'refunded']:
                    result = sync_order_status_to_quickbooks(instance)
                    if result['success']:
                        logger.info(f"✅ Order #{instance.order_number} invoice voided")
                    else:
                        logger.warning(f"❌ Failed to void invoice: {result['message']}")
                    return
            
            # Create invoice for confirmed/processing/completed orders
            if instance.status in ['confirmed', 'processing', 'completed']:
                result = create_quickbooks_invoice(instance)
                
                if result['success']:
                    logger.info(f"✅ Order #{instance.order_number} synced successfully - {result['message']}")
                else:
                    logger.warning(f"❌ Order #{instance.order_number} sync failed: {result['message']}")
                    
        except Exception as e:
            logger.error(f"Error auto-syncing order #{instance.order_number}: {str(e)}")
            # Log the error
            try:
                QuickBooksSyncLog.objects.create(
                    order=instance,
                    action='auto_sync',
                    status='error',
                    message=f'Auto-sync failed',
                    error_details=str(e),
                )
            except:
                pass


@receiver(pre_save, sender=Order)
def track_order_status_change(sender, instance, **kwargs):
    """
    Track order status changes to detect when to sync
    """
    if not instance.pk:
        return  # New order being created
    
    try:
        old_instance = Order.objects.get(pk=instance.pk)
        instance._old_status = old_instance.status
    except Order.DoesNotExist:
        instance._old_status = None


@receiver(post_save, sender=Order)
def sync_order_on_status_change(sender, instance, created, **kwargs):
    """
    Sync order when status changes to a syncable status
    """
    # Skip if this is a new order (handled by auto_sync_order_to_quickbooks)
    if created:
        return
    
    # Check if status changed
    old_status = getattr(instance, '_old_status', None)
    new_status = instance.status
    
    if old_status != new_status:
        logger.info(f"Order #{instance.order_number} status changed: {old_status} -> {new_status}")
        
        # Check if QuickBooks is connected
        if not has_active_quickbooks_connection():
            return
        
        # Import here to avoid circular imports
        from .services import create_quickbooks_invoice, sync_order_status_to_quickbooks
        
        # Check if order has a QuickBooks invoice
        if hasattr(instance, 'quickbooks_invoice') and instance.quickbooks_invoice:
            # If status changed to cancelled or refunded, void the invoice
            if new_status in ['cancelled', 'refunded']:
                try:
                    result = sync_order_status_to_quickbooks(instance)
                    if result['success']:
                        logger.info(f"✅ Invoice voided for order #{instance.order_number}")
                    else:
                        logger.warning(f"❌ Failed to void invoice: {result['message']}")
                except Exception as e:
                    logger.error(f"Error voiding invoice for order #{instance.order_number}: {str(e)}")
            
            # If status changed to confirmed/processing/completed but no invoice exists
            elif new_status in ['confirmed', 'processing', 'completed']:
                if not hasattr(instance, 'quickbooks_invoice') or not instance.quickbooks_invoice:
                    try:
                        result = create_quickbooks_invoice(instance)
                        if result['success']:
                            logger.info(f"✅ Invoice created for order #{instance.order_number}")
                        else:
                            logger.warning(f"❌ Failed to create invoice: {result['message']}")
                    except Exception as e:
                        logger.error(f"Error creating invoice for order #{instance.order_number}: {str(e)}")


# ============ TOKEN MANAGEMENT SIGNALS ============

@receiver(post_save, sender=QuickBooksToken)
def log_token_creation(sender, instance, created, **kwargs):
    """
    Log when a QuickBooks token is created or updated
    """
    if created:
        logger.info(f"New QuickBooks token created for user: {instance.user.email}")
    else:
        logger.info(f"QuickBooks token updated for user: {instance.user.email}")


# ============ SYNC LOG CLEANUP SIGNALS ============

@receiver(post_delete, sender=Order)
def cleanup_quickbooks_data_on_order_delete(sender, instance, **kwargs):
    """
    Clean up QuickBooks related data when an order is deleted
    """
    try:
        # Delete related sync logs
        QuickBooksSyncLog.objects.filter(order=instance).delete()
        
        # Delete QuickBooks invoice record (but keep the invoice in QuickBooks)
        if hasattr(instance, 'quickbooks_invoice') and instance.quickbooks_invoice:
            instance.quickbooks_invoice.delete()
            
        logger.info(f"Cleaned up QuickBooks data for order #{instance.order_number}")
    except Exception as e:
        logger.error(f"Error cleaning up QuickBooks data: {str(e)}")


# ============ BULK SYNC NOTIFICATION ============

@receiver(post_save, sender=Order)
def bulk_sync_check(sender, instance, created, **kwargs):
    """
    Check if we need to trigger bulk sync for many orders
    """
    if created and instance.status == 'confirmed':
        # Check if we have many pending orders
        pending_count = Order.objects.filter(
            status__in=['confirmed', 'processing'],
            quickbooks_invoice__isnull=True
        ).count()
        
        # If more than 5 pending orders, log a notification
        if pending_count > 5:
            logger.info(f"⚠️ {pending_count} pending orders awaiting QuickBooks sync")