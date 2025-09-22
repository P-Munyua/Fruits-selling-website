# orders/admin_simple.py
from django.contrib import admin
from .models import Order, OrderItem

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('product', 'quantity', 'price')

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('order_number', 'user', 'status', 'total_amount', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('order_number', 'user__username', 'user__email')
    readonly_fields = ('order_number', 'created_at', 'updated_at')
    inlines = [OrderItemInline]
    
    # Simple actions list to avoid the iteration error
    actions = ['mark_as_processed']
    
    fieldsets = (
        ('Order Information', {'fields': ('order_number', 'user', 'status', 'total_amount')}),
        ('Timestamps', {'fields': ('created_at', 'updated_at')}),
    )
    
    def mark_as_processed(self, request, queryset):
        queryset.update(status='processed')
    mark_as_processed.short_description = "Mark selected orders as processed"

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('order', 'product', 'quantity', 'price')
    list_filter = ('order__status',)
    search_fields = ('order__order_number', 'product__name')