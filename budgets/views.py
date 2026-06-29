import re

from django.http import Http404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from transactions.serializers import TransactionResponseSerializer

from .models import Budget
from .schemas import (
    budget_detail_schema,
    budget_transactions_schema,
    budgets_list_create_schema,
)
from .serializers import (
    BudgetCreateSerializer,
    BudgetResponseSerializer,
    BudgetUpdateSerializer,
)
from .services import (
    create_budget,
    delete_budget,
    list_budget_transactions,
    list_user_budgets,
    parse_month,
    update_budget,
)
from .types import BudgetCreateDTO

_MONTH_PATTERN = re.compile(r"^\d{4}-\d{2}$")

_TRUTHY = {"true", "1", "yes"}


def _validate_month_param(value):
    """Devuelve el string del mes si es válido, o lanza 400."""
    if value is None:
        return None
    if not _MONTH_PATTERN.match(value):
        return Response(
            {"month": "Debe tener formato YYYY-MM (ej. '2026-05')."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return value


def _build_context(request, *, month: str | None):
    """Context para el response serializer, incluyendo el mes a calcular."""
    return {"request": request, "month": month}


@budgets_list_create_schema
class BudgetListCreateView(APIView):
    """
    Vista para listar y crear presupuestos del usuario autenticado.
    `GET` admite `?month=YYYY-MM` (default: mes actual) y `?only_active=true`.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        month = request.query_params.get("month")
        if month and not _MONTH_PATTERN.match(month):
            return Response(
                {"month": "Debe tener formato YYYY-MM (ej. '2026-05')."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        only_active = (
            request.query_params.get("only_active", "").lower() in _TRUTHY
        )

        qs = list_user_budgets(request.user, only_active=only_active)
        serializer = BudgetResponseSerializer(
            qs, many=True, context=_build_context(request, month=month)
        )
        return Response(serializer.data)

    def post(self, request):
        serializer = BudgetCreateSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        budget = create_budget(
            user=request.user,
            data=BudgetCreateDTO(**serializer.validated_data),
        )
        # Para la response del create, calculamos el mes actual
        return Response(
            BudgetResponseSerializer(
                budget, context=_build_context(request, month=None)
            ).data,
            status=status.HTTP_201_CREATED,
        )


@budget_detail_schema
class BudgetDetailView(APIView):
    """Vista para retrieve / update / delete de un presupuesto del usuario."""

    permission_classes = [IsAuthenticated]

    def _get_object(self, request, pk: int) -> Budget:
        try:
            return Budget.objects.select_related("category").get(
                pk=pk, user=request.user
            )
        except Budget.DoesNotExist as exc:
            raise Http404("Presupuesto no encontrado.") from exc

    def get(self, request, pk):
        month = request.query_params.get("month")
        if month and not _MONTH_PATTERN.match(month):
            return Response(
                {"month": "Debe tener formato YYYY-MM (ej. '2026-05')."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        budget = self._get_object(request, pk)
        return Response(
            BudgetResponseSerializer(
                budget, context=_build_context(request, month=month)
            ).data
        )

    def patch(self, request, pk):
        budget = self._get_object(request, pk)
        serializer = BudgetUpdateSerializer(
            instance=budget,
            data=request.data,
            partial=True,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        update_budget(budget, **serializer.validated_data)
        return Response(
            BudgetResponseSerializer(
                budget, context=_build_context(request, month=None)
            ).data
        )

    def delete(self, request, pk):
        budget = self._get_object(request, pk)
        delete_budget(budget)
        return Response(status=status.HTTP_204_NO_CONTENT)


@budget_transactions_schema
class BudgetTransactionsView(APIView):
    """
    Devuelve las transacciones que consumen este presupuesto en el mes solicitado
    (default: mes actual). Reusa el `TransactionResponseSerializer` para que el
    shape coincida con el resto del API.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        month = request.query_params.get("month")
        if month and not _MONTH_PATTERN.match(month):
            return Response(
                {"month": "Debe tener formato YYYY-MM (ej. '2026-05')."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            budget = Budget.objects.get(pk=pk, user=request.user)
        except Budget.DoesNotExist as exc:
            raise Http404("Presupuesto no encontrado.") from exc

        year, month_num = parse_month(month)
        qs = list_budget_transactions(budget, year=year, month=month_num)
        return Response(TransactionResponseSerializer(qs, many=True).data)
