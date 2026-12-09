from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.http import Http404, HttpResponse
from django.urls import path, reverse
from django.utils.html import format_html

from apps.core.admin_mixins import ProtectedDeleteAdminMixin
from apps.core.formatting import format_quetzales

from .forms import SaleDetailForm, SaleDetailInlineForm, SaleDetailInlineFormSet
from .models import OutOfStockAttempt, Sale, SaleDetail
from .reports import (
    MonthlyOutOfStockPDFReport,
    SaleInvoicePDFReport,
    SelectedSalesPDFReport,
)
from .selectors import (
    get_monthly_out_of_stock_report_data,
    get_out_of_stock_attempts,
    get_sale_details_with_subtotals,
    get_sale_for_invoice,
    get_sales_for_summary_report,
    get_sales_with_totals,
)
from .services import SaleService


class SaleDetailInline(admin.TabularInline):
    model = SaleDetail
    form = SaleDetailInlineForm
    formset = SaleDetailInlineFormSet
    extra = 1
    fields = ("product", "quantity", "unit_price", "subtotal_display")
    readonly_fields = ("subtotal_display",)

    def get_formset(self, request, obj=None, **kwargs):
        formset_cls = super().get_formset(request, obj, **kwargs)

        class RequestInjectedFormSet(formset_cls):
            def __init__(self, *args, **fs_kwargs):
                fs_kwargs["request"] = request
                super().__init__(*args, **fs_kwargs)

        return RequestInjectedFormSet

    @admin.display(description="Subtotal")
    def subtotal_display(self, obj: SaleDetail) -> str:
        if not obj or not obj.pk:
            return "Se calcula al guardar"
        return format_quetzales(obj.subtotal)


class SaleOutOfStockInline(admin.TabularInline):
    model = OutOfStockAttempt
    extra = 0
    can_delete = False
    fields = ("product", "requested_quantity", "invoice_charge_display", "unit_price_display", "lost_amount_display", "attempted_at")
    readonly_fields = fields
    verbose_name = "Producto agotado incluido en factura (Q 0.00)"
    verbose_name_plural = "Productos agotados incluidos en la factura (sin cobro Q 0.00)"

    def has_add_permission(self, request, obj=None):
        return False

    @admin.display(description="Cobro en factura")
    def invoice_charge_display(self, obj: OutOfStockAttempt) -> str:
        return "0 u. · Q 0.00 (Agotado)"

    @admin.display(description="Precio ref. (Q)")
    def unit_price_display(self, obj: OutOfStockAttempt) -> str:
        return format_quetzales(obj.unit_price)

    @admin.display(description="Venta perdida (Q)")
    def lost_amount_display(self, obj: OutOfStockAttempt) -> str:
        return format_quetzales(obj.lost_amount)


