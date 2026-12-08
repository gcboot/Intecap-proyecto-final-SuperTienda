from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from apps.products.models import Product


class ProductModelAndViewTests(TestCase):
    def test_product_has_presentation_and_no_lost_sale_attempts_field(self):
        field_names = {f.name for f in Product._meta.get_fields()}
        self.assertIn("presentation", field_names)
        self.assertNotIn("lost_sale_attempts", field_names)

    def test_product_list_renders_presentation(self):
        Product.objects.create(
            code="ARR-001",
            name="Arroz Blanco",
            brand="Gallo Dorado",
            presentation="Bolsa 2 lb",
            purchase_cost=Decimal("8.50"),
            sale_price=Decimal("12.00"),
            stock=25,
            available=True,
        )
        response = self.client.get(reverse("product_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Arroz Blanco")
        self.assertContains(response, "Bolsa 2 lb")
