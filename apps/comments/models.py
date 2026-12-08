from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Comment(models.Model):
    class RatingChoices(models.IntegerChoices):
        VERY_BAD = 1, "1 estrella — Muy malo"
        POOR = 2, "2 estrellas — Regular"
        GOOD = 3, "3 estrellas — Bueno"
        VERY_GOOD = 4, "4 estrellas — Muy bueno"
        EXCELLENT = 5, "5 estrellas — Excelente"

    author_name = models.CharField(
        max_length=100,
        blank=True,
        default="",
        verbose_name="Nombre",
        help_text="Opcional. Si se deja vacío se mostrará como Anónimo.",
    )
    rating = models.PositiveSmallIntegerField(
        choices=RatingChoices.choices,
        default=RatingChoices.EXCELLENT,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name="Calificación del servicio",
    )
    content = models.TextField(
        verbose_name="Contenido",
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Fecha",
    )

    class Meta:
        verbose_name = "Comentario"
        verbose_name_plural = "Comentarios"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.display_name} ({self.rating}/5) - {self.created_at:%Y-%m-%d}"

    @property
    def display_name(self) -> str:
        name = (self.author_name or "").strip()
        return name if name else "Anónimo"

    @property
    def initial(self) -> str:
        return self.display_name[0].upper()
