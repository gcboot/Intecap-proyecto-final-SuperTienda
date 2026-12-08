from abc import ABC, abstractmethod
from decimal import Decimal
from io import BytesIO
from typing import Iterable

from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from apps.core.formatting import format_quetzales

from .models import Sale
from .selectors import MonthlyOutOfStockReportData


class BasePDFReport(ABC):
    """Clase base para los informes PDF de Supertienda."""

    store_name = "SUPERTIENDA"
    store_subtitle = "Tienda y Abarrotería — Registro Oficial de Ventas"

    primary_color = colors.HexColor("#0F172A")  # Slate 900
    accent_color = colors.HexColor("#D97706")   # Amber 600
    soft_bg = colors.HexColor("#F8FAFC")        # Slate 50
    border_color = colors.HexColor("#CBD5E1")   # Slate 300
    muted_text = colors.HexColor("#475569")     # Slate 600

    def __init__(self) -> None:
        self.styles = getSampleStyleSheet()
        self.title_style = ParagraphStyle(
            "ReportTitle",
            parent=self.styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=22,
            textColor=self.primary_color,
            spaceAfter=2,
        )
        self.subtitle_style = ParagraphStyle(
            "ReportSubtitle",
            parent=self.styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=self.muted_text,
            spaceAfter=8,
        )
        self.section_style = ParagraphStyle(
            "SectionHeading",
            parent=self.styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=11,
            leading=14,
            textColor=self.primary_color,
            spaceBefore=10,
            spaceAfter=6,
        )
        self.body_style = ParagraphStyle(
            "BodyCell",
            parent=self.styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=self.primary_color,
        )
        self.body_bold_style = ParagraphStyle(
            "BodyCellBold",
            parent=self.body_style,
            fontName="Helvetica-Bold",
        )
        self.right_style = ParagraphStyle(
            "RightCell",
            parent=self.body_style,
            alignment=2,
        )
        self.right_bold_style = ParagraphStyle(
            "RightCellBold",
            parent=self.body_bold_style,
            alignment=2,
        )

    @abstractmethod
    def get_document_title(self) -> str:
        """Título interno del documento PDF."""

    @abstractmethod
    def build_elements(self) -> list:
        """Construye los elementos Flowables específicos del informe."""

    def _draw_footer(self, canvas, doc) -> None:
        canvas.saveState()
        generated_at = timezone.localtime(timezone.now()).strftime("%d/%m/%Y %H:%M")
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(self.muted_text)
        canvas.drawString(
            doc.leftMargin,
            0.45 * inch,
            f"{self.store_name} · Generado el {generated_at}",
        )
        canvas.drawRightString(
            doc.pagesize[0] - doc.rightMargin,
            0.45 * inch,
            f"Página {doc.page}",
        )
        canvas.restoreState()

    def build_header_elements(self, badge_text: str) -> list:
        header_table = Table(
            [
                [
                    Paragraph(self.store_name, self.title_style),
                    Paragraph(
                        f"<b>{badge_text}</b>",
                        ParagraphStyle(
                            "Badge",
                            parent=self.body_bold_style,
                            fontSize=11,
                            textColor=self.accent_color,
                            alignment=2,
                        ),
                    ),
                ],
                [
                    Paragraph(self.store_subtitle, self.subtitle_style),
                    Paragraph(
                        f"Emisión: {timezone.localtime(timezone.now()):%d/%m/%Y %H:%M}",
                        ParagraphStyle(
                            "DateMeta",
                            parent=self.subtitle_style,
                            alignment=2,
                        ),
                    ),
                ],
            ],
            colWidths=[4.2 * inch, 2.8 * inch],
        )
        header_table.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                ]
            )
        )
        return [
            header_table,
            HRFlowable(width="100%", thickness=1.5, color=self.accent_color, spaceBefore=4, spaceAfter=12),
        ]

    def _build_details_table(self, sale: Sale) -> Table:
        header_left_style = ParagraphStyle(
            "TblHeadLeft",
            parent=self.body_bold_style,
            textColor=colors.white,
            alignment=0,
        )
        header_right_style = ParagraphStyle(
            "TblHeadRight",
            parent=self.body_bold_style,
            textColor=colors.white,
            alignment=2,
        )
        rows = [
            [
                Paragraph("<b>Producto</b>", header_left_style),
                Paragraph("<b>Cant.</b>", header_right_style),
                Paragraph("<b>Precio Unit.</b>", header_right_style),
                Paragraph("<b>Subtotal</b>", header_right_style),
            ]
        ]

        details = list(sale.details.all())
        out_of_stock_items = list(sale.out_of_stock_attempts.all())
        sale_total = Decimal("0.00")
        out_of_stock_row_indices: list[int] = []

        for detail in details:
            subtotal = detail.subtotal
            sale_total += subtotal
            presentation = f" ({detail.product.presentation})" if detail.product.presentation else ""
            product_label = (
                f"{detail.product.name} — {detail.product.brand}{presentation}"
                f"<br/><font size='7' color='#64748B'>Código: {detail.product.code}</font>"
            )
            rows.append(
                [
                    Paragraph(product_label, self.body_style),
                    Paragraph(str(detail.quantity), self.right_style),
                    Paragraph(format_quetzales(detail.unit_price), self.right_style),
                    Paragraph(format_quetzales(subtotal), self.right_style),
                ]
            )

        for oos in out_of_stock_items:
            presentation = f" ({oos.product.presentation})" if oos.product.presentation else ""
            oos_label = (
                f"{oos.product.name} — {oos.product.brand}{presentation}"
                f"<br/><font size='7' color='#DC2626'><b>AGOTADO</b> — Solicitado: "
                f"{oos.requested_quantity} u. · Incluido en pedido sin cobro</font>"
                f"<br/><font size='7' color='#64748B'>Código: {oos.product.code}</font>"
            )
            out_of_stock_row_indices.append(len(rows))
            rows.append(
                [
                    Paragraph(oos_label, self.body_style),
                    Paragraph("0", self.right_style),
                    Paragraph(format_quetzales(Decimal("0.00")), self.right_style),
                    Paragraph(format_quetzales(Decimal("0.00")), self.right_style),
                ]
            )

        if not details and not out_of_stock_items:
            rows.append(
                [
                    Paragraph("<i>Sin detalles de productos registrados en esta venta.</i>", self.subtitle_style),
                    "",
                    "",
                    Paragraph(format_quetzales(Decimal("0.00")), self.right_style),
                ]
            )

        rows.append(
            [
                "",
                "",
                Paragraph("<b>TOTAL VENTA</b>", self.right_bold_style),
                Paragraph(f"<b>{format_quetzales(sale_total)}</b>", self.right_bold_style),
            ]
        )

        table = Table(
            rows,
            colWidths=[3.7 * inch, 0.7 * inch, 1.3 * inch, 1.3 * inch],
            repeatRows=1,
        )
        style_commands = [
            ("BACKGROUND", (0, 0), (-1, 0), self.primary_color),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, self.soft_bg]),
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#FEF3C7")),
            ("GRID", (0, 0), (-1, -2), 0.5, self.border_color),
            ("LINEABOVE", (0, -1), (-1, -1), 1.2, self.accent_color),
            ("BOX", (0, 0), (-1, -1), 0.8, self.primary_color),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]
        for row_idx in out_of_stock_row_indices:
            style_commands.append(("BACKGROUND", (0, row_idx), (-1, row_idx), colors.HexColor("#FEF2F2")))

        table.setStyle(TableStyle(style_commands))
        return table

    def render(self) -> bytes:
        buffer = BytesIO()
        doc = SimpleDocTemplate(
            buffer,
            pagesize=letter,
            leftMargin=0.75 * inch,
            rightMargin=0.75 * inch,
            topMargin=0.65 * inch,
            bottomMargin=0.75 * inch,
            title=self.get_document_title(),
            author=self.store_name,
        )
        doc.build(
            self.build_elements(),
            onFirstPage=self._draw_footer,
            onLaterPages=self._draw_footer,
        )
        pdf_bytes = buffer.getvalue()
        buffer.close()
        return pdf_bytes