@admin.register(Sale)
class SaleAdmin(ProtectedDeleteAdminMixin, admin.ModelAdmin):
    list_display = (
        "sale_code",
        "date_time",
        "customer",
        "seller",
        "items_count_display",
        "total_display",
        "invoice_pdf_button",
    )
    list_filter = ("date_time", "seller", "customer")
    search_fields = (
        "id",
        "customer__first_name",
        "customer__last_name",
        "customer__dpi",
        "seller__first_name",
        "seller__last_name",
        "seller__dpi",
    )
    ordering = ("-date_time", "-id")
    date_hierarchy = "date_time"
    readonly_fields = ("total_display", "invoice_pdf_button", "created_at", "updated_at")
    inlines = (SaleDetailInline, SaleOutOfStockInline)
    actions = ("generate_selected_sales_pdf",)

    fieldsets = (
        (
            "Información de la venta",
            {"fields": ("date_time", "seller", "customer", "total_display", "invoice_pdf_button")},
        ),
        (
            "Auditoría",
            {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
        ),
    )

    def get_queryset(self, request):
        return get_sales_with_totals()

    def get_urls(self):
        custom_urls = [
            path(
                "<int:sale_id>/factura-pdf/",
                self.admin_site.admin_view(self.invoice_pdf_view),
                name="sales_sale_invoice_pdf",
            ),
        ]
        return custom_urls + super().get_urls()

    def invoice_pdf_view(self, request, sale_id: int) -> HttpResponse:
        if not self.has_view_permission(request):
            raise PermissionDenied("No tiene permisos para generar facturas PDF.")
        try:
            sale = get_sale_for_invoice(sale_id)
        except Sale.DoesNotExist as exc:
            raise Http404("La venta solicitada no existe.") from exc
        pdf_bytes = SaleInvoicePDFReport(sale).render()
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'inline; filename="factura_venta_{sale.pk:06d}.pdf"'
        return response

    @admin.action(
        description="Generar informe PDF de las ventas seleccionadas",
        permissions=["view"],
    )
    def generate_selected_sales_pdf(self, request, queryset):
        optimized_sales = get_sales_for_summary_report(queryset)
        pdf_bytes = SelectedSalesPDFReport(optimized_sales).render()
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = 'inline; filename="informe_ventas_seleccionadas.pdf"'
        return response

    @admin.display(description="No. Venta", ordering="id")
    def sale_code(self, obj: Sale) -> str:
        return f"#{obj.pk:06d}"

    @admin.display(description="Líneas", ordering="items_count")
    def items_count_display(self, obj: Sale) -> int:
        return getattr(obj, "items_count", obj.details.count())

    @admin.display(description="Total (Q)", ordering="total_amount")
    def total_display(self, obj: Sale) -> str:
        if not obj or not obj.pk:
            return format_quetzales(0)
        return format_quetzales(obj.total)

    @admin.display(description="Factura PDF")
    def invoice_pdf_button(self, obj: Sale) -> str:
        if not obj or not obj.pk:
            return "Disponible al guardar"
        url = reverse("admin:sales_sale_invoice_pdf", args=[obj.pk])
        return format_html(
            '<a class="button" href="{}" target="_blank" '
            'style="padding:4px 10px;border-radius:4px;white-space:nowrap;">Factura PDF</a>',
            url,
        )

    def save_formset(self, request, form, formset, change):
        if formset.model is OutOfStockAttempt:
            return super().save_formset(request, form, formset, change)
        instances = formset.save(commit=False)
        for deleted_obj in formset.deleted_objects:
            if isinstance(deleted_obj, SaleDetail):
                SaleService.delete_sale_detail_with_stock_restore(detail=deleted_obj)
            else:
                deleted_obj.delete()

        for obj in instances:
            if isinstance(obj, SaleDetail):
                result = SaleService.process_inline_sale_detail(
                    detail=obj,
                    attempted_by=request.user,
                )
                if result.warning_message:
                    self.message_user(request, result.warning_message, level=messages.WARNING)
            else:
                obj.save()
        formset.save_m2m()


@admin.register(SaleDetail)
class SaleDetailAdmin(ProtectedDeleteAdminMixin, admin.ModelAdmin):
    form = SaleDetailForm
    list_display = (
        "sale",
        "product",
        "quantity",
        "unit_price_display",
        "subtotal_display",
        "created_at",
    )
    list_filter = ("sale__date_time", "product")
    search_fields = (
        "sale__id",
        "product__code",
        "product__name",
        "sale__customer__first_name",
        "sale__customer__last_name",
    )
    ordering = ("-sale__date_time", "-id")
    readonly_fields = ("subtotal_display", "created_at", "updated_at")
    fieldsets = (
        (
            "Detalle de producto en la venta",
            {"fields": ("sale", "product", "quantity", "unit_price", "subtotal_display")},
        ),
        (
            "Auditoría",
            {"fields": ("created_at", "updated_at"), "classes": ("collapse",)},
        ),
    )

    def get_queryset(self, request):
        return get_sale_details_with_subtotals()

    def get_form(self, request, obj=None, **kwargs):
        form_cls = super().get_form(request, obj, **kwargs)

        class RequestInjectedForm(form_cls):
            def __init__(self, *args, **form_kwargs):
                form_kwargs["request"] = request
                super().__init__(*args, **form_kwargs)

        return RequestInjectedForm

    def save_model(self, request, obj, form, change):
        SaleService.save_sale_detail_with_stock_adjustment(
            detail=obj,
            attempted_by=request.user,
        )

    def delete_model(self, request, obj):
        SaleService.delete_sale_detail_with_stock_restore(detail=obj)

    def delete_queryset(self, request, queryset):
        for detail in queryset:
            SaleService.delete_sale_detail_with_stock_restore(detail=detail)

    @admin.display(description="Precio actual (Q)", ordering="unit_price")
    def unit_price_display(self, obj: SaleDetail) -> str:
        return format_quetzales(obj.unit_price)

    @admin.display(description="Subtotal (Q)", ordering="subtotal_amount")
    def subtotal_display(self, obj: SaleDetail) -> str:
        if not obj or not obj.pk:
            return "Se calcula al guardar"
        return format_quetzales(obj.subtotal)


@admin.register(OutOfStockAttempt)
class OutOfStockAttemptAdmin(ProtectedDeleteAdminMixin, admin.ModelAdmin):
    change_list_template = "admin/sales/outofstockattempt/change_list.html"
    list_display = (
        "product",
        "requested_quantity",
        "unit_price_display",
        "lost_amount_display",
        "available_stock",
        "sale",
        "customer",
        "seller",
        "attempted_by",
        "attempted_at",
    )
    list_filter = ("attempted_at", "product", "seller")
    search_fields = (
        "product__code",
        "product__name",
        "customer__first_name",
        "customer__last_name",
        "seller__first_name",
        "seller__last_name",
    )
    ordering = ("-attempted_at", "-id")
    date_hierarchy = "attempted_at"
    actions = ("generate_monthly_lost_sales_pdf",)
    readonly_fields = (
        "sale",
        "product",
        "seller",
        "customer",
        "requested_quantity",
        "available_stock",
        "unit_price",
        "lost_amount",
        "attempted_by",
        "attempted_at",
    )

    def get_queryset(self, request):
        return get_out_of_stock_attempts()

    def get_urls(self):
        custom_urls = [
            path(
                "agotados-mensual-pdf/",
                self.admin_site.admin_view(self.monthly_lost_sales_pdf_view),
                name="sales_outofstockattempt_monthly_pdf",
            ),
        ]
        return custom_urls + super().get_urls()

    def monthly_lost_sales_pdf_view(self, request) -> HttpResponse:
        if not self.has_view_permission(request):
            raise PermissionDenied("No tiene permisos para generar el informe de agotados por mes.")
        changelist = self.get_changelist_instance(request)
        filtered_qs = changelist.get_queryset(request)
        report_data = get_monthly_out_of_stock_report_data(filtered_qs)
        pdf_bytes = MonthlyOutOfStockPDFReport(report_data).render()
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = 'inline; filename="informe_agotados_mensual.pdf"'
        return response

    @admin.action(
        description="Generar informe PDF mensual de ventas perdidas (seleccionados)",
        permissions=["view"],
    )
    def generate_monthly_lost_sales_pdf(self, request, queryset):
        report_data = get_monthly_out_of_stock_report_data(queryset)
        pdf_bytes = MonthlyOutOfStockPDFReport(report_data).render()
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = 'inline; filename="informe_agotados_mensual_seleccionados.pdf"'
        return response

    @admin.display(description="Precio unit. (Q)", ordering="unit_price")
    def unit_price_display(self, obj: OutOfStockAttempt) -> str:
        return format_quetzales(obj.unit_price)

    @admin.display(description="Venta perdida (Q)", ordering="lost_amount")
    def lost_amount_display(self, obj: OutOfStockAttempt) -> str:
        return format_quetzales(obj.lost_amount)
