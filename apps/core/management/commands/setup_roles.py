from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand
from django.db import transaction


SUPERVISOR_GROUP_NAME = "Supervisores"
SELLER_GROUP_NAME = "Vendedores"

SUPERVISOR_APPS = (
    "people",
    "products",
    "sales",
    "comments",
    "admin_interface",
)

SELLER_PERMISSIONS: dict[str, tuple[str, ...]] = {
    "sales": (
        "view_sale",
        "add_sale",
        "view_saledetail",
        "add_saledetail",
        "change_saledetail",
    ),
    "people": (
        "view_customer",
        "add_customer",
        "change_customer",
        "view_seller",
    ),
    "comments": (
        "view_comment",
    ),
}


def sync_roles() -> tuple[Group, Group]:
    """
    Crea o sincroniza de forma idempotente los grupos Supervisores y Vendedores
    con los permisos exactos del caso Supertienda.
    """
    with transaction.atomic():
        supervisors_group, _ = Group.objects.get_or_create(name=SUPERVISOR_GROUP_NAME)
        supervisor_perms = Permission.objects.filter(
            content_type__app_label__in=SUPERVISOR_APPS
        )
        supervisors_group.permissions.set(supervisor_perms)

        sellers_group, _ = Group.objects.get_or_create(name=SELLER_GROUP_NAME)
        seller_perm_objects = []
        for app_label, codenames in SELLER_PERMISSIONS.items():
            perms = Permission.objects.filter(
                content_type__app_label=app_label,
                codename__in=codenames,
            )
            seller_perm_objects.extend(perms)
        sellers_group.permissions.set(seller_perm_objects)

    return supervisors_group, sellers_group


class Command(BaseCommand):
    help = "Crea y sincroniza los grupos Supervisores y Vendedores con los permisos del documento."

    def handle(self, *args, **options):
        supervisors, sellers = sync_roles()
        self.stdout.write(
            self.style.SUCCESS(
                f"Roles configurados correctamente: "
                f"{supervisors.name} ({supervisors.permissions.count()} permisos), "
                f"{sellers.name} ({sellers.permissions.count()} permisos)."
            )
        )
