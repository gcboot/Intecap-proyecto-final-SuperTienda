from django.core.validators import RegexValidator

dpi_validator = RegexValidator(
    regex=r"^\d{13}$",
    message="El DPI debe contener exactamente 13 dígitos numéricos.",
    code="invalid_dpi",
)

phone_validator = RegexValidator(
    regex=r"^[0-9+\-\s,()]{7,100}$",
    message="Ingrese uno o más números de teléfono válidos (solo dígitos, +, -, espacios o comas).",
    code="invalid_phone",
)
