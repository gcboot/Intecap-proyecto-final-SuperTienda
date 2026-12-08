from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase

from apps.people.models import Customer, Seller


class PeopleModelsTests(TestCase):
    def test_create_valid_customer_and_seller(self):
        customer = Customer.objects.create(
            dpi="1234567890101",
            first_name="Ana María",
            last_name="Pérez López",
            phones="5555-1111, 2222-3333",
            email="ana@example.com",
            address="Zona 1, Ciudad de Guatemala",
        )
        seller = Seller.objects.create(
            dpi="9876543210101",
            first_name="Carlos",
            last_name="Méndez",
            phones="4444-2222",
            email="carlos@example.com",
            address="Zona 10, Ciudad de Guatemala",
        )
        self.assertEqual(customer.full_name, "Ana María Pérez López")
        self.assertEqual(seller.full_name, "Carlos Méndez")
        self.assertIn("1234567890101", str(customer))

    def test_dpi_must_be_13_numeric_digits(self):
        customer = Customer(
            dpi="12345",
            first_name="Luis",
            last_name="Gómez",
            phones="5555-0000",
            address="Mixco",
        )
        with self.assertRaises(ValidationError):
            customer.full_clean()

    def test_dpi_must_be_unique(self):
        Customer.objects.create(
            dpi="1111222230101",
            first_name="Cliente",
            last_name="Uno",
            phones="5555-1111",
            address="Guatemala",
        )
        with self.assertRaises(IntegrityError):
            Customer.objects.create(
                dpi="1111222230101",
                first_name="Cliente",
                last_name="Dos",
                phones="5555-2222",
                address="Guatemala",
            )
