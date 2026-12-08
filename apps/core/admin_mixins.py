from django.contrib import admin, messages
from django.db.models.deletion import ProtectedError


class ProtectedDeleteAdminMixin:
    """
    Mixin para Django Admin que garantiza un manejo amigable de ProtectedError.
    Si un registro está relacionado con otro (on_delete=models.PROTECT), evita errores
    inesperados e informa claramente al usuario que no puede eliminarse.
    """

    def delete_model(self, request, obj):
        try:
            super().delete_model(request, obj)
        except ProtectedError:
            self.message_user(
                request,
                f"No se puede eliminar '{obj}' porque está relacionado con otros registros activos.",
                level=messages.ERROR,
            )

    def delete_queryset(self, request, queryset):
        try:
            super().delete_queryset(request, queryset)
        except ProtectedError:
            self.message_user(
                request,
                "No se pueden eliminar los registros seleccionados porque uno o más están relacionados con otros registros.",
                level=messages.ERROR,
            )
