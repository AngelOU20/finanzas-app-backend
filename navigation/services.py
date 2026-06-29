from django.db.models import Prefetch

from users.models import User

from .models import MenuItem, MenuSection


def _serialize_item(item: MenuItem, visible_children: list[MenuItem]) -> dict:
    """
    Serializa un MenuItem al dict que espera el frontend, omitiendo los campos
    opcionales cuando están vacíos para que la respuesta sea esparsa
    (match con el mock del front: { title, path, icon } sin claves extra).
    """
    data: dict = {
        "title": item.title,
        "path": item.path,
        "icon": item.icon,
    }
    if item.caption:
        data["caption"] = item.caption
    if item.info:
        data["info"] = item.info
    if item.disabled:
        data["disabled"] = True
    if visible_children:
        data["children"] = [_serialize_item(child, []) for child in visible_children]
    return data


def build_menu_for(user: User) -> list[dict]:
    """
    Construye el menú filtrado por el rol del usuario. Devuelve una lista de
    secciones; cada sección incluye solo los items visibles para el usuario.
    Secciones que quedan sin items visibles se omiten.

    Hace una sola query con prefetch para evitar N+1 sobre items y children.
    """
    sections = MenuSection.objects.prefetch_related(
        Prefetch(
            "items",
            queryset=MenuItem.objects.select_related("parent").order_by("order", "id"),
        )
    ).order_by("order", "id")

    result: list[dict] = []
    for section in sections:
        # Separar top-level vs hijos en memoria (ya están prefetcheados)
        top_level = [i for i in section.items.all() if i.parent_id is None]
        children_by_parent: dict[int, list[MenuItem]] = {}
        for item in section.items.all():
            if item.parent_id is not None and item.is_visible_to(user):
                children_by_parent.setdefault(item.parent_id, []).append(item)

        # Filtrar top-level por visibilidad y serializar con sus hijos visibles
        visible_items = []
        for item in top_level:
            if not item.is_visible_to(user):
                continue
            visible_items.append(
                _serialize_item(item, children_by_parent.get(item.id, []))
            )

        if not visible_items:
            # Sección vacía tras filtrado → no la mandamos
            continue

        result.append({"subheader": section.subheader, "items": visible_items})

    return result
