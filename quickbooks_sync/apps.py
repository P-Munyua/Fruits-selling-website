# apps.py
from django.apps import AppConfig
import logging

logger = logging.getLogger(__name__)

class QuickbooksSyncConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'quickbooks_sync'
    verbose_name = 'QuickBooks Sync'

    def ready(self):
        """
        Import signals when app is ready
        """
        try:
            import quickbooks_sync.signals  # noqa
            logger.info("QuickBooks sync signals loaded successfully")
        except ImportError as e:
            logger.warning(f"Failed to import QuickBooks signals: {str(e)}")