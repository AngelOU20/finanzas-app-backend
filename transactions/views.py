import re
from datetime import date as date_cls
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Optional

from django.http import Http404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Transaction
from .schemas import transaction_detail_schema, transactions_list_create_schema
from .serializers import (
    TransactionCreateSerializer,
    TransactionResponseSerializer,
    TransactionUpdateSerializer,
)
from .services import (
    create_transaction,
    delete_transaction,
    list_user_transactions,
    update_transaction,
)
from .types import TransactionCreateDTO

_VALID_KINDS = {c.value for c in Transaction.Kind}
_MONTH_PATTERN = re.compile(r"^\d{4}-\d{2}$")
_YEAR_PATTERN = re.compile(r"^\d{4}$")
_TRUTHY = {"true", "1", "yes"}


def _parse_int(value: str, field: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise _BadFilter({field: f"Debe ser un entero válido."}) from exc


def _parse_date(value: str, field: str) -> date_cls:
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError) as exc:
        raise _BadFilter({field: "Debe ser una fecha en formato YYYY-MM-DD."}) from exc


def _parse_decimal(value: str, field: str) -> Decimal:
    try:
        return Decimal(value)
    except (TypeError, InvalidOperation) as exc:
        raise _BadFilter({field: "Debe ser un número decimal válido."}) from exc


class _BadFilter(Exception):
    """Filtro inválido; la view lo transforma en 400."""

    def __init__(self, payload: dict):
        super().__init__(str(payload))
        self.payload = payload


def _parse_filters(params) -> dict:
    """
    Convierte los query params en kwargs tipados para `list_user_transactions`.
    Lanza `_BadFilter` con el payload de error si alguno es inválido.
    """
    out: dict = {}

    kind = params.get("kind") or None
    if kind:
        if kind not in _VALID_KINDS:
            raise _BadFilter(
                {"kind": f"Valor inválido. Use uno de: {sorted(_VALID_KINDS)}."}
            )
        out["kind"] = kind

    category = params.get("category") or None
    if category is not None:
        out["category_id"] = _parse_int(category, "category")

    account = params.get("account") or None
    if account is not None:
        out["account_id"] = _parse_int(account, "account")

    month = params.get("month") or None
    if month is not None:
        if not _MONTH_PATTERN.match(month):
            raise _BadFilter({"month": "Debe tener formato YYYY-MM (ej. '2026-05')."})
        out["month"] = month

    year = params.get("year") or None
    if year is not None:
        if not _YEAR_PATTERN.match(year):
            raise _BadFilter({"year": "Debe tener formato YYYY (ej. '2026')."})
        out["year"] = year

    date_from = params.get("date_from") or None
    if date_from is not None:
        out["date_from"] = _parse_date(date_from, "date_from")

    date_to = params.get("date_to") or None
    if date_to is not None:
        out["date_to"] = _parse_date(date_to, "date_to")

    amount_min = params.get("amount_min") or None
    if amount_min is not None:
        out["amount_min"] = _parse_decimal(amount_min, "amount_min")

    amount_max = params.get("amount_max") or None
    if amount_max is not None:
        out["amount_max"] = _parse_decimal(amount_max, "amount_max")

    tag = params.get("tag") or None
    if tag is not None:
        out["tag"] = tag

    search = params.get("search") or None
    if search is not None:
        out["search"] = search

    # Flag visual: por default oculta las tx con is_hidden=True
    include_hidden_raw = params.get("include_hidden")
    if include_hidden_raw is not None:
        out["include_hidden"] = include_hidden_raw.lower() in _TRUTHY

    return out


def _dto_from_validated(data: dict) -> TransactionCreateDTO:
    """Construye el DTO de creación a partir del `validated_data` del serializer."""
    return TransactionCreateDTO(
        account=data["account"],
        kind=data["kind"],
        amount=data["amount"],
        date=data["date"],
        to_account=data.get("to_account"),
        category=data.get("category"),
        description=data.get("description", ""),
        tags=data.get("tags", []),
        is_hidden=data.get("is_hidden", False),
    )


@transactions_list_create_schema
class TransactionListCreateView(APIView):
    """
    Vista para listar y crear transacciones del usuario autenticado.

    Filtros disponibles vía query params (todos opcionales):
      - `kind`: INCOME | EXPENSE | TRANSFER
      - `category`: id de una categoría
      - `account`: id de cuenta (matchea cuenta origen o destino)
      - `month`: YYYY-MM (atajo para filtrar por mes)
      - `year`: YYYY
      - `date_from`, `date_to`: YYYY-MM-DD
      - `amount_min`, `amount_max`: decimales
      - `tag`: nombre exacto de tag
      - `search`: substring sobre `description`
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            filters = _parse_filters(request.query_params)
        except _BadFilter as err:
            return Response(err.payload, status=status.HTTP_400_BAD_REQUEST)

        qs = list_user_transactions(request.user, **filters)
        return Response(TransactionResponseSerializer(qs, many=True).data)

    def post(self, request):
        serializer = TransactionCreateSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        tx = create_transaction(
            user=request.user, data=_dto_from_validated(serializer.validated_data)
        )
        return Response(
            TransactionResponseSerializer(tx).data,
            status=status.HTTP_201_CREATED,
        )


@transaction_detail_schema
class TransactionDetailView(APIView):
    """Vista para retrieve / update / delete de una transacción del usuario."""

    permission_classes = [IsAuthenticated]

    def _get_object(self, request, pk: int) -> Transaction:
        try:
            return Transaction.objects.select_related(
                "account", "to_account", "category"
            ).get(pk=pk, user=request.user)
        except Transaction.DoesNotExist as exc:
            raise Http404("Transacción no encontrada.") from exc

    def get(self, request, pk):
        tx = self._get_object(request, pk)
        return Response(TransactionResponseSerializer(tx).data)

    def patch(self, request, pk):
        tx = self._get_object(request, pk)
        serializer = TransactionUpdateSerializer(
            instance=tx,
            data=request.data,
            partial=True,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        update_transaction(tx, **serializer.validated_data)
        # Re-fetch para garantizar que las FK related estén actualizadas en la response
        tx = self._get_object(request, pk)
        return Response(TransactionResponseSerializer(tx).data)

    def delete(self, request, pk):
        tx = self._get_object(request, pk)
        delete_transaction(tx)
        return Response(status=status.HTTP_204_NO_CONTENT)
