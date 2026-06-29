from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiParameter,
    OpenApiResponse,
    OpenApiTypes,
    extend_schema,
    extend_schema_view,
)

from .models import Transaction
from .serializers import (
    TransactionCreateSerializer,
    TransactionResponseSerializer,
    TransactionUpdateSerializer,
)

_TAG = "Transacciones"

# --- Filtros (query params) ---

_KIND_PARAM = OpenApiParameter(
    name="kind",
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    required=False,
    enum=[c.value for c in Transaction.Kind],
    description="Filtra por tipo de movimiento.",
)
_CATEGORY_PARAM = OpenApiParameter(
    name="category",
    type=OpenApiTypes.INT,
    location=OpenApiParameter.QUERY,
    required=False,
    description="ID de la categoría a filtrar.",
)
_ACCOUNT_PARAM = OpenApiParameter(
    name="account",
    type=OpenApiTypes.INT,
    location=OpenApiParameter.QUERY,
    required=False,
    description="ID de cuenta. Matchea cuenta origen o destino (para transferencias).",
)
_MONTH_PARAM = OpenApiParameter(
    name="month",
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    required=False,
    description="Mes en formato YYYY-MM (ej. '2026-05'). Atajo de date_from/date_to.",
)
_YEAR_PARAM = OpenApiParameter(
    name="year",
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    required=False,
    description="Año en formato YYYY (ej. '2026').",
)
_DATE_FROM_PARAM = OpenApiParameter(
    name="date_from",
    type=OpenApiTypes.DATE,
    location=OpenApiParameter.QUERY,
    required=False,
    description="Fecha mínima inclusive (YYYY-MM-DD).",
)
_DATE_TO_PARAM = OpenApiParameter(
    name="date_to",
    type=OpenApiTypes.DATE,
    location=OpenApiParameter.QUERY,
    required=False,
    description="Fecha máxima inclusive (YYYY-MM-DD).",
)
_AMOUNT_MIN_PARAM = OpenApiParameter(
    name="amount_min",
    type=OpenApiTypes.DECIMAL,
    location=OpenApiParameter.QUERY,
    required=False,
    description="Monto mínimo (inclusive).",
)
_AMOUNT_MAX_PARAM = OpenApiParameter(
    name="amount_max",
    type=OpenApiTypes.DECIMAL,
    location=OpenApiParameter.QUERY,
    required=False,
    description="Monto máximo (inclusive).",
)
_TAG_PARAM = OpenApiParameter(
    name="tag",
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    required=False,
    description="Match exacto contra un tag de la lista.",
)
_SEARCH_PARAM = OpenApiParameter(
    name="search",
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    required=False,
    description="Substring case-insensitive sobre `description`.",
)
_INCLUDE_HIDDEN_PARAM = OpenApiParameter(
    name="include_hidden",
    type=OpenApiTypes.BOOL,
    location=OpenApiParameter.QUERY,
    required=False,
    description=(
        "Si es `true`, incluye también las transacciones marcadas con "
        "`is_hidden=true`. Por default se ocultan (es un filtro **visual**, "
        "no afecta balances ni presupuestos)."
    ),
)

_FILTERS = [
    _KIND_PARAM,
    _CATEGORY_PARAM,
    _ACCOUNT_PARAM,
    _MONTH_PARAM,
    _YEAR_PARAM,
    _DATE_FROM_PARAM,
    _DATE_TO_PARAM,
    _AMOUNT_MIN_PARAM,
    _AMOUNT_MAX_PARAM,
    _TAG_PARAM,
    _SEARCH_PARAM,
    _INCLUDE_HIDDEN_PARAM,
]

# --- Ejemplos ---

_EXPENSE_EXAMPLE = OpenApiExample(
    name="Gasto en categoría Comida",
    value={
        "id": 12,
        "kind": "EXPENSE",
        "amount": "350.50",
        "date": "2026-05-16",
        "description": "Almuerzo con cliente",
        "tags": ["trabajo"],
        "account": {
            "id": 1,
            "name": "Cuenta sueldo",
            "type": "BANK",
            "currency": "ARS",
            "icon": "wallet",
            "color": "#52C41A",
        },
        "to_account": None,
        "category": {
            "id": 4,
            "name": "Comida",
            "kind": "EXPENSE",
            "icon": "cart",
            "color": "#FF6B6B",
        },
        "created_at": "2026-05-16T12:00:00Z",
        "updated_at": "2026-05-16T12:00:00Z",
    },
    response_only=True,
)

