from django.contrib import admin

from apps.core.admin_mixins import ProtectedDeleteAdminMixin
from apps.core.formatting import format_quetzales

from .models import Product


@admin.register(Product)
class ProductAdmin(ProtectedDeleteAdminMixin, admin.ModelAdmin):
    list_display = (
        "code",
        "name",
        "brand",
        "presentation",
        "purchase_cost_display",
        "sale_price_display",
        "stock",
        "available",
        "created_at",
        "created_by",
    )
    list_filter = ("available", "brand")
    search_fields = ("code", "name", "brand", "presentation")
    ordering = ("-created_at",)
    readonly_fields = ("created_by", "created_at", "updated_at")
    list_select_related = ("created_by",)

    @admin.display(description="Costo de compra", ordering="purchase_cost")
    def purchase_cost_display(self, obj: Product) -> str:
        return format_quetzales(obj.purchase_cost)

    @admin.display(description="Precio de venta", ordering="sale_price")
    def sale_price_display(self, obj: Product) -> str:
        return format_quetzales(obj.sale_price)

    def save_model(self, request, obj, form, change):
        if not change and not obj.created_by:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
