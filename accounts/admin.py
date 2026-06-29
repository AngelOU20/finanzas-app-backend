from django.contrib import admin

from .models import Account


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "type",
        "currency",
        "current_balance",
        "user",
        "is_archived",
        "updated_at",
    )
    list_filter = ("type", "currency", "is_archived", "user")
    search_fields = ("name", "user__username", "user__email")
    autocomplete_fields = ("user",)
    readonly_fields = ("current_balance", "created_at", "updated_at")
    list_editable = ("is_archived",)
    fieldsets = (
        (None, {"fields": ("user", "name", "type", "currency")}),
        ("Saldos", {"fields": ("initial_balance", "current_balance")}),
        ("Apariencia", {"fields": ("icon", "color")}),
        ("Estado", {"fields": ("is_archived",)}),
        ("Metadatos", {"fields": ("created_at", "updated_at")}),
    )
