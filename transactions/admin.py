from django.contrib import admin

from .models import Transaction


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = (
        "date",
        "kind",
        "amount",
        "account",
        "to_account",
        "category",
        "user",
    )
    list_filter = ("kind", "date", "category", "account")
    search_fields = (
        "description",
        "user__username",
        "user__email",
        "account__name",
        "to_account__name",
    )
    date_hierarchy = "date"
    autocomplete_fields = ("user", "account", "to_account", "category")
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        (None, {"fields": ("user", "kind", "amount", "date")}),
        ("Cuentas", {"fields": ("account", "to_account")}),
        ("Clasificación", {"fields": ("category", "tags")}),
        ("Detalle", {"fields": ("description",)}),
        ("Metadatos", {"fields": ("created_at", "updated_at")}),
    )
