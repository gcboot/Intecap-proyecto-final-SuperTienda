from datetime import datetime
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.core.management.commands.setup_roles import SELLER_GROUP_NAME, SUPERVISOR_GROUP_NAME
from apps.people.models import Customer, Seller
from apps.products.models import Product
from apps.sales.models import OutOfStockAttempt, Sale, SaleDetail
from apps.sales.reports import SaleInvoicePDFReport
from apps.sales.selectors import (
    get_monthly_out_of_stock_report_data,
    get_sale_details_with_subtotals,
    get_sale_for_invoice,
    get_sales_with_totals,
)
from apps.sales.services import SaleService

User = get_user_model()


class SalesDomainAndAdminTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("setup_roles")

        cls.supervisor = User.objects.create_user(
            username="supervisor1",
            password="Password123!",
            is_staff=True,
        )
        cls.supervisor.groups.add(Group.objects.get(name=SUPERVISOR_GROUP_NAME))

        cls.vendedor = User.objects.create_user(
            username="vendedor1",
            password="Password123!",
            is_staff=True,
        )
        cls.vendedor.groups.add(Group.objects.get(name=SELLER_GROUP_NAME))

        cls.no_role_staff = User.objects.create_user(
            username="sinpermisos",
            password="Password123!",
            is_staff=True,
        )

        cls.customer = Customer.objects.create(
            dpi="2233445560101",
            first_name="Sofía",
            last_name="Castillo",
            phones="5555-7777",
            email="sofia@example.com",
            address="Zona 4, Guatemala",
        )
        cls.seller = Seller.objects.create(
            dpi="3344556670101",
            first_name="Pedro",
            last_name="Ramírez",
            phones="5555-8888",
            email="pedro@example.com",
            address="Zona 7, Guatemala",
        )
        cls.product_in_stock = Product.objects.create(
            code="ACE-01",
            name="Aceite Vegetal",
            brand="Ideal",
            presentation="Botella 1 L",
            purchase_cost=Decimal("18.00"),
            sale_price=Decimal("24.50"),
            stock=10,
            available=True,
        )
        cls.product_out_of_stock = Product.objects.create(
            code="AZU-00",
            name="Azúcar Morena",
            brand="Caña Real",
            presentation="Bolsa 5 lb",
            purchase_cost=Decimal("15.00"),
            sale_price=Decimal("20.00"),
            stock=0,
            available=True,
        )

    def test_sale_detail_deducts_stock_and_calculates_totals(self):
        sale = Sale.objects.create(customer=self.customer, seller=self.seller)
        detail = SaleDetail(sale=sale, product=self.product_in_stock, quantity=3)
        SaleService.save_sale_detail_with_stock_adjustment(detail=detail, attempted_by=self.vendedor)

        self.product_in_stock.refresh_from_db()
        self.assertEqual(self.product_in_stock.stock, 7)
        self.assertEqual(detail.unit_price, Decimal("24.50"))
        self.assertEqual(detail.subtotal, Decimal("73.50"))

        annotated_sale = get_sales_with_totals().get(pk=sale.pk)
        self.assertEqual(annotated_sale.total, Decimal("73.50"))

        annotated_detail = get_sale_details_with_subtotals().get(pk=detail.pk)
        self.assertEqual(annotated_detail.subtotal, Decimal("73.50"))

    def test_protected_delete_prevents_deleting_any_related_record(self):
        sale = Sale.objects.create(customer=self.customer, seller=self.seller)
        SaleDetail.objects.create(
            sale=sale,
            product=self.product_in_stock,
            quantity=1,
            unit_price=Decimal("24.50"),
        )

        with self.assertRaises(ProtectedError):
            self.customer.delete()
        with self.assertRaises(ProtectedError):
            self.seller.delete()
        with self.assertRaises(ProtectedError):
            self.product_in_stock.delete()
        with self.assertRaises(ProtectedError):
            sale.delete()

    def test_admin_includes_out_of_stock_product_at_zero_on_invoice_and_warns_user(self):
        self.client.force_login(self.vendedor)
        add_url = reverse("admin:sales_sale_add")

        # 1. Al cargar el formulario de pedido, el producto agotado aparece seleccionable
        # con su precio actual embebido (data-sale-price) y el JS de autocompletado
        get_response = self.client.get(add_url)
        self.assertEqual(get_response.status_code, 200)
        self.assertContains(get_response, self.product_out_of_stock.name)
        self.assertContains(get_response, 'data-sale-price="20.00"')
        self.assertContains(get_response, "sales/js/sale_detail_price.js")

        now_local = timezone.localtime(timezone.now())
        payload = {
            "date_time_0": now_local.strftime("%Y-%m-%d"),
            "date_time_1": now_local.strftime("%H:%M:%S"),
            "seller": self.seller.pk,
            "customer": self.customer.pk,
            "details-TOTAL_FORMS": "2",
            "details-INITIAL_FORMS": "0",
            "details-MIN_NUM_FORMS": "0",
            "details-MAX_NUM_FORMS": "1000",
            "details-0-product": self.product_in_stock.pk,
            "details-0-quantity": "2",
            "details-0-unit_price": "26.00",
            "details-1-product": self.product_out_of_stock.pk,
            "details-1-quantity": "3",
            "details-1-unit_price": "",
        }

        # 2. Al enviar el pedido:
        # - Factura el producto con stock (2 × Q 26.00 = Q 52.00)
        # - Avisa que el agotado no se cobró y se incluyó en Q 0.00 en la factura
        # - Guarda el registro en OutOfStockAttempt vinculado a la venta (3 × Q 20.00 = Q 60.00 perdido)
        post_response = self.client.post(add_url, data=payload, follow=True)
        self.assertEqual(post_response.status_code, 200)
        self.assertContains(post_response, "está agotado")
        self.assertContains(post_response, "Q 0.00")

        sale = Sale.objects.get()
        self.assertEqual(sale.details.count(), 1)
        billed_detail = sale.details.get()
        self.assertEqual(billed_detail.product, self.product_in_stock)
        self.assertEqual(billed_detail.quantity, 2)
        self.assertEqual(billed_detail.unit_price, Decimal("26.00"))
        self.assertEqual(sale.total, Decimal("52.00"))

        oos_record = OutOfStockAttempt.objects.get(sale=sale, product=self.product_out_of_stock)
        self.assertEqual(oos_record.requested_quantity, 3)
        self.assertEqual(oos_record.available_stock, 0)
        self.assertEqual(oos_record.unit_price, Decimal("20.00"))
        self.assertEqual(oos_record.lost_amount, Decimal("60.00"))
        self.assertEqual(oos_record.customer, self.customer)
        self.assertEqual(oos_record.seller, self.seller)
        self.assertEqual(oos_record.attempted_by, self.vendedor)

        # 3. En la factura PDF del cliente aparece el agotado marcado en 0 / Q 0.00 sin cobrarse
        sale_for_invoice = get_sale_for_invoice(sale.pk)
        report = SaleInvoicePDFReport(sale_for_invoice)
        details_table = report._build_details_table(sale_for_invoice)
        flattened_text = " ".join(
            cell.text for row in details_table._cellvalues for cell in row if hasattr(cell, "text")
        )
        self.assertIn("Aceite Vegetal", flattened_text)
        self.assertIn("Azúcar Morena", flattened_text)
        self.assertIn("AGOTADO", flattened_text)
        self.assertIn("Solicitado: 3 u.", flattened_text)
        self.assertIn("Q 0.00", flattened_text)
        self.assertIn("Q 52.00", flattened_text)
        self.assertNotIn("Q 112.00", flattened_text)

        pdf_response = self.client.get(reverse("admin:sales_sale_invoice_pdf", args=[sale.pk]))
        self.assertEqual(pdf_response.status_code, 200)
        self.assertEqual(pdf_response["Content-Type"], "application/pdf")
        self.assertTrue(pdf_response.content.startswith(b"%PDF-"))

    def test_supervisor_can_save_sale_with_read_only_out_of_stock_inline(self):
        self.client.force_login(self.supervisor)
        add_url = reverse("admin:sales_sale_add")
        get_response = self.client.get(add_url)
        self.assertEqual(get_response.status_code, 200)

        now_local = timezone.localtime(timezone.now())
        payload = {
            "date_time_0": now_local.strftime("%Y-%m-%d"),
            "date_time_1": now_local.strftime("%H:%M:%S"),
            "seller": self.seller.pk,
            "customer": self.customer.pk,
        }
        for inline_admin_formset in get_response.context["inline_admin_formsets"]:
            formset = inline_admin_formset.formset
            prefix = formset.prefix
            payload.update({
                f"{prefix}-TOTAL_FORMS": str(formset.total_form_count()),
                f"{prefix}-INITIAL_FORMS": str(formset.initial_form_count()),
                f"{prefix}-MIN_NUM_FORMS": str(formset.min_num),
                f"{prefix}-MAX_NUM_FORMS": str(formset.max_num),
            })

        response = self.client.post(add_url, data=payload)

        self.assertEqual(response.status_code, 302)
        sale = Sale.objects.get(customer=self.customer, seller=self.seller)
        self.assertEqual(sale.details.count(), 0)

    def test_partial_stock_invoices_available_and_records_missing_as_out_of_stock(self):
        self.product_in_stock.stock = 2
        self.product_in_stock.save(update_fields=["stock"])
        sale = Sale.objects.create(customer=self.customer, seller=self.seller)

        detail = SaleDetail(sale=sale, product=self.product_in_stock, quantity=5)
        result = SaleService.process_inline_sale_detail(detail=detail, attempted_by=self.vendedor)

        self.product_in_stock.refresh_from_db()
        self.assertEqual(self.product_in_stock.stock, 0)
        self.assertIsNotNone(result.saved_detail)
        self.assertEqual(result.saved_detail.quantity, 2)
        self.assertIsNotNone(result.out_of_stock_record)
        self.assertEqual(result.out_of_stock_record.sale, sale)
        self.assertEqual(result.out_of_stock_record.requested_quantity, 3)
        self.assertEqual(result.out_of_stock_record.lost_amount, Decimal("73.50"))
        self.assertIn("Stock parcial", result.warning_message)

    def test_admin_saledetail_form_records_out_of_stock_attempt(self):
        sale = Sale.objects.create(customer=self.customer, seller=self.seller)
        self.client.force_login(self.vendedor)
        add_detail_url = reverse("admin:sales_saledetail_add")

        response = self.client.post(
            add_detail_url,
            data={
                "sale": sale.pk,
                "product": self.product_out_of_stock.pk,
                "quantity": "1",
                "unit_price": "",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "está agotado")
        self.assertEqual(SaleDetail.objects.count(), 0)
        self.assertEqual(
            OutOfStockAttempt.objects.filter(product=self.product_out_of_stock, sale=sale).count(),
            1,
        )

    def test_vendedor_permissions_match_document_strictly(self):
        # 6.2.1 Ventas: ver y crear, NO editar ni eliminar
        self.assertTrue(self.vendedor.has_perm("sales.view_sale"))
        self.assertTrue(self.vendedor.has_perm("sales.add_sale"))
        self.assertFalse(self.vendedor.has_perm("sales.change_sale"))
        self.assertFalse(self.vendedor.has_perm("sales.delete_sale"))

        # 6.2.2 Detalles de ventas: ver, crear y editar, NO eliminar
        self.assertTrue(self.vendedor.has_perm("sales.view_saledetail"))
        self.assertTrue(self.vendedor.has_perm("sales.add_saledetail"))
        self.assertTrue(self.vendedor.has_perm("sales.change_saledetail"))
        self.assertFalse(self.vendedor.has_perm("sales.delete_saledetail"))

        # 6.2.3 Clientes: ver, crear y editar, NO eliminar
        self.assertTrue(self.vendedor.has_perm("people.view_customer"))
        self.assertTrue(self.vendedor.has_perm("people.add_customer"))
        self.assertTrue(self.vendedor.has_perm("people.change_customer"))
        self.assertFalse(self.vendedor.has_perm("people.delete_customer"))

        # 6.2.4 Vendedores: solo ver
        self.assertTrue(self.vendedor.has_perm("people.view_seller"))
        self.assertFalse(self.vendedor.has_perm("people.add_seller"))
        self.assertFalse(self.vendedor.has_perm("people.change_seller"))
        self.assertFalse(self.vendedor.has_perm("people.delete_seller"))

        # 6.2.5 Comentarios: solo ver
        self.assertTrue(self.vendedor.has_perm("comments.view_comment"))
        self.assertFalse(self.vendedor.has_perm("comments.add_comment"))
        self.assertFalse(self.vendedor.has_perm("comments.change_comment"))
        self.assertFalse(self.vendedor.has_perm("comments.delete_comment"))

        # Sin permisos adicionales fuera del documento
        self.assertFalse(self.vendedor.has_perm("products.view_product"))
        self.assertFalse(self.vendedor.has_perm("products.delete_product"))

    def test_both_supervisor_and_vendedor_can_generate_invoice_and_selected_sales_pdfs(self):
        sale_1 = Sale.objects.create(customer=self.customer, seller=self.seller)
        SaleDetail.objects.create(
            sale=sale_1,
            product=self.product_in_stock,
            quantity=2,
            unit_price=Decimal("24.50"),
        )
        sale_2 = Sale.objects.create(customer=self.customer, seller=self.seller)
        SaleDetail.objects.create(
            sale=sale_2,
            product=self.product_in_stock,
            quantity=1,
            unit_price=Decimal("24.50"),
        )

        invoice_url = reverse("admin:sales_sale_invoice_pdf", args=[sale_1.pk])
        changelist_url = reverse("admin:sales_sale_changelist")

        for user in (self.supervisor, self.vendedor):
            self.client.force_login(user)

            # Inciso 8: Factura individual PDF
            res_single = self.client.get(invoice_url)
            self.assertEqual(res_single.status_code, 200)
            self.assertEqual(res_single["Content-Type"], "application/pdf")
            self.assertTrue(res_single.content.startswith(b"%PDF-"))

            # Inciso 9: Informe PDF de ventas seleccionadas
            res_bulk = self.client.post(
                changelist_url,
                data={
                    "action": "generate_selected_sales_pdf",
                    "_selected_action": [str(sale_1.pk), str(sale_2.pk)],
                },
            )
            self.assertEqual(res_bulk.status_code, 200)
            self.assertEqual(res_bulk["Content-Type"], "application/pdf")
            self.assertTrue(res_bulk.content.startswith(b"%PDF-"))

        # Usuario sin permiso view_sale recibe 403
        self.client.force_login(self.no_role_staff)
        res_forbidden = self.client.get(invoice_url)
        self.assertEqual(res_forbidden.status_code, 403)

    def test_monthly_out_of_stock_selector_and_pdf_reports(self):
        attempt_nov = OutOfStockAttempt.objects.create(
            product=self.product_out_of_stock,
            customer=self.customer,
            seller=self.seller,
            requested_quantity=3,
            available_stock=0,
            unit_price=Decimal("20.00"),
            attempted_by=self.vendedor,
        )
        attempt_dec_1 = OutOfStockAttempt.objects.create(
            product=self.product_out_of_stock,
            customer=self.customer,
            seller=self.seller,
            requested_quantity=2,
            available_stock=0,
            unit_price=Decimal("22.50"),
            attempted_by=self.vendedor,
        )
        attempt_dec_2 = OutOfStockAttempt.objects.create(
            product=self.product_in_stock,
            customer=self.customer,
            seller=self.seller,
            requested_quantity=5,
            available_stock=2,
            unit_price=Decimal("24.50"),
            attempted_by=self.vendedor,
        )

        tz = timezone.get_current_timezone()
        OutOfStockAttempt.objects.filter(pk=attempt_nov.pk).update(
            attempted_at=timezone.make_aware(datetime(2026, 11, 15, 10, 0), tz)
        )
        OutOfStockAttempt.objects.filter(pk=attempt_dec_1.pk).update(
            attempted_at=timezone.make_aware(datetime(2026, 12, 3, 14, 30), tz)
        )
        OutOfStockAttempt.objects.filter(pk=attempt_dec_2.pk).update(
            attempted_at=timezone.make_aware(datetime(2026, 12, 8, 9, 15), tz)
        )

        # Verifica agrupación mensual por unidades, precio unitario y monto perdido (sin intentos)
        report_data = get_monthly_out_of_stock_report_data()
        self.assertEqual(len(report_data.months), 2)
        self.assertEqual(report_data.total_requested_units, 10)
        # Nov: 3*20 = 60.00; Dic: 2*22.50 (45.00) + 5*24.50 (122.50) = 167.50 -> Total: 227.50
        self.assertEqual(report_data.grand_total_lost_amount, Decimal("227.50"))

        dec_section = report_data.months[0]
        nov_section = report_data.months[1]
        self.assertEqual(dec_section.month_label, "Diciembre 2026")
        self.assertEqual(dec_section.total_requested_units, 7)
        self.assertEqual(dec_section.total_lost_amount, Decimal("167.50"))
        self.assertEqual(dec_section.products[0].unit_price, Decimal("24.50"))
        self.assertEqual(dec_section.products[0].total_requested_units, 5)
        self.assertEqual(nov_section.month_label, "Noviembre 2026")
        self.assertEqual(nov_section.total_requested_units, 3)
        self.assertEqual(nov_section.total_lost_amount, Decimal("60.00"))
        self.assertEqual(nov_section.products[0].unit_price, Decimal("20.00"))

        # Verifica botón PDF mensual y acción masiva en Django Admin para Supervisor
        self.client.force_login(self.supervisor)
        changelist_url = reverse("admin:sales_outofstockattempt_changelist")
        monthly_pdf_url = reverse("admin:sales_outofstockattempt_monthly_pdf")

        res_list = self.client.get(changelist_url)
        self.assertEqual(res_list.status_code, 200)
        self.assertContains(res_list, "Informe PDF de agotados por mes")

        res_pdf = self.client.get(monthly_pdf_url)
        self.assertEqual(res_pdf.status_code, 200)
        self.assertEqual(res_pdf["Content-Type"], "application/pdf")
        self.assertTrue(res_pdf.content.startswith(b"%PDF-"))

        res_action_pdf = self.client.post(
            changelist_url,
            data={
                "action": "generate_monthly_lost_sales_pdf",
                "_selected_action": [str(attempt_nov.pk), str(attempt_dec_1.pk)],
            },
        )
        self.assertEqual(res_action_pdf.status_code, 200)
        self.assertEqual(res_action_pdf["Content-Type"], "application/pdf")
        self.assertTrue(res_action_pdf.content.startswith(b"%PDF-"))

        # Usuario sin permiso view_outofstockattempt recibe 403
        self.client.force_login(self.no_role_staff)
        self.assertEqual(self.client.get(monthly_pdf_url).status_code, 403)
