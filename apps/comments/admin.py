from django.contrib import admin

from apps.core.admin_mixins import ProtectedDeleteAdminMixin

from .models import Comment


@admin.register(Comment)
class CommentAdmin(ProtectedDeleteAdminMixin, admin.ModelAdmin):
    list_display = ("display_name", "rating", "short_content", "created_at")
    list_filter = ("rating", "created_at")
    search_fields = ("author_name", "content")
    ordering = ("-created_at",)
    readonly_fields = ("created_at",)

    @admin.display(description="Nombre")
    def display_name(self, obj: Comment) -> str:
        return obj.display_name

    @admin.display(description="Contenido")
    def short_content(self, obj: Comment) -> str:
        if len(obj.content) > 60:
            return f"{obj.content[:60]}..."
        return obj.content
