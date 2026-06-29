from typing import Optional

from django.db.models import QuerySet

from users.models import User

from .defaults import DEFAULT_CATEGORIES
from .models import Category
from .types import CategoryCreateDTO


def list_user_categories(
    user: User, kind: Optional[str] = None
) -> QuerySet[Category]:
    """
    Devuelve el queryset de categorías del usuario, opcionalmente filtrado por
    `kind` (`INCOME` o `EXPENSE`). El ordenamiento por defecto del Meta del modelo
    es por (kind, name).
    """
    qs = Category.objects.filter(user=user)
    if kind:
        qs = qs.filter(kind=kind)
    return qs


def create_category(*, user: User, data: CategoryCreateDTO) -> Category:
    """
    Crea una categoría para el usuario. La unicidad `(user, name, kind)` la
    impone el constraint a nivel de BD; el serializer ya valida antes de llegar
    acá, pero un IntegrityError podría dispararse en una carrera concurrente.
    """
    return Category.objects.create(
        user=user,
        name=data.name,
        kind=data.kind,
        icon=data.icon,
        color=data.color,
    )


def update_category(category: Category, **fields) -> Category:
    """
    Actualiza campos de una categoría. Mismo patrón que `update_user_profile`:
    solo escribe los campos recibidos. No toca `user` (el dueño no cambia) ni
    los timestamps (Django los maneja con auto_now).
    """
    if not fields:
        return category
    for field, value in fields.items():
        setattr(category, field, value)
    category.save(update_fields=list(fields.keys()) + ["updated_at"])
    return category


def delete_category(category: Category) -> None:
    """Elimina la categoría. Pensado para crecer si más adelante se requiere soft delete."""
    category.delete()


def create_default_categories(user: User) -> list[Category]:
    """
    Siembra el set de categorías por defecto para un usuario nuevo. Usa
    `bulk_create` con `ignore_conflicts=True` para que sea idempotente: si por
    cualquier motivo se llama dos veces, no rompe por la constraint de unicidad.
    """
    instances = [
        Category(
            user=user,
            name=entry["name"],
            kind=entry["kind"],
            icon=entry["icon"],
            color=entry["color"],
        )
        for entry in DEFAULT_CATEGORIES
    ]
    return Category.objects.bulk_create(instances, ignore_conflicts=True)
