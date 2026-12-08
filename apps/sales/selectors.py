from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional

from django.db.models import (
    Count,
    DecimalField,
    ExpressionWrapper,
    F,
    Prefetch,
    QuerySet,
    Sum,
    Value,
)
from django.db.models.functions import Coalesce, TruncMonth

from .models import OutOfStockAttempt, Sale, SaleDetail

SPANISH_MONTHS = {
    1: "Enero",
    2: "Febrero",
    3: "Marzo",
    4: "Abril",
    5: "Mayo",
    6: "Junio",
    7: "Julio",
    8: "Agosto",
    9: "Septiembre",
    10: "Octubre",
    11: "Noviembre",
    12: "Diciembre",
}


@dataclass
class MonthlyProductLossRow:
    product_code: str
    product_name: str
    product_brand: str
    product_presentation: str
    unit_price: Decimal
    total_requested_units: int
    total_lost_amount: Decimal


@dataclass
class MonthlyLostSalesSection:
    year: int
    month: int
    month_label: str
    total_requested_units: int
    total_lost_amount: Decimal
    products: list[MonthlyProductLossRow] = field(default_factory=list)


@dataclass
class MonthlyOutOfStockReportData:
    months: list[MonthlyLostSalesSection]
    total_requested_units: int
    grand_total_lost_amount: Decimal


def get_sales_with_totals() -> QuerySet[Sale]:
    """Retorna ventas con cliente/vendedor precargados y total en Q anotado (sin N+1)."""
    return Sale.objects.select_related("customer", "seller").annotate(
        total_amount=Coalesce(
            Sum(F("details__quantity") * F("details__unit_price")),
            Value(Decimal("0.00")),
            output_field=DecimalField(max_digits=12, decimal_places=2),
        ),
        items_count=Count("details", distinct=True),
    )


def get_sale_for_invoice(sale_id: int) -> Sale:
    """Obtiene una venta completa con detalles facturados y agotados precargados para emitir factura PDF."""
    details_qs = SaleDetail.objects.select_related("product").annotate(
        subtotal_amount=ExpressionWrapper(
            F("quantity") * F("unit_price"),
            output_field=DecimalField(max_digits=12, decimal_places=2),
        )
    )
    out_of_stock_qs = OutOfStockAttempt.objects.select_related("product").order_by("id")
    return (
        get_sales_with_totals()
        .prefetch_related(
            Prefetch("details", queryset=details_qs),
            Prefetch("out_of_stock_attempts", queryset=out_of_stock_qs),
        )
        .get(pk=sale_id)
    )


def get_sales_for_summary_report(queryset: QuerySet[Sale]) -> QuerySet[Sale]:
    """Optimiza un queryset de ventas seleccionadas para el informe PDF consolidado."""
    details_qs = SaleDetail.objects.select_related("product").annotate(
        subtotal_amount=ExpressionWrapper(
            F("quantity") * F("unit_price"),
            output_field=DecimalField(max_digits=12, decimal_places=2),
        )
    )
    out_of_stock_qs = OutOfStockAttempt.objects.select_related("product").order_by("id")
    return (
        queryset.select_related("customer", "seller")
        .annotate(
            total_amount=Coalesce(
                Sum(F("details__quantity") * F("details__unit_price")),
                Value(Decimal("0.00")),
                output_field=DecimalField(max_digits=12, decimal_places=2),
            )
        )
        .prefetch_related(
            Prefetch("details", queryset=details_qs),
            Prefetch("out_of_stock_attempts", queryset=out_of_stock_qs),
        )
        .order_by("-date_time", "-id")
    )


def get_sale_details_with_subtotals() -> QuerySet[SaleDetail]:
    """Retorna detalles de ventas con relaciones precargadas y subtotal anotado."""
    return SaleDetail.objects.select_related(
        "sale",
        "sale__customer",
        "sale__seller",
        "product",
    ).annotate(
        subtotal_amount=ExpressionWrapper(
            F("quantity") * F("unit_price"),
            output_field=DecimalField(max_digits=12, decimal_places=2),
        ),
    )


def get_out_of_stock_attempts() -> QuerySet[OutOfStockAttempt]:
    """Retorna registros de productos agotados con relaciones precargadas (sin N+1)."""
    return OutOfStockAttempt.objects.select_related(
        "product",
        "sale",
        "seller",
        "customer",
        "attempted_by",
    )


def get_monthly_out_of_stock_report_data(
    queryset: Optional[QuerySet[OutOfStockAttempt]] = None,
) -> MonthlyOutOfStockReportData:
    """
    Agrupa los registros de productos agotados por mes (más reciente primero)
    y por producto + precio unitario (mayor venta perdida primero) usando SQL en PostgreSQL,
    enfocado en unidades y precios para análisis de ventas perdidas.
    """
    base_qs = OutOfStockAttempt.objects.all() if queryset is None else queryset

    grouped_rows = (
        base_qs.annotate(month_bucket=TruncMonth("attempted_at"))
        .values(
            "month_bucket",
            "product__code",
            "product__name",
            "product__brand",
            "product__presentation",
            "unit_price",
        )
        .annotate(
            total_requested_units=Coalesce(Sum("requested_quantity"), Value(0)),
            total_lost_amount=Coalesce(
                Sum("lost_amount"),
                Value(Decimal("0.00")),
                output_field=DecimalField(max_digits=12, decimal_places=2),
            ),
        )
        .order_by("-month_bucket", "-total_lost_amount", "product__name", "unit_price")
    )

    sections_by_key: dict[tuple[int, int], MonthlyLostSalesSection] = {}
    ordered_keys: list[tuple[int, int]] = []

    for row in grouped_rows:
        bucket = row["month_bucket"]
        key = (bucket.year, bucket.month)
        if key not in sections_by_key:
            month_name = SPANISH_MONTHS.get(bucket.month, str(bucket.month))
            sections_by_key[key] = MonthlyLostSalesSection(
                year=bucket.year,
                month=bucket.month,
                month_label=f"{month_name} {bucket.year}",
                total_requested_units=0,
                total_lost_amount=Decimal("0.00"),
                products=[],
            )
            ordered_keys.append(key)

        section = sections_by_key[key]
        product_row = MonthlyProductLossRow(
            product_code=row["product__code"],
            product_name=row["product__name"],
            product_brand=row["product__brand"],
            product_presentation=row["product__presentation"] or "",
            unit_price=Decimal(row["unit_price"]),
            total_requested_units=row["total_requested_units"],
            total_lost_amount=Decimal(row["total_lost_amount"]),
        )
        section.products.append(product_row)
        section.total_requested_units += product_row.total_requested_units
        section.total_lost_amount += product_row.total_lost_amount

    months = [sections_by_key[key] for key in ordered_keys]
    total_requested_units = sum(m.total_requested_units for m in months)
    grand_total_lost_amount = sum(
        (m.total_lost_amount for m in months),
        Decimal("0.00"),
    )

    return MonthlyOutOfStockReportData(
        months=months,
        total_requested_units=total_requested_units,
        grand_total_lost_amount=grand_total_lost_amount,
    )
