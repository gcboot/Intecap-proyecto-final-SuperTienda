from decimal import Decimal

from admin_interface.models import Theme
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase

from apps.core.formatting import format_quetzales
from apps.core.management.commands.setup_roles import SELLER_GROUP_NAME, SUPERVISOR_GROUP_NAME
from apps.core.validators import dpi_validator, phone_validator


class CoreUtilitiesTests(TestCase):
    def test_dpi_validator_accepts_13_digits(self):
        dpi_validator("1234567890101")

    def test_dpi_validator_rejects_invalid_values(self):
        for bad_dpi in ("123456789010", "12345678901012", "123456789010A", "1234 56789 0101"):
            with self.assertRaises(ValidationError):
                dpi_validator(bad_dpi)

    def test_phone_validator(self):
        phone_validator("+502 5555-1234, 2222-3333")
        with self.assertRaises(ValidationError):
            phone_validator("abc")

    def test_format_quetzales(self):
        self.assertEqual(format_quetzales(Decimal("1250.5")), "Q 1,250.50")
        self.assertEqual(format_quetzales(None), "Q 0.00")

    def test_setup_roles_is_idempotent(self):
        call_command("setup_roles")
        call_command("setup_roles")
        from django.contrib.auth.models import Group

        supervisors = Group.objects.get(name=SUPERVISOR_GROUP_NAME)
        sellers = Group.objects.get(name=SELLER_GROUP_NAME)
        self.assertEqual(supervisors.permissions.count(), 32)
        self.assertEqual(sellers.permissions.count(), 10)

    def test_setup_admin_theme(self):
        call_command("setup_admin_theme")
        theme = Theme.objects.get(name="Super Tienda")
        self.assertTrue(theme.active)
        self.assertEqual(theme.title, "Super Tienda — Panel Administrativo")

    def test_health_check_endpoint(self):
        response = self.client.get("/health/")
        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content, {"status": "ok"})
