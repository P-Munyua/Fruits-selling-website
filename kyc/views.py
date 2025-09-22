# kyc/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponseForbidden
from django.utils import timezone
from django.core.mail import send_mail
from django.conf import settings
from .models import KYCDocument
from .forms import KYCForm

@login_required
def kyc_submission(request):
    # Check if user already has a KYC submission
    try:
        kyc_doc = KYCDocument.objects.get(user=request.user)
        if kyc_doc.is_approved():
            messages.info(request, 'Your KYC has already been approved.')
            return redirect('home')
        elif kyc_doc.status == 'pending':
            messages.info(request, 'Your KYC submission is pending review.')
            return redirect('kyc:status')
        elif kyc_doc.status == 'needs_revision':
            messages.warning(request, 'Your KYC needs revision. Please update your documents.')
    except KYCDocument.DoesNotExist:
        kyc_doc = None
    
    if request.method == 'POST':
        form = KYCForm(request.POST, request.FILES, instance=kyc_doc)
        if form.is_valid():
            kyc_document = form.save(commit=False)
            kyc_document.user = request.user
            
            # Set status based on whether it's new or revision
            if kyc_doc and kyc_doc.status == 'needs_revision':
                kyc_document.status = 'pending'  # Back to pending for review
                
            kyc_document.save()
            
            messages.success(request, 'KYC submitted successfully! It will be reviewed within 24-48 hours.')
            return redirect('kyc:status')
    else:
        form = KYCForm(instance=kyc_doc)
    
    return render(request, 'kyc/form.html', {'form': form})

@login_required
def kyc_status(request):
    try:
        kyc_doc = KYCDocument.objects.get(user=request.user)
    except KYCDocument.DoesNotExist:
        messages.warning(request, 'You need to complete KYC verification first.')
        return redirect('kyc:submit')
    
    return render(request, 'kyc/status.html', {'kyc_doc': kyc_doc})

# Admin views
# kyc/views.py (add these imports)
from django.http import HttpResponse, FileResponse
from django.conf import settings
import os

# Add this view for document downloading
@login_required
def download_document(request, kyc_id, document_type):
    if not request.user.is_staff:
        return HttpResponseForbidden("Access denied. Admin only.")
    
    kyc_doc = get_object_or_404(KYCDocument, id=kyc_id)
    
    # Get the document file based on type
    if document_type == 'brc':
        document_file = kyc_doc.business_registration_certificate
    elif document_type == 'kra':
        document_file = kyc_doc.kra_pin_certificate
    elif document_type == 'id':
        document_file = kyc_doc.id_document
    else:
        messages.error(request, 'Invalid document type.')
        return redirect('kyc:review_detail', kyc_id=kyc_id)
    
    if not document_file:
        messages.error(request, 'Document not found.')
        return redirect('kyc:review_detail', kyc_id=kyc_id)
    
    # Serve the file for download
    response = FileResponse(document_file.open(), as_attachment=True, filename=document_file.name)
    return response

# Update the kyc_dashboard view to include counts for all statuses
@login_required
def kyc_dashboard(request):
    if not request.user.is_staff:
        return HttpResponseForbidden("Access denied. Admin only.")
    
    pending_count = KYCDocument.objects.filter(status='pending').count()
    needs_revision_count = KYCDocument.objects.filter(status='needs_revision').count()
    approved_count = KYCDocument.objects.filter(status='approved').count()
    rejected_count = KYCDocument.objects.filter(status='rejected').count()
    
    recent_submissions = KYCDocument.objects.all().order_by('-submitted_at')[:10]
    
    return render(request, 'kyc/admin/dashboard.html', {
        'pending_count': pending_count,
        'needs_revision_count': needs_revision_count,
        'approved_count': approved_count,
        'rejected_count': rejected_count,
        'recent_submissions': recent_submissions,
    })

# Update the kyc_review_list view to pass counts for the tabs
@login_required
def kyc_review_list(request, status='pending'):
    if not request.user.is_staff:
        return HttpResponseForbidden("Access denied. Admin only.")
    
    submissions = KYCDocument.objects.filter(status=status).order_by('-submitted_at')
    
    # Get counts for all statuses for the tabs
    pending_count = KYCDocument.objects.filter(status='pending').count()
    needs_revision_count = KYCDocument.objects.filter(status='needs_revision').count()
    approved_count = KYCDocument.objects.filter(status='approved').count()
    rejected_count = KYCDocument.objects.filter(status='rejected').count()
    
    return render(request, 'kyc/admin/review_list.html', {
        'submissions': submissions,
        'status_filter': status,
        'pending_count': pending_count,
        'needs_revision_count': needs_revision_count,
        'approved_count': approved_count,
        'rejected_count': rejected_count,
    })

@login_required
def kyc_review_detail(request, kyc_id):
    if not request.user.is_staff:
        return HttpResponseForbidden("Access denied. Admin only.")
    
    kyc_doc = get_object_or_404(KYCDocument, id=kyc_id)
    
    if request.method == 'POST':
        new_status = request.POST.get('status')
        review_notes = request.POST.get('review_notes', '')
        
        if new_status in dict(KYCDocument.STATUS_CHOICES):
            # Update KYC status
            kyc_doc.status = new_status
            kyc_doc.review_notes = review_notes
            kyc_doc.reviewed_at = timezone.now()
            kyc_doc.save()
            
            # Send notification to user
            kyc_doc.send_status_notification()
            
            messages.success(request, f'KYC status updated to {kyc_doc.get_status_display()}')
            return redirect('kyc:review_list', status='pending')
    
    return render(request, 'kyc/admin/review_detail.html', {'kyc_doc': kyc_doc})

@login_required
def kyc_document_view(request, kyc_id, document_type):
    if not request.user.is_staff:
        return HttpResponseForbidden("Access denied. Admin only.")
    
    kyc_doc = get_object_or_404(KYCDocument, id=kyc_id)
    
    # Get the document file based on type
    if document_type == 'brc':
        document_file = kyc_doc.business_registration_certificate
    elif document_type == 'kra':
        document_file = kyc_doc.kra_pin_certificate
    elif document_type == 'id':
        document_file = kyc_doc.id_document
    else:
        messages.error(request, 'Invalid document type.')
        return redirect('kyc:review_detail', kyc_id=kyc_id)
    
    if not document_file:
        messages.error(request, 'Document not found.')
        return redirect('kyc:review_detail', kyc_id=kyc_id)
    
    # Serve the file (this is a simplified version)
    response = HttpResponse(document_file.read(), content_type='application/pdf')
    response['Content-Disposition'] = f'inline; filename="{document_file.name}"'
    return response