class SaleInvoicePDFReport(BasePDFReport):
    """Factura individual en PDF para una venta."""

    def __init__(self, sale: Sale) -> None:
        super().__init__()
        self.sale = sale

    def get_document_title(self) -> str:
        return f"Factura Venta #{self.sale.pk} - Supertienda"

    def build_elements(self) -> list:
        sale = self.sale
        local_dt = timezone.localtime(sale.date_time).strftime("%d/%m/%Y %H:%M")

        elements = self.build_header_elements(f"FACTURA DE VENTA #{sale.pk:06d}")

        meta_table = Table(
            [
                [
                    Paragraph(
                        f"<b>Datos del Cliente</b><br/>"
                        f"Nombre: {sale.customer.full_name}<br/>"
                        f"DPI: {sale.customer.dpi}<br/>"
                        f"Teléfonos: {sale.customer.phones}<br/>"
                        f"Email: {sale.customer.email or 'No registrado'}<br/>"
                        f"Dirección: {sale.customer.address}",
                        self.body_style,
                    ),
                    Paragraph(
                        f"<b>Datos de la Venta</b><br/>"
                        f"No. Venta: #{sale.pk:06d}<br/>"
                        f"Fecha y hora: {local_dt}<br/>"
                        f"Vendedor: {sale.seller.full_name}<br/>"
                        f"DPI Vendedor: {sale.seller.dpi}<br/>"
                        f"Tel. Vendedor: {sale.seller.phones}",
                        self.body_style,
                    ),
                ]
            ],
            colWidths=[3.5 * inch, 3.5 * inch],
        )
        meta_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), self.soft_bg),
                    ("BOX", (0, 0), (-1, -1), 0.7, self.border_color),
                    ("LINEBEFORE", (1, 0), (1, 0), 0.5, self.border_color),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 10),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                    ("TOPPADDING", (0, 0), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        elements.append(meta_table)
        elements.append(Spacer(1, 14))
        elements.append(Paragraph("Detalle de productos vendidos", self.section_style))
        elements.append(self._build_details_table(sale))
        if list(sale.out_of_stock_attempts.all()):
            elements.append(Spacer(1, 8))
            elements.append(
                Paragraph(
                    "<font color='#B91C1C'><b>Aviso de productos agotados:</b></font> "
                    "Los artículos marcados como <b>AGOTADO</b> fueron incluidos en su pedido para su "
                    "conocimiento y figuran en cantidad <b>0</b> con cobro <b>Q 0.00</b> (no se suman al total).",
                    self.subtitle_style,
                )
            )
        elements.append(Spacer(1, 14))
        elements.append(
            Paragraph(
                "Gracias por su compra en Supertienda. Este comprobante refleja los precios vigentes al momento de la venta.",
                self.subtitle_style,
            )
        )
        return elements


class SelectedSalesPDFReport(BasePDFReport):
    """Informe PDF consolidado de las ventas seleccionadas."""

    def __init__(self, sales: Iterable[Sale]) -> None:
        super().__init__()
        self.sales = list(sales)

    def get_document_title(self) -> str:
        return "Informe Consolidado de Ventas Seleccionadas - Supertienda"

    def build_elements(self) -> list:
        elements = self.build_header_elements("INFORME DE VENTAS SELECCIONADAS")

        grand_total = sum((sale.total for sale in self.sales), Decimal("0.00"))
        summary_table = Table(
            [
                [
                    Paragraph(f"<b>Ventas incluidas:</b> {len(self.sales)}", self.body_style),
                    Paragraph(
                        f"<b>Total consolidado:</b> {format_quetzales(grand_total)}",
                        self.right_bold_style,
                    ),
                ]
            ],
            colWidths=[3.5 * inch, 3.5 * inch],
        )
        summary_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FEF3C7")),
                    ("BOX", (0, 0), (-1, -1), 0.8, self.accent_color),
                    ("LEFTPADDING", (0, 0), (-1, -1), 10),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                    ("TOPPADDING", (0, 0), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        elements.append(summary_table)
        elements.append(Spacer(1, 12))

        for index, sale in enumerate(self.sales, start=1):
            local_dt = timezone.localtime(sale.date_time).strftime("%d/%m/%Y %H:%M")
            elements.append(
                Paragraph(
                    f"{index}. Venta #{sale.pk:06d} · Fecha: {local_dt}",
                    self.section_style,
                )
            )
            elements.append(
                Paragraph(
                    f"<b>Cliente:</b> {sale.customer.full_name} (DPI: {sale.customer.dpi}) &nbsp;|&nbsp; "
                    f"<b>Vendedor:</b> {sale.seller.full_name}",
                    self.subtitle_style,
                )
            )
            elements.append(self._build_details_table(sale))
            elements.append(Spacer(1, 14))

        return elements


class MonthlyOutOfStockPDFReport(BasePDFReport):
    """Informe PDF de productos agotados agrupado por mes para detectar ventas perdidas."""

    alert_bg = colors.HexColor("#FEF2F2")      # Rose 50
    alert_border = colors.HexColor("#DC2626")  # Red 600

    def __init__(self, report_data: MonthlyOutOfStockReportData) -> None:
        super().__init__()
        self.report_data = report_data

    def get_document_title(self) -> str:
        return "Informe Mensual de Productos Agotados y Ventas Perdidas - Supertienda"

    def _header_styles(self) -> tuple[ParagraphStyle, ParagraphStyle]:
        left = ParagraphStyle(
            "OOSHeadLeft",
            parent=self.body_bold_style,
            textColor=colors.white,
            alignment=0,
        )
        right = ParagraphStyle(
            "OOSHeadRight",
            parent=self.body_bold_style,
            textColor=colors.white,
            alignment=2,
        )
        return left, right

    def build_elements(self) -> list:
        data = self.report_data
        head_left, head_right = self._header_styles()

        elements = self.build_header_elements("VENTAS PERDIDAS POR MES (AGOTADOS)")

        # Resumen ejecutivo de ventas perdidas (solo unidades y montos)
        kpi_table = Table(
            [
                [
                    Paragraph(f"<b>Meses analizados:</b> {len(data.months)}", self.body_style),
                    Paragraph(f"<b>Unidades perdidas:</b> {data.total_requested_units}", self.body_style),
                    Paragraph(
                        f"<b>Total ventas perdidas:</b> {format_quetzales(data.grand_total_lost_amount)}",
                        self.right_bold_style,
                    ),
                ]
            ],
            colWidths=[2.0 * inch, 2.2 * inch, 2.8 * inch],
        )
        kpi_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), self.alert_bg),
                    ("BOX", (0, 0), (-1, -1), 0.9, self.alert_border),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 8),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ]
            )
        )
        elements.append(kpi_table)
        elements.append(Spacer(1, 14))

        if not data.months:
            elements.append(
                Paragraph(
                    "No existen registros de productos agotados para el período seleccionado.",
                    self.body_style,
                )
            )
            return elements

        # Tabla comparativa por mes (unidades y montos)
        elements.append(Paragraph("Resumen comparativo mensual", self.section_style))
        summary_rows = [
            [
                Paragraph("<b>Mes</b>", head_left),
                Paragraph("<b>Unidades solicitadas</b>", head_right),
                Paragraph("<b>Venta perdida (Q)</b>", head_right),
                Paragraph("<b>% del total</b>", head_right),
            ]
        ]

        for month_section in data.months:
            pct = (
                (month_section.total_lost_amount / data.grand_total_lost_amount) * Decimal("100")
                if data.grand_total_lost_amount > 0
                else Decimal("0.00")
            )
            summary_rows.append(
                [
                    Paragraph(month_section.month_label, self.body_bold_style),
                    Paragraph(str(month_section.total_requested_units), self.right_style),
                    Paragraph(format_quetzales(month_section.total_lost_amount), self.right_style),
                    Paragraph(f"{pct:.1f}%", self.right_style),
                ]
            )

        summary_rows.append(
            [
                Paragraph("<b>TOTAL GENERAL</b>", self.body_bold_style),
                Paragraph(f"<b>{data.total_requested_units}</b>", self.right_bold_style),
                Paragraph(
                    f"<b>{format_quetzales(data.grand_total_lost_amount)}</b>",
                    self.right_bold_style,
                ),
                Paragraph("<b>100.0%</b>", self.right_bold_style),
            ]
        )

        summary_table = Table(
            summary_rows,
            colWidths=[2.5 * inch, 1.5 * inch, 1.8 * inch, 1.2 * inch],
            repeatRows=1,
        )
        summary_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), self.primary_color),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, self.soft_bg]),
                    ("BACKGROUND", (0, -1), (-1, -1), self.alert_bg),
                    ("GRID", (0, 0), (-1, -2), 0.5, self.border_color),
                    ("LINEABOVE", (0, -1), (-1, -1), 1.2, self.alert_border),
                    ("BOX", (0, 0), (-1, -1), 0.8, self.primary_color),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        elements.append(summary_table)
        elements.append(Spacer(1, 16))

        # Detalle mensual por producto: unidades, precio unitario y venta perdida
        elements.append(Paragraph("Detalle mensual de productos agotados", self.section_style))

        for month_section in data.months:
            elements.append(
                Paragraph(
                    f"{month_section.month_label} — {month_section.total_requested_units} unidad(es) · "
                    f"{format_quetzales(month_section.total_lost_amount)} en ventas perdidas",
                    self.section_style,
                )
            )
            detail_rows = [
                [
                    Paragraph("<b>Producto</b>", head_left),
                    Paragraph("<b>Unidades</b>", head_right),
                    Paragraph("<b>Precio Unit. (Q)</b>", head_right),
                    Paragraph("<b>Venta perdida (Q)</b>", head_right),
                ]
            ]
            for prod in month_section.products:
                presentation = f" ({prod.product_presentation})" if prod.product_presentation else ""
                label = (
                    f"{prod.product_name} — {prod.product_brand}{presentation}"
                    f"<br/><font size='7' color='#64748B'>Código: {prod.product_code}</font>"
                )
                detail_rows.append(
                    [
                        Paragraph(label, self.body_style),
                        Paragraph(str(prod.total_requested_units), self.right_style),
                        Paragraph(format_quetzales(prod.unit_price), self.right_style),
                        Paragraph(format_quetzales(prod.total_lost_amount), self.right_style),
                    ]
                )

            detail_rows.append(
                [
                    Paragraph(f"<b>TOTAL {month_section.month_label.upper()}</b>", self.body_bold_style),
                    Paragraph(f"<b>{month_section.total_requested_units}</b>", self.right_bold_style),
                    "",
                    Paragraph(
                        f"<b>{format_quetzales(month_section.total_lost_amount)}</b>",
                        self.right_bold_style,
                    ),
                ]
            )

            detail_table = Table(
                detail_rows,
                colWidths=[3.4 * inch, 0.9 * inch, 1.3 * inch, 1.4 * inch],
                repeatRows=1,
            )
            detail_table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), self.primary_color),
                        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, self.soft_bg]),
                        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#FEF3C7")),
                        ("GRID", (0, 0), (-1, -2), 0.5, self.border_color),
                        ("LINEABOVE", (0, -1), (-1, -1), 1.2, self.accent_color),
                        ("BOX", (0, 0), (-1, -1), 0.8, self.primary_color),
                        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 8),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                        ("TOPPADDING", (0, 0), (-1, -1), 6),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ]
                )
            )
            elements.append(detail_table)
            elements.append(Spacer(1, 14))

        return elements
