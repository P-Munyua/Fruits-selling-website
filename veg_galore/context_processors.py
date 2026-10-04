from django.conf import settings

def quickbooks_settings(request):
    """Add QuickBooks settings to template context"""
    return {
        'settings': {
            'QUICKBOOKS_CLIENT_ID': settings.QUICKBOOKS_CLIENT_ID,
            'QUICKBOOKS_ENVIRONMENT': settings.QUICKBOOKS_ENVIRONMENT,
            'QUICKBOOKS_REDIRECT_URI': settings.QUICKBOOKS_REDIRECT_URI,
        },
        'debug': settings.DEBUG,
    }