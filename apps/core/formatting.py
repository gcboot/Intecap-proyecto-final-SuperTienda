from decimal import Decimal


def format_quetzales(amount: Decimal | int | float | None) -> str:
    """Formatea un monto numérico en Quetzales guatemaltecos (ej. Q 1,250.50)."""
    value = Decimal("0.00") if amount is None else Decimal(str(amount))
    return f"Q {value:,.2f}"
