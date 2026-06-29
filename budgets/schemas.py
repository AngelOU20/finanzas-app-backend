from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiParameter,
    OpenApiResponse,
    OpenApiTypes,
    extend_schema,
    extend_schema_view,
)

from transactions.serializers import TransactionResponseSerializer

from .serializers import (
    BudgetCreateSerializer,
    BudgetResponseSerializer,
    BudgetUpdateSerializer,
)

_TAG = "Presupuestos"

_MONTH_PARAM = OpenApiParameter(
    name="month",
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    required=False,
    description="Mes a calcular en formato YYYY-MM (default: mes actual).",
)
_ONLY_ACTIVE_PARAM = OpenApiParameter(
    name="only_active",
    type=OpenApiTypes.BOOL,
    location=OpenApiParameter.QUERY,
    required=False,
    description="Si es `true`, devuelve solo los presupuestos activos (no pausados).",
)

_BUDGET_EXAMPLE = OpenApiExample(
    name="Presupuesto en curso",
    value={
        "id": 1,
        "category": {
            "id": 4,
            "name": "Comida",
            "kind": "EXPENSE",
            "icon": "cart",
            "color": "#FF6B6B",
        },
        "amount": "500.00",
        "currency": "ARS",
        "period_type": "MONTHLY",
        "warning_threshold": 80,
        "is_active": True,
        "period_month": "2026-05",
        "consumed": "340.00",
        "remaining": "160.00",
        "percent_used": "68.00",
        "status": "ON_TRACK",
        "created_at": "2026-05-01T10:00:00Z",
        "updated_at": "2026-05-01T10:00:00Z",
    },
    response_only=True,
)


budgets_list_create_schema = extend_schema_view(
    get=extend_schema(
        summary="Listar presupuestos del usuario",
        description=(
            "Devuelve los presupuestos del usuario autenticado con campos "
            "calculados (`consumed`, `remaining`, `percent_used`, `status`) "
            "para el mes solicitado (default: mes actual). Los presupuestos "
            "pausados (`is_active=false`) se incluyen salvo que se pase "
            "`only_active=true`."
        ),
        tags=[_TAG],
        parameters=[_MONTH_PARAM, _ONLY_ACTIVE_PARAM],
        responses={
            200: BudgetResponseSerializer(many=True),
            400: OpenApiResponse(description="Mes con formato inválido."),
            401: OpenApiResponse(description="No autenticado."),
        },
    ),
    post=extend_schema(
        summary="Crear un presupuesto",
        description=(
            "Crea un presupuesto para el usuario. Solo se aceptan categorías "
            "del tipo EXPENSE. La combinación `(user, category, period_type)` "
            "debe ser única — un usuario solo puede tener un presupuesto por "
            "categoría y período."
        ),
        tags=[_TAG],
        request=BudgetCreateSerializer,
        responses={
            201: BudgetResponseSerializer,
            400: OpenApiResponse(
                description="Error de validación.",
                response={"type": "object"},
                examples=[
                    OpenApiExample(
                        name="Categoría duplicada",
                        value={
                            "category": [
                                "Ya tenés un presupuesto activo para esta categoría y período. Editá el existente o cambiá el período."
                            ]
                        },
                    ),
                    OpenApiExample(
                        name="Categoría de tipo income",
                        value={
                            "category": [
                                "Solo se pueden presupuestar categorías de tipo EXPENSE (gasto)."
                            ]
                        },
                    ),
                    OpenApiExample(
                        name="Moneda inválida",
                        value={
                            "currency": [
                                "La moneda debe ser un código ISO 4217 de 3 letras en mayúsculas (ej. 'USD', 'ARS', 'PEN')."
                            ]
                        },
                    ),
                ],
            ),
            401: OpenApiResponse(description="No autenticado."),
        },
        examples=[
            OpenApiExample(
                name="Crear presupuesto mensual",
                value={
                    "category": 4,
                    "amount": "500.00",
                    "currency": "ARS",
                    "warning_threshold": 80,
                },
                request_only=True,
            ),
            _BUDGET_EXAMPLE,
        ],
    ),
)


budget_detail_schema = extend_schema_view(
    get=extend_schema(
        summary="Obtener un presupuesto",
        description="Igual que la lista, soporta `?month=` para calcular el consumo en otro mes.",
        tags=[_TAG],
        parameters=[_MONTH_PARAM],
        responses={
            200: BudgetResponseSerializer,
            401: OpenApiResponse(description="No autenticado."),
            404: OpenApiResponse(description="Presupuesto no encontrado."),
        },
    ),
    patch=extend_schema(
        summary="Actualizar un presupuesto",
        description=(
            "Actualiza un presupuesto. Todos los campos son opcionales. "
            "Si cambia `category` o `period_type`, se revalida unicidad. "
            "Para pausar/reactivar: `PATCH {\"is_active\": false}`."
        ),
        tags=[_TAG],
        request=BudgetUpdateSerializer,
        responses={
            200: BudgetResponseSerializer,
            400: OpenApiResponse(description="Error de validación."),
            401: OpenApiResponse(description="No autenticado."),
            404: OpenApiResponse(description="Presupuesto no encontrado."),
        },
    ),
    delete=extend_schema(
        summary="Eliminar un presupuesto",
        description="Hard delete — el presupuesto es configuración, no historial.",
        tags=[_TAG],
        responses={
            204: OpenApiResponse(description="Presupuesto eliminado."),
            401: OpenApiResponse(description="No autenticado."),
            404: OpenApiResponse(description="Presupuesto no encontrado."),
        },
    ),
)


budget_transactions_schema = extend_schema_view(
    get=extend_schema(
        summary="Listar transacciones que consumen un presupuesto",
        description=(
            "Devuelve las transacciones EXPENSE de la categoría del "
            "presupuesto, en la misma moneda, durante el mes solicitado "
            "(default: mes actual). Útil para la página de detalle del "
            "presupuesto: mostrar exactamente qué tx están sumando al consumo."
        ),
        tags=[_TAG],
        parameters=[_MONTH_PARAM],
        responses={
            200: TransactionResponseSerializer(many=True),
            400: OpenApiResponse(description="Mes con formato inválido."),
            401: OpenApiResponse(description="No autenticado."),
            404: OpenApiResponse(description="Presupuesto no encontrado."),
        },
    ),
)
