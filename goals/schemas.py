from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiParameter,
    OpenApiResponse,
    OpenApiTypes,
    extend_schema,
    extend_schema_view,
)

from .serializers import (
    GoalContributionCreateSerializer,
    GoalContributionResponseSerializer,
    GoalCreateSerializer,
    GoalResponseSerializer,
    GoalUpdateSerializer,
)

_TAG = "Objetivos"

_INCLUDE_ARCHIVED_PARAM = OpenApiParameter(
    name="include_archived",
    type=OpenApiTypes.BOOL,
    location=OpenApiParameter.QUERY,
    required=False,
    description="Si es `true`, incluye también los objetivos archivados.",
)


_GOAL_EXAMPLE = OpenApiExample(
    name="Objetivo en curso",
    value={
        "id": 1,
        "name": "Vacaciones a Cancún",
        "description": "Una semana para diciembre 2026.",
        "target_amount": "5000.00",
        "currency": "USD",
        "current_amount": "3100.00",
        "target_date": "2026-12-01",
        "icon": "plane",
        "color": "#1890FF",
        "linked_account": {
            "id": 2,
            "name": "USD Wallet",
            "type": "SAVINGS",
            "currency": "USD",
            "icon": "piggy-bank",
            "color": "#52C41A",
        },
        "is_archived": False,
        "is_completed": False,
        "remaining": "1900.00",
        "percent_completed": "62.00",
        "months_remaining": "7.00",
        "monthly_pace_needed": "271.43",
        "on_track": True,
        "created_at": "2026-04-01T10:00:00Z",
        "updated_at": "2026-05-16T11:00:00Z",
    },
    response_only=True,
)


goals_list_create_schema = extend_schema_view(
    get=extend_schema(
        summary="Listar objetivos del usuario",
        description=(
            "Devuelve los objetivos del usuario autenticado con campos "
            "calculados (`percent_completed`, `remaining`, `months_remaining`, "
            "`monthly_pace_needed`, `on_track`, `is_completed`). Por default "
            "excluye los archivados — pasá `include_archived=true` para verlos."
        ),
        tags=[_TAG],
        parameters=[_INCLUDE_ARCHIVED_PARAM],
        responses={
            200: GoalResponseSerializer(many=True),
            401: OpenApiResponse(description="No autenticado."),
        },
    ),
    post=extend_schema(
        summary="Crear un objetivo",
        description=(
            "Crea un objetivo de ahorro. `current_amount` se inicializa en 0 "
            "y solo cambia al agregar/borrar aportes. `linked_account` es "
            "**solo visual** — vincular una cuenta NO sincroniza saldos."
        ),
        tags=[_TAG],
        request=GoalCreateSerializer,
        responses={
            201: GoalResponseSerializer,
            400: OpenApiResponse(
                description="Error de validación.",
                response={"type": "object"},
                examples=[
                    OpenApiExample(
                        name="Monto objetivo no positivo",
                        value={"target_amount": ["El monto objetivo debe ser positivo."]},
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
                name="Crear objetivo con fecha",
                value={
                    "name": "Vacaciones a Cancún",
                    "description": "Una semana para diciembre 2026.",
                    "target_amount": "5000.00",
                    "currency": "USD",
                    "target_date": "2026-12-01",
                    "icon": "plane",
                    "color": "#1890FF",
                    "linked_account": 2,
                },
                request_only=True,
            ),
            _GOAL_EXAMPLE,
        ],
    ),
)


goal_detail_schema = extend_schema_view(
    get=extend_schema(
        summary="Obtener un objetivo",
        tags=[_TAG],
        responses={
            200: GoalResponseSerializer,
            401: OpenApiResponse(description="No autenticado."),
            404: OpenApiResponse(description="Objetivo no encontrado."),
        },
    ),
    patch=extend_schema(
        summary="Actualizar un objetivo",
        description=(
            "Actualiza campos del objetivo. `current_amount` NO se acepta "
            "(cambia solo vía aportes). Para archivar: `PATCH "
            "{\"is_archived\": true}` o usá `DELETE` (mismo efecto)."
        ),
        tags=[_TAG],
        request=GoalUpdateSerializer,
        responses={
            200: GoalResponseSerializer,
            400: OpenApiResponse(description="Error de validación."),
            401: OpenApiResponse(description="No autenticado."),
            404: OpenApiResponse(description="Objetivo no encontrado."),
        },
    ),
    delete=extend_schema(
        summary="Archivar (soft-delete) un objetivo",
        description=(
            "Marca el objetivo como `is_archived=True`. Los aportes se "
            "preservan. Para desarchivar: `PATCH {\"is_archived\": false}`."
        ),
        tags=[_TAG],
        responses={
            204: OpenApiResponse(description="Objetivo archivado."),
            401: OpenApiResponse(description="No autenticado."),
            404: OpenApiResponse(description="Objetivo no encontrado."),
        },
    ),
)


contributions_list_create_schema = extend_schema_view(
    get=extend_schema(
        summary="Listar aportes de un objetivo",
        description="Historial completo, ordenado del más reciente al más viejo.",
        tags=[_TAG],
        responses={
            200: GoalContributionResponseSerializer(many=True),
            401: OpenApiResponse(description="No autenticado."),
            404: OpenApiResponse(description="Objetivo no encontrado."),
        },
    ),
    post=extend_schema(
        summary="Agregar un aporte a un objetivo",
        description=(
            "Agrega un aporte y suma su `amount` al `current_amount` del "
            "objetivo atómicamente (`select_for_update` para evitar races)."
        ),
        tags=[_TAG],
        request=GoalContributionCreateSerializer,
        responses={
            201: GoalContributionResponseSerializer,
            400: OpenApiResponse(description="Error de validación (ej. monto no positivo)."),
            401: OpenApiResponse(description="No autenticado."),
            404: OpenApiResponse(description="Objetivo no encontrado."),
        },
        examples=[
            OpenApiExample(
                name="Aporte simple",
                value={
                    "amount": "200.00",
                    "date": "2026-05-16",
                    "note": "Bono de mayo",
                },
                request_only=True,
            ),
        ],
    ),
)


contribution_detail_schema = extend_schema_view(
    delete=extend_schema(
        summary="Eliminar un aporte",
        description=(
            "Borra el aporte y resta su `amount` del `current_amount` del "
            "objetivo. Hard delete — el aporte desaparece del historial."
        ),
        tags=[_TAG],
        responses={
            204: OpenApiResponse(description="Aporte eliminado."),
            401: OpenApiResponse(description="No autenticado."),
            404: OpenApiResponse(description="Aporte no encontrado."),
        },
    ),
)
