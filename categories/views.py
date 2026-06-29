from django.http import Http404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Category
from .schemas import categories_list_create_schema, category_detail_schema
from .serializers import (
    CategoryCreateSerializer,
    CategoryResponseSerializer,
    CategoryUpdateSerializer,
)
from .services import (
    create_category,
    delete_category,
    list_user_categories,
    update_category,
)
from .types import CategoryCreateDTO


@categories_list_create_schema
class CategoryListCreateView(APIView):
    """
    Vista para listar y crear categorías del usuario autenticado.
    `GET` admite el query param `?kind=INCOME|EXPENSE` para filtrar.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        kind = request.query_params.get("kind") or None
        if kind and kind not in {c.value for c in Category.Kind}:
            return Response(
                {"kind": f"Valor inválido. Use uno de: {[c.value for c in Category.Kind]}."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        qs = list_user_categories(request.user, kind=kind)
        return Response(CategoryResponseSerializer(qs, many=True).data)

    def post(self, request):
        serializer = CategoryCreateSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        category = create_category(
            user=request.user,
            data=CategoryCreateDTO(**serializer.validated_data),
        )
        return Response(
            CategoryResponseSerializer(category).data,
            status=status.HTTP_201_CREATED,
        )


@category_detail_schema
class CategoryDetailView(APIView):
    """Vista para retrieve / update / delete sobre una categoría del usuario."""

    permission_classes = [IsAuthenticated]

    def _get_object(self, request, pk: int) -> Category:
        try:
            return Category.objects.get(pk=pk, user=request.user)
        except Category.DoesNotExist as exc:
            raise Http404("Categoría no encontrada.") from exc

    def get(self, request, pk):
        category = self._get_object(request, pk)
        return Response(CategoryResponseSerializer(category).data)

    def patch(self, request, pk):
        category = self._get_object(request, pk)
        serializer = CategoryUpdateSerializer(
            instance=category,
            data=request.data,
            partial=True,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        update_category(category, **serializer.validated_data)
        return Response(CategoryResponseSerializer(category).data)

    def delete(self, request, pk):
        category = self._get_object(request, pk)
        delete_category(category)
        return Response(status=status.HTTP_204_NO_CONTENT)
