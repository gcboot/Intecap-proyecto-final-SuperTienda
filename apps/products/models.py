from django.db import models
from django.core.validators import MinValueValidator
from django.conf import settings
from django.utils import timezone



# Create your models here.
class Product(models.Model):
    code = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="Código",
    )

    name = models.CharField(
        max_length=100,
        verbose_name="Nombre",
    )

    brand = models.CharField(
        max_length=100,
        verbose_name="Marca",
    )

    presentation = models.CharField(
        max_length=100,
        blank=True,
        default="",
        verbose_name="Presentación",
        help_text="Ej. Unidad, Caja 12 u., Bolsa 1 lb, Botella 500 ml.",
    )

    purchase_cost = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name="Costo de compra",
    )

    sale_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name="Precio de venta",
    )

    stock = models.PositiveIntegerField(
        default=0,
        verbose_name="Stock",
    )
    available = models.BooleanField(
        default=True,
        verbose_name="Disponible",
    )
    image = models.ImageField(
        upload_to="products/",
        blank=True,
        null=True,
        verbose_name="Imagen",
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha de creación",
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products_created",
        verbose_name="Creado por",
    )

    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Fecha de actualización",
    )

    class Meta:
        verbose_name = "Producto"
        verbose_name_plural = "Productos"
        ordering = ["name"]

    def __str__(self):
        presentation = f" - {self.presentation}" if self.presentation else ""
        return f"{self.code} | {self.name}{presentation}"

    @property
    def is_available(self) -> bool:
        """El cliente puede verlo y pedirlo en el catálogo."""
        return self.available

    @property
    def has_stock(self) -> bool:
        """Indica si hay existencia física en este momento."""
        return self.stock > 0
