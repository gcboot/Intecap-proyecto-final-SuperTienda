from admin_interface.models import Theme
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Configura el tema visual inicial de Super Tienda en Django Admin."

    def handle(self, *args, **options):
        theme, created = Theme.objects.update_or_create(
            name="Super Tienda",
            defaults={
                "active": True,
                "title": "Super Tienda — Panel Administrativo",
                "title_color": "#FFFFFF",
                "title_visible": True,
                "css_header_background_color": "#0F172A",
                "css_header_text_color": "#F8FAFC",
                "css_header_link_color": "#FBBF24",
                "css_header_link_hover_color": "#FDE68A",
                "css_module_background_color": "#1E293B",
                "css_module_text_color": "#FFFFFF",
                "css_module_link_color": "#FFFFFF",
                "css_module_link_hover_color": "#FDE68A",
                "css_module_rounded_corners": True,
                "css_generic_link_color": "#B45309",
                "css_generic_link_hover_color": "#0F172A",
                "css_save_button_background_color": "#D97706",
                "css_save_button_background_hover_color": "#B45309",
                "css_save_button_text_color": "#FFFFFF",
                "css_delete_button_background_color": "#DC2626",
                "css_delete_button_background_hover_color": "#B91C1C",
                "css_delete_button_text_color": "#FFFFFF",
                "list_filter_dropdown": True,
                "recent_actions_visible": True,
                "language_chooser_active": False,
            },
        )
        Theme.objects.exclude(pk=theme.pk).update(active=False)
        action = "creado" if created else "actualizado"
        self.stdout.write(
            self.style.SUCCESS(f"Tema visual '{theme.name}' {action} y activado correctamente.")
        )
