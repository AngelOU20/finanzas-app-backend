from django.contrib import admin

from .models import Budget


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = (
        "category",
        "amount",
        "currency",
        "period_type",
        "warning_threshold",
        "is_active",
        "user",
        "updated_at",
    )
    list_filter = ("period_type", "currency", "is_active", "user")
    search_fields = (
        "category__name",
        "user__username",
        "user__email",
    )
    autocomplete_fields = ("user", "category")
    readonly_fields = ("created_at", "updated_at")
    list_editable = ("is_active",)
    fieldsets = (
        (None, {"fields": ("user", "category", "period_type")}),
        ("Límite", {"fields": ("amount", "currency", "warning_threshold")}),
        ("Estado", {"fields": ("is_active",)}),
        ("Metadatos", {"fields": ("created_at", "updated_at")}),
    )
