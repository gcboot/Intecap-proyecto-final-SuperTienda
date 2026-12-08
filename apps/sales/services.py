from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import transaction

from apps.core.formatting import format_quetzales
from apps.people.models import Customer, Seller
from apps.products.models import Product

from .models import OutOfStockAttempt, Sale, SaleDetail

User = get_user_model()


@dataclass(frozen=True)
class StockCheckResult:
    is_available: bool
    available_stock: int
    requested_quantity: int
    unit_price: Decimal = Decimal("0.00")
    lost_amount: Decimal = Decimal("0.00")
    error_message: str = ""


@dataclass(frozen=True)
class DetailProcessResult:
    saved_detail: Optional[SaleDetail]
    out_of_stock_record: Optional[OutOfStockAttempt] = None
    warning_message: str = ""


class SaleService:
    """Operaciones de negocio para ventas, control de stock y registro de productos agotados."""

    @staticmethod
    def record_out_of_stock_attempt(
        *,
        product: Product,
        requested_quantity: int,
        available_stock: int,
        unit_price: Optional[Decimal] = None,
        sale: Optional[Sale] = None,
        seller: Optional[Seller] = None,
        customer: Optional[Customer] = None,
        attempted_by=None,
    ) -> OutOfStockAttempt:
        """Registra las unidades solicitadas, precio unitario y monto perdido de un producto agotado."""
        persisted_sale = sale if (sale is not None and sale.pk) else None
        user_obj = (
            attempted_by
            if (attempted_by is not None and getattr(attempted_by, "is_authenticated", False))
            else None
        )
        safe_qty = max(1, requested_quantity)
        effective_price = Decimal(product.sale_price) if unit_price is None else Decimal(unit_price)
        lost_amount = Decimal(safe_qty) * effective_price

        return OutOfStockAttempt.objects.create(
            sale=persisted_sale,
            product=product,
            seller=seller or (persisted_sale.seller if persisted_sale else None),
            customer=customer or (persisted_sale.customer if persisted_sale else None),
            requested_quantity=safe_qty,
            available_stock=max(0, available_stock),
            unit_price=effective_price,
            lost_amount=lost_amount,
            attempted_by=user_obj,
        )

    @classmethod
    def check_stock_and_record_if_exhausted(
        cls,
        *,
        product: Product,
        requested_quantity: int,
        unit_price: Optional[Decimal] = None,
        effective_available_stock: Optional[int] = None,
        sale: Optional[Sale] = None,
        seller: Optional[Seller] = None,
        customer: Optional[Customer] = None,
        attempted_by=None,
    ) -> StockCheckResult:
        """
        Valida existencias de un producto para un detalle individual.
        Si está agotado o no alcanza el stock, registra unidades, precio unitario y monto perdido
        en OutOfStockAttempt (vinculado a la venta si existe) y devuelve el mensaje claro.
        """
        current_stock = (
            product.stock if effective_available_stock is None else effective_available_stock
        )

        if product.stock == 0 or requested_quantity > current_stock:
            record = cls.record_out_of_stock_attempt(
                product=product,
                requested_quantity=requested_quantity,
                available_stock=product.stock,
                unit_price=unit_price,
                sale=sale,
                seller=seller,
                customer=customer,
                attempted_by=attempted_by,
            )
            price_str = format_quetzales(record.unit_price)
            lost_str = format_quetzales(record.lost_amount)
            invoice_note = (
                " Se incluirá en la factura del cliente con cobro Q 0.00 como producto agotado."
                if record.sale_id
                else ""
            )
            if product.stock == 0:
                message = (
                    f"El producto '{product.name}' (#{product.code}) está agotado "
                    f"({requested_quantity} u. × {price_str} = {lost_str}).{invoice_note}"
                )
            else:
                message = (
                    f"El producto '{product.name}' (#{product.code}) está agotado para la cantidad "
                    f"solicitada ({requested_quantity} u.; disponibles: {current_stock} u., "
                    f"precio unitario: {price_str}, monto: {lost_str}).{invoice_note}"
                )
            return StockCheckResult(
                is_available=False,
                available_stock=current_stock,
                requested_quantity=requested_quantity,
                unit_price=record.unit_price,
                lost_amount=record.lost_amount,
                error_message=message,
            )

        return StockCheckResult(
            is_available=True,
            available_stock=current_stock,
            requested_quantity=requested_quantity,
        )

    @classmethod
    @transaction.atomic
    def process_inline_sale_detail(
        cls,
        *,
        detail: SaleDetail,
        attempted_by=None,
    ) -> DetailProcessResult:
        """
        Procesa un detalle dentro de una venta (inline):
        - Si hay stock suficiente: guarda el SaleDetail y descuenta inventario.
        - Si está agotado (stock = 0): NO cobra ni crea SaleDetail; registra OutOfStockAttempt
          vinculado a la venta para que aparezca en la factura del cliente en Q 0.00.
        - Si hay stock parcial (0 < stock < solicitado): factura las unidades disponibles y
          registra las unidades faltantes en OutOfStockAttempt vinculado a la venta (Q 0.00 en factura).
        """
        previous_product_id: Optional[int] = None
        previous_quantity: int = 0

        if detail.pk:
            previous = (
                SaleDetail.objects.select_for_update()
                .only("product_id", "quantity")
                .get(pk=detail.pk)
            )
            previous_product_id = previous.product_id
            previous_quantity = previous.quantity

        product_ids_to_lock = sorted(
            {pid for pid in (previous_product_id, detail.product_id) if pid is not None}
        )
        locked_products = {
            p.pk: p
            for p in Product.objects.select_for_update().filter(pk__in=product_ids_to_lock)
        }
        target_product = locked_products[detail.product_id]
        effective_price = (
            Decimal(target_product.sale_price)
            if detail.unit_price is None
            else Decimal(detail.unit_price)
        )
        detail.unit_price = effective_price

        if previous_product_id == detail.product_id:
            max_fulfillable = target_product.stock + previous_quantity
        else:
            max_fulfillable = target_product.stock

        requested_qty = detail.quantity

        # Caso 1: Producto totalmente agotado (no se puede despachar ninguna unidad)
        if max_fulfillable == 0:
            if previous_product_id is not None and previous_product_id != detail.product_id:
                old_product = locked_products[previous_product_id]
                old_product.stock += previous_quantity
                old_product.save(update_fields=["stock", "updated_at"])
            if detail.pk:
                detail.delete()

            oos_record = cls.record_out_of_stock_attempt(
                product=target_product,
                requested_quantity=requested_qty,
                available_stock=0,
                unit_price=effective_price,
                sale=detail.sale,
                attempted_by=attempted_by,
            )
            warning = (
                f"El producto '{target_product.name}' (#{target_product.code}) está agotado "
                f"({requested_qty} u. × {format_quetzales(effective_price)} = "
                f"{format_quetzales(oos_record.lost_amount)}). Se incluyó en la factura del cliente "
                f"con cobro Q 0.00 para informar que estaba agotado."
            )
            return DetailProcessResult(
                saved_detail=None,
                out_of_stock_record=oos_record,
                warning_message=warning,
            )

        # Caso 2: Stock parcial (se factura lo disponible y el faltante va a agotados en Q 0.00)
        if requested_qty > max_fulfillable:
            missing_qty = requested_qty - max_fulfillable
            if previous_product_id is not None and previous_product_id != detail.product_id:
                old_product = locked_products[previous_product_id]
                old_product.stock += previous_quantity
                old_product.save(update_fields=["stock", "updated_at"])

            target_product.stock = 0
            target_product.save(update_fields=["stock", "updated_at"])

            detail.quantity = max_fulfillable
            detail.save()

            oos_record = cls.record_out_of_stock_attempt(
                product=target_product,
                requested_quantity=missing_qty,
                available_stock=0,
                unit_price=effective_price,
                sale=detail.sale,
                attempted_by=attempted_by,
            )
            warning = (
                f"Stock parcial para '{target_product.name}' (#{target_product.code}): "
                f"se facturaron {max_fulfillable} u. y {missing_qty} u. quedaron agotadas "
                f"({format_quetzales(oos_record.lost_amount)}). El faltante se incluyó en la "
                f"factura del cliente con cobro Q 0.00."
            )
            return DetailProcessResult(
                saved_detail=detail,
                out_of_stock_record=oos_record,
                warning_message=warning,
            )

        # Caso 3: Stock suficiente para toda la cantidad solicitada
        if previous_product_id == detail.product_id:
            net_needed = requested_qty - previous_quantity
            target_product.stock -= net_needed
            target_product.save(update_fields=["stock", "updated_at"])
        else:
            if previous_product_id is not None:
                old_product = locked_products[previous_product_id]
                old_product.stock += previous_quantity
                old_product.save(update_fields=["stock", "updated_at"])
            target_product.stock -= requested_qty
            target_product.save(update_fields=["stock", "updated_at"])

        detail.save()
        return DetailProcessResult(saved_detail=detail)

    @classmethod
    @transaction.atomic
    def save_sale_detail_with_stock_adjustment(
        cls,
        *,
        detail: SaleDetail,
        attempted_by=None,
    ) -> SaleDetail:
        """
        Guarda un detalle de venta ajustando atómicamente el inventario del producto
        con bloqueo pesimista (select_for_update) para evitar condiciones de carrera.
        """
        previous_product_id: Optional[int] = None
        previous_quantity: int = 0

        if detail.pk:
            previous = (
                SaleDetail.objects.select_for_update()
                .only("product_id", "quantity")
                .get(pk=detail.pk)
            )
            previous_product_id = previous.product_id
            previous_quantity = previous.quantity

        product_ids_to_lock = sorted(
            {pid for pid in (previous_product_id, detail.product_id) if pid is not None}
        )
        locked_products = {
            p.pk: p
            for p in Product.objects.select_for_update().filter(pk__in=product_ids_to_lock)
        }
        target_product = locked_products[detail.product_id]

        if previous_product_id == detail.product_id:
            net_needed = detail.quantity - previous_quantity
            if net_needed > 0 and net_needed > target_product.stock:
                check = cls.check_stock_and_record_if_exhausted(
                    product=target_product,
                    requested_quantity=detail.quantity,
                    unit_price=detail.unit_price,
                    effective_available_stock=target_product.stock + previous_quantity,
                    sale=detail.sale,
                    attempted_by=attempted_by,
                )
                raise ValidationError(check.error_message)
            target_product.stock -= net_needed
            target_product.save(update_fields=["stock", "updated_at"])
        else:
            if target_product.stock == 0 or detail.quantity > target_product.stock:
                check = cls.check_stock_and_record_if_exhausted(
                    product=target_product,
                    requested_quantity=detail.quantity,
                    unit_price=detail.unit_price,
                    effective_available_stock=target_product.stock,
                    sale=detail.sale,
                    attempted_by=attempted_by,
                )
                raise ValidationError(check.error_message)

            if previous_product_id is not None:
                old_product = locked_products[previous_product_id]
                old_product.stock += previous_quantity
                old_product.save(update_fields=["stock", "updated_at"])

            target_product.stock -= detail.quantity
            target_product.save(update_fields=["stock", "updated_at"])

        if detail.unit_price is None:
            detail.unit_price = target_product.sale_price
        detail.save()
        return detail

    @classmethod
    @transaction.atomic
    def delete_sale_detail_with_stock_restore(cls, *, detail: SaleDetail) -> None:
        """Elimina un detalle de venta (si no está protegido) y repone su stock atómicamente."""
        locked_detail = SaleDetail.objects.select_for_update().get(pk=detail.pk)
        product = Product.objects.select_for_update().get(pk=locked_detail.product_id)
        quantity_to_restore = locked_detail.quantity
        locked_detail.delete()
        product.stock += quantity_to_restore
        product.save(update_fields=["stock", "updated_at"])
