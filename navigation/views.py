from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .schemas import menu_schema
from .services import build_menu_for


@menu_schema
class MenuView(APIView):
    """
    Vista que devuelve el menú de navegación del usuario autenticado,
    filtrado server-side por su rol. El frontend consume este endpoint
    para hidratar el sidebar dinámicamente.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        menu = build_menu_for(request.user)
        return Response(menu)
