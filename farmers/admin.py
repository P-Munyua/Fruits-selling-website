from django.contrib import admin
from .models import Farmer

@admin.register(Farmer)
class FarmerAdmin(admin.ModelAdmin):
    list_display = ('user', 'farm_name', 'location', 'is_verified', 'created_at')
    list_filter = ('is_verified', 'created_at', 'location')
    search_fields = ('farm_name', 'user__username', 'user__email', 'location')
    readonly_fields = ('created_at',)
    
    fieldsets = (
        ('Farmer Information', {'fields': ('user', 'farm_name', 'location', 'is_verified')}),
        ('Description', {'fields': ('description',)}),
        ('Timestamps', {'fields': ('created_at',)}),
    )