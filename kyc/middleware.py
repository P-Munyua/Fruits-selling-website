# kyc/middleware.py
from django.shortcuts import redirect
from django.urls import reverse
from .models import KYCDocument

class KYCMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.allowed_paths = [
            '/',
            '/accounts/login/',
            '/accounts/logout/',
            '/accounts/register/',
            '/kyc/submit/',
            '/kyc/status/',
            '/about/',
            '/contact/',
            '/blog/',
        ]
    
    def __call__(self, request):
        response = self.get_response(request)
        
        # Skip middleware for anonymous users and staff
        if not request.user.is_authenticated or request.user.is_staff:
            return response
        
        # Check if path is allowed without KYC
        if any(request.path.startswith(path) for path in self.allowed_paths):
            return response
        
        # Check KYC status
        try:
            kyc_doc = KYCDocument.objects.get(user=request.user)
            if kyc_doc.is_approved():
                return response
            else:
                # Redirect to KYC status page if not approved
                return redirect('kyc:status')
        except KYCDocument.DoesNotExist:
            # Redirect to KYC submission if no KYC exists
            return redirect('kyc:submit')
        
        return response