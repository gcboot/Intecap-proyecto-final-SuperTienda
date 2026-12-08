from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import DecimalField, F, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone


class Sale(models.Model):
    date_time = models.DateTimeField(
        default=timezone.now,
        db_index=True,
        verbose_name="Fecha y hora",
    )
    seller = models.ForeignKey(
        "people.Seller",
        on_delete=models.PROTECT,
        related_name="sales",
        verbose_name="Vendedor",
    )
    customer = models.ForeignKey(
        "people.Customer",
        on_delete=models.PROTECT,
        related_name="sales",
        verbose_name="Cliente",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha de creación",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Fecha de actualización",
    )

    class Meta:
        verbose_name = "Venta"
        verbose_name_plural = "Ventas"
        ordering = ["-date_time", "-id"]
        indexes = [
            models.Index(fields=["-date_time"], name="sale_date_time_desc_idx"),
            models.Index(fields=["seller", "-date_time"], name="sale_seller_date_idx"),
            models.Index(fields=["customer", "-date_time"], name="sale_customer_date_idx"),
        ]

    @property
    def total(self) -> Decimal:
        """
        Retorna el total de la venta en Quetzales.
        Usa la anotación `total_amount` cuando está disponible para evitar N+1.
        """
        annotated_total = getattr(self, "total_amount", None)
        if annotated_total is not None:
            return Decimal(annotated_total)
        if not self.pk:
            return Decimal("0.00")
        result = self.details.aggregate(
            total=Coalesce(
                Sum(F("quantity") * F("unit_price")),
                Value(Decimal("0.00")),
                output_field=DecimalField(max_digits=12, decimal_places=2),
            )
        )
        return result["total"]

    def __str__(self) -> str:
        sale_id = f"#{self.pk}" if self.pk else "(Nueva)"
        customer_name = self.customer.full_name if self.customer_id else "Sin cliente"
        local_dt = timezone.localtime(self.date_time)
        return f"Venta {sale_id} - {customer_name} ({local_dt:%d/%m/%Y %H:%M})"


class SaleDetail(models.Model):
    sale = models.ForeignKey(
        Sale,
        on_delete=models.PROTECT,
        related_name="details",
        verbose_name="Venta",
    )
    product = models.ForeignKey(
        "products.Product",
        on_delete=models.PROTECT,
        related_name="sale_details",
        verbose_name="Producto",
    )
    quantity = models.PositiveIntegerField(
        validators=[MinValueValidator(1)],
        verbose_name="Cantidad",
    )
    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
        blank=True,
        verbose_name="Precio actual",
        help_text="Si se deja vacío se asigna automáticamente el precio de venta vigente del producto.",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha de creación",
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Fecha de actualización",
    )

    class Meta:
        verbose_name = "Detalle de venta"
        verbose_name_plural = "Detalles de ventas"
        ordering = ["sale_id", "id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gte=1),
                name="sale_detail_quantity_gte_1",
            ),
            models.CheckConstraint(
                condition=Q(unit_price__gte=0),
                name="sale_detail_unit_price_gte_0",
            ),
        ]
        indexes = [
            models.Index(fields=["sale", "product"], name="sale_detail_sale_prod_idx"),
        ]

    @property
    def subtotal(self) -> Decimal:
        annotated_subtotal = getattr(self, "subtotal_amount", None)
        if annotated_subtotal is not None:
            return Decimal(annotated_subtotal)
        if self.unit_price is None or self.quantity is None:
            return Decimal("0.00")
        return Decimal(self.quantity) * Decimal(self.unit_price)

    def save(self, *args, **kwargs):
        if self.unit_price is None and self.product_id:
            self.unit_price = self.product.sale_price
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        product_name = self.product.name if self.product_id else "Producto"
        return f"Venta #{self.sale_id} | {product_name} x {self.quantity}"


class OutOfStockAttempt(models.Model):
    """
    Registro de intentos de pedido sobre productos agotados o con stock insuficiente.
    Se almacena dentro del dominio de detalles de pedido/ventas (apps.sales)
    y no como campo en el modelo Product.
    """

    sale = models.ForeignKey(
        Sale,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="out_of_stock_attempts",
        verbose_name="Venta asociada",
    )
    product = models.ForeignKey(
        "products.Product",
        on_delete=models.PROTECT,
        related_name="out_of_stock_attempts",
        verbose_name="Producto",
    )
    seller = models.ForeignKey(
        "people.Seller",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="out_of_stock_attempts",
        verbose_name="Vendedor",
    )
    customer = models.ForeignKey(
        "people.Customer",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="out_of_stock_attempts",
        verbose_name="Cliente",
    )
    requested_quantity = models.PositiveIntegerField(
        default=1,
        validators=[MinValueValidator(1)],
        verbose_name="Cantidad solicitada",
    )
    available_stock = models.PositiveIntegerField(
        default=0,
        verbose_name="Stock disponible al momento",
    )
    unit_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        verbose_name="Precio unitario (Q)",
        help_text="Precio de venta vigente del producto al momento del intento.",
    )
    lost_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
        validators=[MinValueValidator(Decimal("0.00"))],
        verbose_name="Monto de venta perdida (Q)",
        help_text="Monto estimado de la venta perdida (cantidad solicitada × precio unitario).",
    )
    attempted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="out_of_stock_attempts",
        verbose_name="Registrado por",
    )
    attempted_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        verbose_name="Fecha y hora",
    )

    class Meta:
        verbose_name = "Producto agotado"
        verbose_name_plural = "Productos agotados"
        ordering = ["-attempted_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(unit_price__gte=0),
                name="oos_attempt_unit_price_gte_0",
            ),
            models.CheckConstraint(
                condition=Q(lost_amount__gte=0),
                name="oos_attempt_lost_amount_gte_0",
            ),
        ]
        indexes = [
            models.Index(
                fields=["product", "-attempted_at"],
                name="oos_attempt_prod_date_idx",
            ),
            models.Index(
                fields=["-attempted_at"],
                name="oos_attempt_date_desc_idx",
            ),
        ]

    def save(self, *args, **kwargs):
        if (self.unit_price is None or self.unit_price == Decimal("0.00")) and self.product_id:
            self.unit_price = self.product.sale_price
        if self.unit_price is not None and self.requested_quantity is not None:
            self.lost_amount = Decimal(self.requested_quantity) * Decimal(self.unit_price)
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        product_name = self.product.name if self.product_id else "Producto"
        local_dt = timezone.localtime(self.attempted_at) if self.attempted_at else timezone.localtime()
        return (
            f"{product_name} (solicitado: {self.requested_quantity}, "
            f"perdido: Q {self.lost_amount:,.2f}) - {local_dt:%d/%m/%Y %H:%M}"
        )
