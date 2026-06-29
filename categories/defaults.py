"""
Catálogo de categorías por defecto que se siembran a un usuario recién creado.

Mantener esta lista sincronizada con el `ICON_REGISTRY` del frontend; si una
key de icono no existe en el registry, el front mostrará el icono fallback.
"""

DEFAULT_CATEGORIES: list[dict] = [
    # --- Gastos ---
    {"name": "Comida", "kind": "EXPENSE", "icon": "cart", "color": "#FF6B6B"},
    {"name": "Transporte", "kind": "EXPENSE", "icon": "bus", "color": "#4ECDC4"},
    {"name": "Vivienda", "kind": "EXPENSE", "icon": "home", "color": "#45B7D1"},
    {"name": "Salud", "kind": "EXPENSE", "icon": "heart", "color": "#F38181"},
    {"name": "Entretenimiento", "kind": "EXPENSE", "icon": "game", "color": "#AA96DA"},
    {"name": "Otros gastos", "kind": "EXPENSE", "icon": "wallet", "color": "#95A5A6"},
    # --- Ingresos ---
    {"name": "Salario", "kind": "INCOME", "icon": "money-bag", "color": "#52C41A"},
    {"name": "Freelance", "kind": "INCOME", "icon": "briefcase", "color": "#1890FF"},
    {"name": "Inversiones", "kind": "INCOME", "icon": "chart", "color": "#722ED1"},
    {"name": "Otros ingresos", "kind": "INCOME", "icon": "plus", "color": "#13C2C2"},
]
