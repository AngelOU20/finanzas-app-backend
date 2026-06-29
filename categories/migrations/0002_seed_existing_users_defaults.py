from django.db import migrations

# Lista paralela a categories.defaults.DEFAULT_CATEGORIES, copiada acá para que
# la migración sea estable y no dependa del código de la app (que puede cambiar).
DEFAULT_CATEGORIES = [
    {"name": "Comida", "kind": "EXPENSE", "icon": "cart", "color": "#FF6B6B"},
    {"name": "Transporte", "kind": "EXPENSE", "icon": "bus", "color": "#4ECDC4"},
    {"name": "Vivienda", "kind": "EXPENSE", "icon": "home", "color": "#45B7D1"},
    {"name": "Salud", "kind": "EXPENSE", "icon": "heart", "color": "#F38181"},
    {"name": "Entretenimiento", "kind": "EXPENSE", "icon": "game", "color": "#AA96DA"},
    {"name": "Otros gastos", "kind": "EXPENSE", "icon": "wallet", "color": "#95A5A6"},
    {"name": "Salario", "kind": "INCOME", "icon": "money-bag", "color": "#52C41A"},
    {"name": "Freelance", "kind": "INCOME", "icon": "briefcase", "color": "#1890FF"},
    {"name": "Inversiones", "kind": "INCOME", "icon": "chart", "color": "#722ED1"},
    {"name": "Otros ingresos", "kind": "INCOME", "icon": "plus", "color": "#13C2C2"},
]


def seed_defaults_for_existing_users(apps, schema_editor):
    """
    Para cada usuario existente, crea las categorías por defecto que aún no tenga.
    `ignore_conflicts=True` hace la operación idempotente respecto a la
    constraint de unicidad `(user, name, kind)`.
    """
    User = apps.get_model("users", "User")
    Category = apps.get_model("categories", "Category")

    instances = []
    for user in User.objects.all():
        for entry in DEFAULT_CATEGORIES:
            instances.append(
                Category(
                    user=user,
                    name=entry["name"],
                    kind=entry["kind"],
                    icon=entry["icon"],
                    color=entry["color"],
                )
            )

    if instances:
        Category.objects.bulk_create(instances, ignore_conflicts=True)


def unseed_defaults_for_existing_users(apps, schema_editor):
    """
    Reverso: elimina las categorías sembradas. Solo borra las que matchean
    exactamente nombre + kind del seed, para no tocar categorías custom del user.
    """
    Category = apps.get_model("categories", "Category")
    for entry in DEFAULT_CATEGORIES:
        Category.objects.filter(name=entry["name"], kind=entry["kind"]).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("categories", "0001_create_category"),
    ]

    operations = [
        migrations.RunPython(
            seed_defaults_for_existing_users,
            reverse_code=unseed_defaults_for_existing_users,
        ),
    ]
