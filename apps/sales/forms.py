from django import forms
from django.forms.models import BaseInlineFormSet

from apps.products.models import Product

from .models import SaleDetail
from .services import SaleService


class ProductPriceSelect(forms.Select):
    """
    Widget Select que adjunta el precio de venta vigente (data-sale-price)
    a cada opción de producto para autocompletar el campo unit_price en el Admin,
    permitiendo al usuario modificarlo si la venta varía.
    """

    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex=subindex, attrs=attrs)
        if hasattr(value, "instance") and value.instance is not None:
            option["attrs"]["data-sale-price"] = f"{value.instance.sale_price:.2f}"
        return option


class SaleDetailForm(forms.ModelForm):
    """
    Formulario para Detalle de venta.
    Permite seleccionar cualquier producto activo (incluso si tiene stock 0),
    toma automáticamente el precio actual del producto (editable si varía),
    y al enviar el pedido valida existencias y registra el agotado si no hay stock.
    """

    class Meta:
        model = SaleDetail
        fields = ["sale", "product", "quantity", "unit_price"]
        widgets = {
            "product": ProductPriceSelect(),
        }

    class Media:
        js = ("sales/js/sale_detail_price.js",)

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop("request", None)
        super().__init__(*args, **kwargs)
        # Permite seleccionar productos activos aunque su stock sea 0
        if "product" in self.fields:
            qs = Product.objects.filter(available=True)
            if self.instance and self.instance.pk and self.instance.product_id:
                qs = Product.objects.filter(available=True) | Product.objects.filter(
                    pk=self.instance.product_id
                )
            self.fields["product"].queryset = qs.order_by("name")

    def clean(self):
        cleaned_data = super().clean()
        product = cleaned_data.get("product")
        quantity = cleaned_data.get("quantity")
        sale = cleaned_data.get("sale") or (self.instance.sale if self.instance.sale_id else None)

        if not product or not quantity:
            return cleaned_data

        # Asigna automáticamente el precio actual del producto si el usuario lo deja vacío
        if cleaned_data.get("unit_price") is None:
            cleaned_data["unit_price"] = product.sale_price

        # Calcula el stock efectivo considerando cantidad previa si se está editando el mismo producto
        effective_stock = product.stock
        if self.instance and self.instance.pk and self.instance.product_id == product.pk:
            effective_stock = product.stock + self.instance.quantity

        # Solo valida stock directamente aquí cuando NO pertenece a un inline formset
        # (el inline formset agrega cantidades de todas las filas para evitar duplicar registros)
        if not getattr(self, "_validated_by_formset", False):
            check = SaleService.check_stock_and_record_if_exhausted(
                product=product,
                requested_quantity=quantity,
                unit_price=cleaned_data.get("unit_price"),
                effective_available_stock=effective_stock,
                sale=sale,
                attempted_by=getattr(self.request, "user", None),
            )
            if not check.is_available:
                self.add_error("product", check.error_message)

        return cleaned_data


class SaleDetailInlineForm(SaleDetailForm):
    class Meta(SaleDetailForm.Meta):
        fields = ["product", "quantity", "unit_price"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._validated_by_formset = True


class SaleDetailInlineFormSet(BaseInlineFormSet):
    """
    Formset inline para Detalles dentro de Venta.
    Permite enviar pedidos incluso si algún producto está agotado para que:
    - Los productos con existencias se facturen normalmente.
    - Los productos agotados (o faltantes) se vinculen a la venta en OutOfStockAttempt,
      se notifique claramente al usuario y aparezcan en la factura del cliente en Q 0.00.
    """

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop("request", None)
        super().__init__(*args, **kwargs)
