from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiParameter,
    OpenApiResponse,
    OpenApiTypes,
    extend_schema,
    extend_schema_view,
)

from .models import Account
from .serializers import (
    AccountCreateSerializer,
    AccountResponseSerializer,
    AccountUpdateSerializer,
)

_TAG = "Cuentas"

_TYPE_PARAM = OpenApiParameter(
    name="type",
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    required=False,
    enum=[c.value for c in Account.Type],
    description="Filtra por tipo de cuenta.",
)

_INCLUDE_ARCHIVED_PARAM = OpenApiParameter(
    name="include_archived",
    type=OpenApiTypes.BOOL,
    location=OpenApiParameter.QUERY,
    required=False,
    description="Si es `true`, incluye también las cuentas archivadas.",
)

_ACCOUNT_EXAMPLE = OpenApiExample(
    name="Cuenta bancaria en ARS",
    value={
        "id": 1,
        "name": "Cuenta sueldo",
        "type": "BANK",
        "currency": "ARS",
        "initial_balance": "1500000.00",
        "current_balance": "1500000.00",
        "credit_limit": None,
        "available_credit": None,
        "statement_day": None,
        "payment_due_day": None,
        "icon": "wallet",
        "color": "#52C41A",
        "is_archived": False,
        "created_at": "2026-05-16T10:00:00Z",
        "updated_at": "2026-05-16T10:00:00Z",
    },
    response_only=True,
)


accounts_list_create_schema = extend_schema_view(
    get=extend_schema(
        summary="Listar cuentas del usuario",
        description=(
            "Devuelve las cuentas del usuario autenticado. Por defecto excluye "
            "las archivadas; pasá `include_archived=true` para verlas. "
            "Opcionalmente filtra por `type`."
        ),
        tags=[_TAG],
        parameters=[_TYPE_PARAM, _INCLUDE_ARCHIVED_PARAM],
        responses={
            200: AccountResponseSerializer(many=True),
            401: OpenApiResponse(description="No autenticado."),
        },
    ),
    post=extend_schema(
        summary="Crear una cuenta",
        description=(
            "Crea una cuenta para el usuario. `current_balance` se inicializa "
            "automáticamente con el valor de `initial_balance` — el cliente "
            "no puede setearlo directamente. La combinación `(user, name)` debe "
            "ser única. Para `type=CREDIT`, `current_balance` representa deuda "
            "actual y se deben enviar `credit_limit`, `statement_day` y "
            "`payment_due_day`."
        ),
        tags=[_TAG],
        request=AccountCreateSerializer,
        responses={
            201: AccountResponseSerializer,
            400: OpenApiResponse(
                description="Error de validación.",
                response={"type": "object"},
                examples=[
                    OpenApiExample(
                        name="Nombre duplicado",
                        value={"name": ["Ya tenés una cuenta con ese nombre."]},
                    ),
                    OpenApiExample(
                        name="Moneda inválida",
                        value={
                            "currency": [
                                "La moneda debe ser un código ISO 4217 de 3 letras en mayúsculas (ej. 'USD', 'ARS', 'PEN')."
                            ]
                        },
                    ),
                    OpenApiExample(
                        name="Color inválido",
                        value={
                            "color": [
                                "Color inválido. Debe ser hex en formato #RRGGBB (ej. '#52C41A')."
                            ]
                        },
                    ),
                ],
            ),
            401: OpenApiResponse(description="No autenticado."),
        },
        examples=[
            OpenApiExample(
                name="Crear cuenta bancaria",
                value={
                    "name": "Cuenta sueldo",
                    "type": "BANK",
                    "currency": "ARS",
                    "initial_balance": "1500000.00",
                    "icon": "wallet",
                    "color": "#52C41A",
                },
                request_only=True,
            ),
            OpenApiExample(
                name="Crear tarjeta de crédito",
                value={
                    "name": "Visa Banco",
                    "type": "CREDIT",
                    "currency": "PEN",
                    "initial_balance": "0.00",
                    "credit_limit": "5000.00",
                    "statement_day": 20,
                    "payment_due_day": 5,
                    "icon": "credit-card",
                    "color": "#1677FF",
                },
                request_only=True,
            ),
            _ACCOUNT_EXAMPLE,
        ],
    ),
)


account_detail_schema = extend_schema_view(
    get=extend_schema(
        summary="Obtener una cuenta",
        tags=[_TAG],
        responses={
            200: AccountResponseSerializer,
            401: OpenApiResponse(description="No autenticado."),
            404: OpenApiResponse(description="Cuenta no encontrada."),
        },
    ),
    patch=extend_schema(
        summary="Actualizar una cuenta",
        description=(
            "Actualiza campos de una cuenta. Todos los campos son opcionales. "
            "`current_balance` no es editable por el cliente; si cambia "
            "`initial_balance`, `current_balance` se recalcula automáticamente. "
            "En tarjetas de crédito, `initial_balance/current_balance` representan "
            "deuda y `available_credit` se deriva del límite. "
            "Se puede desarchivar pasando `is_archived: false`."
        ),
        tags=[_TAG],
        request=AccountUpdateSerializer,
        responses={
            200: AccountResponseSerializer,
            400: OpenApiResponse(description="Error de validación."),
            401: OpenApiResponse(description="No autenticado."),
            404: OpenApiResponse(description="Cuenta no encontrada."),
        },
    ),
    delete=extend_schema(
        summary="Archivar (soft-delete) una cuenta",
        description=(
            "Soft-delete: marca la cuenta como `is_archived=True`. El registro "
            "se preserva para mantener historia. Para desarchivar usá "
            "`PATCH {\"is_archived\": false}`."
        ),
        tags=[_TAG],
        responses={
            204: OpenApiResponse(description="Cuenta archivada."),
            401: OpenApiResponse(description="No autenticado."),
            404: OpenApiResponse(description="Cuenta no encontrada."),
        },
    ),
)
