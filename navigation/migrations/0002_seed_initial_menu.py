from django.db import migrations

# Datos iniciales del menú. Coincide con el `navMenuMock` que tiene el frontend
# para que al activar `USE_BACKEND_MENU = true` no haya regresión visual.
#
# Roles válidos: 'ADMIN' y 'USER' (de users.User.Role).
INITIAL_SECTIONS = [
    {
        "subheader": "General",
        "order": 0,
        "items": [
            {
                "title": "Inicio",
                "path": "/",
                "icon": "home",
                "order": 0,
                "visible_to_roles": ["ADMIN", "USER"],
            },
            {
                "title": "Mi perfil",
                "path": "/profile",
                "icon": "user",
                "order": 1,
                "visible_to_roles": ["ADMIN", "USER"],
            },
        ],
    },
    {
        "subheader": "Finanzas",
        "order": 1,
        "items": [
            {
                "title": "Cuentas",
                "path": "/cuentas",
                "icon": "wallet",
                "order": 0,
                "visible_to_roles": ["ADMIN", "USER"],
            },
            {
                "title": "Transacciones",
                "path": "/transacciones",
                "icon": "money-bag",
                "order": 1,
                "visible_to_roles": ["ADMIN", "USER"],
                "children": [
                    {
                        "title": "Listado",
                        "path": "/transacciones",
                        "order": 0,
                        "visible_to_roles": ["ADMIN", "USER"],
                    },
                    {
                        "title": "Nueva",
                        "path": "/transacciones/nueva",
                        "order": 1,
                        "visible_to_roles": ["ADMIN", "USER"],
                    },
                ],
            },
        ],
    },
]


def seed_menu(apps, schema_editor):
    MenuSection = apps.get_model("navigation", "MenuSection")
    MenuItem = apps.get_model("navigation", "MenuItem")

    for section_data in INITIAL_SECTIONS:
        section = MenuSection.objects.create(
            subheader=section_data["subheader"],
            order=section_data["order"],
        )
        for item_data in section_data["items"]:
            children = item_data.pop("children", [])
            parent = MenuItem.objects.create(section=section, **item_data)
            for child_data in children:
                MenuItem.objects.create(section=section, parent=parent, **child_data)


def unseed_menu(apps, schema_editor):
    """Reversal: borra todo lo que sembramos. Borrar las secciones cascadea a items."""
    MenuSection = apps.get_model("navigation", "MenuSection")
    subheaders = [s["subheader"] for s in INITIAL_SECTIONS]
    MenuSection.objects.filter(subheader__in=subheaders).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("navigation", "0001_create_menu_models"),
    ]

    operations = [
        migrations.RunPython(seed_menu, reverse_code=unseed_menu),
    ]
