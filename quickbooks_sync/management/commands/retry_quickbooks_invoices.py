# management/commands/retry_quickbooks_invoices.py

from django.core.management.base import BaseCommand
from django.utils import timezone
from orders.models import Order
from quickbooks_sync.services import create_quickbooks_invoice
from quickbooks_sync.models import QuickBooksSyncLog
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Retry failed QuickBooks invoice creations'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=7,
            help='Number of days to look back for failed orders'
        )
    
    def handle(self, *args, **options):
        days = options['days']
        cutoff_date = timezone.now() - timezone.timedelta(days=days)
        
        self.stdout.write(f'Retrying QuickBooks invoices from the last {days} days...')
        
        # Get orders that don't have QuickBooks invoices
        pending_orders = Order.objects.filter(
            status__in=['confirmed', 'processing', 'completed'],
            quickbooks_invoice__isnull=True,
            created_at__gte=cutoff_date
        )
        
        count = pending_orders.count()
        self.stdout.write(f'Found {count} orders without QuickBooks invoices')
        
        if count == 0:
            self.stdout.write('No orders to process')
            return
        
        success_count = 0
        failed_count = 0
        
        for order in pending_orders:
            self.stdout.write(f'Processing order #{order.order_number}...')
            result = create_quickbooks_invoice(order)
            
            if result['success']:
                success_count += 1
                self.stdout.write(self.style.SUCCESS(f'  ✅ Invoice created: {result["message"]}'))
            else:
                failed_count += 1
                self.stdout.write(self.style.ERROR(f'  ❌ Failed: {result["message"]}'))
        
        self.stdout.write(self.style.SUCCESS(f'\nCompleted: {success_count} successful, {failed_count} failed'))