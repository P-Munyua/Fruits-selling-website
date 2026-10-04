from django.core.management.base import BaseCommand
from quickbooks_sync.services import create_quickbooks_invoice
from orders.models import Order
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Sync pending orders to QuickBooks'
    
    def handle(self, *args, **options):
        self.stdout.write('Starting QuickBooks sync...')
        
        # Get all unsynced confirmed orders
        pending_orders = Order.objects.filter(
            status__in=['confirmed', 'processing', 'completed'],
            quickbooks_invoice__isnull=True
        )
        
        if not pending_orders.exists():
            self.stdout.write('No pending orders to sync')
            return
        
        self.stdout.write(f'Found {pending_orders.count()} orders to sync')
        
        synced = 0
        failed = 0
        
        for order in pending_orders:
            self.stdout.write(f'Syncing order #{order.order_number}...')
            result = create_quickbooks_invoice(order)
            
            if result['success']:
                synced += 1
                self.stdout.write(self.style.SUCCESS(f'✓ Synced: {result["message"]}'))
            else:
                failed += 1
                self.stdout.write(self.style.ERROR(f'✗ Failed: {result["message"]}'))
        
        self.stdout.write(self.style.SUCCESS(f'Sync complete: {synced} synced, {failed} failed'))