from django.contrib import admin
from .models import Product




@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "brand", "purchase_cost", "sale_price", "stock", "available", "created_at", "created_by")
    list_filter = ("available", "brand")
    search_fields = ("code", "name", "brand")
    ordering = ("-created_at",)
    readonly_fields = ("created_by", "created_at", "updated_at")

    def save_model(self, request, obj, form, change):
        if not change and not obj.created_by:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)