from django.contrib import admin

from .models import MenuItem, MenuSection


class MenuItemInline(admin.TabularInline):
    """
    Inline para administrar items dentro de una sección. No incluye `parent`
    aquí porque mezclarlo con la sección complica la UX; los sub-items se
    gestionan desde la vista detalle de cada MenuItem.
    """

    model = MenuItem
    extra = 1
    fk_name = "section"
    fields = (
        "order",
        "title",
        "path",
        "icon",
        "caption",
        "info",
        "disabled",
        "visible_to_roles",
    )
    ordering = ("order",)
    # Solo items top-level (los hijos se ven dentro de su padre)
    verbose_name = "Item top-level"
    verbose_name_plural = "Items top-level"

    def get_queryset(self, request):
        return super().get_queryset(request).filter(parent__isnull=True)


@admin.register(MenuSection)
class MenuSectionAdmin(admin.ModelAdmin):
    list_display = ("subheader", "order", "items_count")
    list_editable = ("order",)
    ordering = ("order",)
    inlines = [MenuItemInline]

    @admin.display(description="Items top-level")
    def items_count(self, obj: MenuSection) -> int:
        return obj.items.filter(parent__isnull=True).count()


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "section",
        "parent",
        "path",
        "icon",
        "order",
        "disabled",
    )
    list_filter = ("section", "disabled")
    search_fields = ("title", "path", "icon")
    list_editable = ("order", "disabled")
    autocomplete_fields = ("parent",)
    fieldsets = (
        (None, {"fields": ("section", "parent", "title", "path", "icon", "order")}),
        ("Opcionales", {"fields": ("caption", "info", "disabled")}),
        ("Visibilidad", {"fields": ("visible_to_roles",)}),
    )

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        # Solo se pueden elegir como padre items que no tengan a su vez padre
        if db_field.name == "parent":
            kwargs["queryset"] = MenuItem.objects.filter(parent__isnull=True)
        return super().formfield_for_foreignkey(db_field, request, **kwargs)
