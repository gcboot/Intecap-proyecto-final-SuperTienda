from django.contrib import admin

from apps.core.admin_mixins import ProtectedDeleteAdminMixin

from .models import Customer, Seller


class BasePersonAdmin(ProtectedDeleteAdminMixin, admin.ModelAdmin):
    list_display = (
        "dpi",
        "first_name",
        "last_name",
        "phones",
        "email",
        "is_active",
        "created_at",
    )
    list_filter = ("is_active", "created_at")
    search_fields = ("dpi", "first_name", "last_name", "phones", "email")
    ordering = ("last_name", "first_name")
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        (
            "Identificación y datos personales",
            {"fields": ("dpi", "first_name", "last_name", "is_active")},
        ),
        (
            "Información de contacto",
            {"fields": ("phones", "email", "address")},
        ),
        (
            "Auditoría",
            {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
        ),
    )


@admin.register(Customer)
class CustomerAdmin(BasePersonAdmin):
    pass


@admin.register(Seller)
class SellerAdmin(BasePersonAdmin):
    pass