_TRANSFER_EXAMPLE = OpenApiExample(
    name="Transferencia entre cuentas",
    value={
        "id": 13,
        "kind": "TRANSFER",
        "amount": "100000.00",
        "date": "2026-05-16",
        "description": "Pase a ahorro",
        "tags": [],
        "account": {
            "id": 1,
            "name": "Cuenta sueldo",
            "type": "BANK",
            "currency": "ARS",
            "icon": "wallet",
            "color": "#52C41A",
        },
        "to_account": {
            "id": 2,
            "name": "Caja de ahorro",
            "type": "SAVINGS",
            "currency": "ARS",
            "icon": "piggy-bank",
            "color": "#1890FF",
        },
        "category": None,
        "created_at": "2026-05-16T12:05:00Z",
        "updated_at": "2026-05-16T12:05:00Z",
    },
    response_only=True,
)


# --- Schemas ---

transactions_list_create_schema = extend_schema_view(
    get=extend_schema(
        summary="Listar transacciones del usuario",
        description=(
            "Devuelve las transacciones del usuario autenticado con FKs "
            "expandidas (account, to_account, category). Soporta múltiples "
            "filtros combinables vía query params."
        ),
        tags=[_TAG],
        parameters=_FILTERS,
        responses={
            200: TransactionResponseSerializer(many=True),
            400: OpenApiResponse(description="Algún filtro tiene formato inválido."),
            401: OpenApiResponse(description="No autenticado."),
        },
    ),
    post=extend_schema(
        summary="Crear una transacción",
        description=(
            "Crea una transacción. Valida coherencia entre `kind`, `category` "
            "y `to_account`. Actualiza atómicamente el `current_balance` de las "
            "cuentas afectadas (con `select_for_update` para evitar races)."
        ),
        tags=[_TAG],
        request=TransactionCreateSerializer,
        responses={
            201: TransactionResponseSerializer,
            400: OpenApiResponse(
                description="Error de validación.",
                response={"type": "object"},
                examples=[
                    OpenApiExample(
                        name="Categoría no matchea el kind",
                        value={
                            "category": [
                                "La categoría es de tipo 'INCOME' pero la transacción es 'EXPENSE'. Deben coincidir."
                            ]
                        },
                    ),
                    OpenApiExample(
                        name="TRANSFER a la misma cuenta",
                        value={"to_account": ["No podés transferir a la misma cuenta."]},
                    ),
                    OpenApiExample(
                        name="Cuentas con distinta moneda",
                        value={
                            "to_account": [
                                "Las cuentas deben tener la misma moneda (ARS vs USD)."
                            ]
                        },
                    ),
                    OpenApiExample(
                        name="Cuenta archivada",
                        value={"account": ["La cuenta origen está archivada."]},
                    ),
                ],
            ),
            401: OpenApiResponse(description="No autenticado."),
        },
        examples=[
            OpenApiExample(
                name="Crear gasto",
                value={
                    "account": 1,
                    "category": 4,
                    "kind": "EXPENSE",
                    "amount": "350.50",
                    "date": "2026-05-16",
                    "description": "Almuerzo con cliente",
                    "tags": ["trabajo"],
                },
                request_only=True,
            ),
            OpenApiExample(
                name="Crear transferencia",
                value={
                    "account": 1,
                    "to_account": 2,
                    "kind": "TRANSFER",
                    "amount": "100000.00",
                    "date": "2026-05-16",
                    "description": "Pase a ahorro",
                },
                request_only=True,
            ),
            _EXPENSE_EXAMPLE,
            _TRANSFER_EXAMPLE,
        ],
    ),
)


transaction_detail_schema = extend_schema_view(
    get=extend_schema(
        summary="Obtener una transacción",
        tags=[_TAG],
        responses={
            200: TransactionResponseSerializer,
            401: OpenApiResponse(description="No autenticado."),
            404: OpenApiResponse(description="Transacción no encontrada."),
        },
    ),
    patch=extend_schema(
        summary="Actualizar una transacción",
        description=(
            "Actualiza campos de una transacción. Reconcilia atómicamente los "
            "balances de las cuentas afectadas (revierte el impacto viejo y "
            "aplica el nuevo). Todas las validaciones de coherencia (`kind` ↔ "
            "`category`, `TRANSFER` ↔ `to_account`) se aplican contra el "
            "estado efectivo (instance + cambios)."
        ),
        tags=[_TAG],
        request=TransactionUpdateSerializer,
        responses={
            200: TransactionResponseSerializer,
            400: OpenApiResponse(description="Error de validación."),
            401: OpenApiResponse(description="No autenticado."),
            404: OpenApiResponse(description="Transacción no encontrada."),
        },
    ),
    delete=extend_schema(
        summary="Eliminar una transacción",
        description=(
            "Elimina la transacción y revierte el impacto en los balances de "
            "las cuentas afectadas. Es hard delete — la fila se elimina."
        ),
        tags=[_TAG],
        responses={
            204: OpenApiResponse(description="Transacción eliminada."),
            401: OpenApiResponse(description="No autenticado."),
            404: OpenApiResponse(description="Transacción no encontrada."),
        },
    ),
)
