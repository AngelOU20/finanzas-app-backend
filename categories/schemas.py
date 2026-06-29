from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiParameter,
    OpenApiResponse,
    OpenApiTypes,
    extend_schema,
    extend_schema_view,
)

from .models import Category
from .serializers import (
    CategoryCreateSerializer,
    CategoryResponseSerializer,
    CategoryUpdateSerializer,
)

_TAG = "Categorías"

_KIND_PARAM = OpenApiParameter(
    name="kind",
    type=OpenApiTypes.STR,
    location=OpenApiParameter.QUERY,
    required=False,
    enum=[c.value for c in Category.Kind],
    description="Filtra por tipo de categoría (INCOME o EXPENSE).",
)

_CATEGORY_EXAMPLE = OpenApiExample(
    name="Categoría de gasto",
    value={
        "id": 1,
        "name": "Comida",
        "kind": "EXPENSE",
        "icon": "cart",
        "color": "#FF6B6B",
        "created_at": "2026-05-11T10:00:00Z",
        "updated_at": "2026-05-11T10:00:00Z",
    },
    response_only=True,
)


categories_list_create_schema = extend_schema_view(
    get=extend_schema(
        summary="Listar categorías del usuario",
        description=(
            "Devuelve las categorías del usuario autenticado. Opcionalmente "
            "permite filtrar por `kind`."
        ),
        tags=[_TAG],
        parameters=[_KIND_PARAM],
        responses={
            200: CategoryResponseSerializer(many=True),
            401: OpenApiResponse(description="No autenticado."),
        },
    ),
    post=extend_schema(
        summary="Crear una categoría",
        description=(
            "Crea una categoría para el usuario autenticado. La combinación "
            "(name, kind) debe ser única dentro del set del usuario."
        ),
        tags=[_TAG],
        request=CategoryCreateSerializer,
        responses={
            201: CategoryResponseSerializer,
            400: OpenApiResponse(
                description="Error de validación.",
                response={"type": "object"},
                examples=[
                    OpenApiExample(
                        name="Nombre + tipo duplicados",
                        value={
                            "name": ["Ya tenés una categoría con ese nombre y tipo."]
                        },
                    ),
                    OpenApiExample(
                        name="Color inválido",
                        value={
                            "color": [
                                "Color inválido. Debe ser hex en formato #RRGGBB (ej. '#FF6B6B')."
                            ]
                        },
                    ),
                ],
            ),
            401: OpenApiResponse(description="No autenticado."),
        },
        examples=[
            OpenApiExample(
                name="Crear categoría de gasto",
                value={
                    "name": "Café",
                    "kind": "EXPENSE",
                    "icon": "cup",
                    "color": "#8B4513",
                },
                request_only=True,
            ),
            _CATEGORY_EXAMPLE,
        ],
    ),
)


category_detail_schema = extend_schema_view(
    get=extend_schema(
        summary="Obtener una categoría",
        tags=[_TAG],
        responses={
            200: CategoryResponseSerializer,
            401: OpenApiResponse(description="No autenticado."),
            404: OpenApiResponse(description="Categoría no encontrada."),
        },
    ),
    patch=extend_schema(
        summary="Actualizar una categoría",
        description=(
            "Actualiza campos de una categoría del usuario. Todos los campos "
            "son opcionales; se revalida la unicidad si cambia `name` o `kind`."
        ),
        tags=[_TAG],
        request=CategoryUpdateSerializer,
        responses={
            200: CategoryResponseSerializer,
            400: OpenApiResponse(description="Error de validación."),
            401: OpenApiResponse(description="No autenticado."),
            404: OpenApiResponse(description="Categoría no encontrada."),
        },
    ),
    delete=extend_schema(
        summary="Eliminar una categoría",
        tags=[_TAG],
        responses={
            204: OpenApiResponse(description="Categoría eliminada."),
            401: OpenApiResponse(description="No autenticado."),
            404: OpenApiResponse(description="Categoría no encontrada."),
        },
    ),
)
