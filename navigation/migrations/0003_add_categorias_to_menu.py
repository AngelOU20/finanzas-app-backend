from django.db import migrations

CATEGORIAS_ITEM = {
    "title": "Categorías",
    "path": "/categorias",
    "icon": "tag",
    "order": 2,
    "visible_to_roles": ["ADMIN", "USER"],
}


def add_categorias_item(apps, schema_editor):
    MenuSection = apps.get_model("navigation", "MenuSection")
    MenuItem = apps.get_model("navigation", "MenuItem")

    finanzas = MenuSection.objects.filter(subheader="Finanzas").first()
    if finanzas is None:
        # Si la sección no existe (caso raro: alguien la borró desde admin), no hacemos nada.
        return

    # Idempotencia: si ya existe el item, no lo duplicamos
    if MenuItem.objects.filter(section=finanzas, path=CATEGORIAS_ITEM["path"]).exists():
        return

    MenuItem.objects.create(
        section=finanzas,
        parent=None,
        **CATEGORIAS_ITEM,
    )


def remove_categorias_item(apps, schema_editor):
    MenuItem = apps.get_model("navigation", "MenuItem")
    MenuItem.objects.filter(path=CATEGORIAS_ITEM["path"]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("navigation", "0002_seed_initial_menu"),
    ]

    operations = [
        migrations.RunPython(add_categorias_item, reverse_code=remove_categorias_item),
    ]
