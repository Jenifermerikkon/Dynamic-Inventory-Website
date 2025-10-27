from django.contrib import admin
from .models import Product, StockTransaction, Bill, BillItem

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name','bags_per_box','stock_bags','stock_boxes','selling_price')

@admin.register(StockTransaction)
class StockTransactionAdmin(admin.ModelAdmin):
    list_display = ('product','txn_type','boxes','loose_bags','date')

class BillItemInline(admin.TabularInline):
    model = BillItem
    extra = 0

@admin.register(Bill)
class BillAdmin(admin.ModelAdmin):
    list_display = ('id','customer_name','date','total_amount')
    inlines = [BillItemInline]
