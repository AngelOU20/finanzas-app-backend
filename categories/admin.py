from django.contrib import admin

from .models import Category


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "kind", "user", "icon", "color", "updated_at")
    list_filter = ("kind", "user")
    search_fields = ("name", "user__username", "user__email")
    autocomplete_fields = ("user",)
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        (None, {"fields": ("user", "name", "kind")}),
        ("Apariencia", {"fields": ("icon", "color")}),
        ("Metadatos", {"fields": ("created_at", "updated_at")}),
    )
