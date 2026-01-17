from django.contrib import admin
from .models import Category, Product, Inventory, ProductImage

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'is_active')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)
    list_filter = ('is_active',)

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'variety', 'category', 'price', 'unit', 'unit_weight', 'is_active')
    list_filter = ('category', 'unit', 'is_active', 'created_at', 'origin')
    search_fields = ('name', 'description', 'variety')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'slug', 'description', 'category')
        }),
        ('Pricing & Units', {
            'fields': ('price', 'unit', 'unit_weight', 'variety', 'origin')
        }),
        ('Images & Status', {
            'fields': ('image', 'is_active', 'is_featured')
        }),
        ('Farmer Information', {
            'fields': ('farmer',),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1

@admin.register(Inventory)
class InventoryAdmin(admin.ModelAdmin):
    list_display = ('product', 'quantity', 'low_stock_threshold', 'is_low_stock', 'is_out_of_stock', 'updated_at')
    list_filter = ('updated_at', 'product__category')
    search_fields = ('product__name', 'product__variety')
    readonly_fields = ('updated_at', 'is_low_stock', 'is_out_of_stock')
    
    def is_low_stock(self, obj):
        return obj.is_low_stock()
    is_low_stock.boolean = True
    
    def is_out_of_stock(self, obj):
        return obj.is_out_of_stock()
    is_out_of_stock.boolean = True



from django.contrib import admin
from .models import Supplier, Purchase, PurchaseItem

@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ['name', 'contact_person', 'phone', 'email', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'contact_person', 'email']
    list_editable = ['is_active']
    ordering = ['name']

@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    list_display = ['id', 'supplier', 'purchase_date', 'total_amount', 'status', 'created_by', 'created_at']
    list_filter = ['status', 'purchase_date', 'supplier']
    search_fields = ['supplier__name', 'reference_number']
    readonly_fields = ['created_at', 'updated_at']
    date_hierarchy = 'purchase_date'

@admin.register(PurchaseItem)
class PurchaseItemAdmin(admin.ModelAdmin):
    list_display = ['purchase', 'product', 'quantity', 'unit_price', 'total_price']
    list_filter = ['purchase__supplier']
    search_fields = ['product__name', 'purchase__reference_number']




