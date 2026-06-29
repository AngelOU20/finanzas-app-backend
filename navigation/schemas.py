from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)

from .serializers import MenuSectionSerializer

# ESQUEMA DE /menu/
menu_schema = extend_schema_view(
    get=extend_schema(
        summary="Obtener el menú de navegación del usuario",
        description=(
            "Devuelve un arreglo de secciones del sidebar, filtrado server-side "
            "por el rol del usuario autenticado. Los iconos son keys lógicas "
            "(ej. 'wallet') que el frontend resuelve vía su `ICON_REGISTRY`. "
            "Los campos opcionales (`caption`, `info`, `disabled`, `children`) "
            "se omiten cuando están vacíos."
        ),
        tags=["Navegación"],
        responses={
            200: MenuSectionSerializer(many=True),
            401: OpenApiResponse(
                description="Token de acceso inválido, expirado o ausente."
            ),
        },
        examples=[
            OpenApiExample(
                name="Menú típico para rol USER",
                value=[
                    {
                        "subheader": "General",
                        "items": [
                            {"title": "Inicio", "path": "/", "icon": "home"},
                            {
                                "title": "Mi perfil",
                                "path": "/profile",
                                "icon": "user",
                            },
                        ],
                    },
                    {
                        "subheader": "Finanzas",
                        "items": [
                            {
                                "title": "Cuentas",
                                "path": "/cuentas",
                                "icon": "wallet",
                            },
                            {
                                "title": "Transacciones",
                                "path": "/transacciones",
                                "icon": "money-bag",
                                "children": [
                                    {
                                        "title": "Listado",
                                        "path": "/transacciones",
                                    },
                                    {
                                        "title": "Nueva",
                                        "path": "/transacciones/nueva",
                                    },
                                ],
                            },
                        ],
                    },
                ],
                response_only=True,
            )
        ],
    ),
)
