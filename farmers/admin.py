from django.contrib import admin
from django.utils import timezone
from .models import Farmer, Harvest, FarmerProduct

class HarvestInline(admin.TabularInline):
    model = Harvest
    extra = 0
    readonly_fields = ['days_until_harvest_display']
    fields = ['product_name', 'harvest_date', 'expected_volume', 'status', 'days_until_harvest_display']
    
    def days_until_harvest_display(self, obj):
        days = obj.days_until_harvest
        if days < 0:
            return f"Overdue by {abs(days)} days"
        elif days == 0:
            return "Today"
        else:
            return f"In {days} days"
    days_until_harvest_display.short_description = "Harvest Timeline"

@admin.register(Farmer)
class FarmerAdmin(admin.ModelAdmin):
    list_display = ('farm_name', 'user', 'location', 'is_verified', 'created_at', 'upcoming_harvests_count')
    list_filter = ('is_verified', 'created_at', 'location')
    search_fields = ('farm_name', 'user__username', 'user__email', 'location')
    readonly_fields = ('created_at', 'upcoming_harvests_count', 'total_upcoming_volume')
    inlines = [HarvestInline]
    
    fieldsets = (
        ('Farmer Information', {'fields': ('user', 'farm_name', 'location', 'is_verified')}),
        ('Description', {'fields': ('description',)}),
        ('Harvest Summary', {'fields': ('upcoming_harvests_count', 'total_upcoming_volume')}),
        ('Timestamps', {'fields': ('created_at',)}),
    )
    
    def upcoming_harvests_count(self, obj):
        return obj.upcoming_harvests.count()
    upcoming_harvests_count.short_description = 'Upcoming Harvests'

@admin.register(Harvest)
class HarvestAdmin(admin.ModelAdmin):
    list_display = ('product_name', 'farmer', 'harvest_date', 'expected_volume', 'status', 'days_until_harvest_display')
    list_filter = ('status', 'harvest_date', 'created_at', 'farmer__farm_name')
    search_fields = ('product_name', 'farmer__farm_name', 'location')
    readonly_fields = ('created_at', 'updated_at', 'days_until_harvest_display')
    date_hierarchy = 'harvest_date'
    
    fieldsets = (
        ('Harvest Information', {'fields': ('farmer', 'product_name', 'product_variety', 'harvest_date', 'expected_volume')}),
        ('Location & Description', {'fields': ('location', 'description')}),
        ('Status & Media', {'fields': ('status', 'photo')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at', 'days_until_harvest_display')}),
    )
    
    def days_until_harvest_display(self, obj):
        days = obj.days_until_harvest
        if days < 0:
            return f"❌ Overdue by {abs(days)} days"
        elif days == 0:
            return "🟡 Harvest today!"
        elif days <= 7:
            return f"🟠 Harvest in {days} days"
        else:
            return f"🟢 Harvest in {days} days"
    days_until_harvest_display.short_description = "Harvest Timeline"

@admin.register(FarmerProduct)
class FarmerProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'farmer', 'price', 'unit', 'is_available', 'created_at')
    list_filter = ('is_available', 'unit', 'created_at')
    search_fields = ('name', 'farmer__farm_name', 'variety')
    readonly_fields = ('created_at', 'updated_at')