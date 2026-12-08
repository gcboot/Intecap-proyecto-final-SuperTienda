from django.db import models

from apps.core.validators import dpi_validator, phone_validator


class Person(models.Model):
    """Modelo base abstracto con atributos comunes para clientes y vendedores."""

    dpi = models.CharField(
        max_length=13,
        unique=True,
        db_index=True,
        validators=[dpi_validator],
        verbose_name="DPI",
        help_text="Número único de identificación personal de exactamente 13 dígitos.",
    )
    first_name = models.CharField(
        max_length=100,
        verbose_name="Nombres",
    )
    last_name = models.CharField(
        max_length=100,
        verbose_name="Apellidos",
    )
    phones = models.CharField(
        max_length=100,
        validators=[phone_validator],
        verbose_name="Teléfonos",
        help_text="Uno o más números de teléfono separados por coma.",
    )
    email = models.EmailField(
        blank=True,
        default="",
        verbose_name="Email",
    )
    address = models.TextField(
        verbose_name="Dirección",
    )
    is_active = models.BooleanField(
        default=True,
        verbose_name="Activo",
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
        abstract = True
        ordering = ["last_name", "first_name"]

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    def __str__(self) -> str:
        return f"{self.full_name} (DPI: {self.dpi})"


class Customer(Person):
    class Meta(Person.Meta):
        verbose_name = "Cliente"
        verbose_name_plural = "Clientes"
        indexes = [
            models.Index(fields=["last_name", "first_name"], name="customer_full_name_idx"),
            models.Index(fields=["is_active"], name="customer_active_idx"),
        ]


class Seller(Person):
    class Meta(Person.Meta):
        verbose_name = "Vendedor"
        verbose_name_plural = "Vendedores"
        indexes = [
            models.Index(fields=["last_name", "first_name"], name="seller_full_name_idx"),
            models.Index(fields=["is_active"], name="seller_active_idx"),
        ]
