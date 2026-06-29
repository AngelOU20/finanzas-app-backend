from django.http import Http404
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Account
from .schemas import account_detail_schema, accounts_list_create_schema
from .serializers import (
    AccountCreateSerializer,
    AccountResponseSerializer,
    AccountUpdateSerializer,
)
from .services import (
    archive_account,
    create_account,
    list_user_accounts,
    update_account,
)
from .types import AccountCreateDTO

_TRUTHY = {"true", "1", "yes"}


@accounts_list_create_schema
class AccountListCreateView(APIView):
    """
    Vista para listar y crear cuentas del usuario autenticado.
    `GET` admite los query params `?type=BANK|CASH|CREDIT|SAVINGS` para filtrar
    por tipo y `?include_archived=true` para incluir cuentas archivadas
    (por defecto se excluyen).
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        type_filter = request.query_params.get("type") or None
        if type_filter and type_filter not in {c.value for c in Account.Type}:
            return Response(
                {
                    "type": f"Valor inválido. Use uno de: {[c.value for c in Account.Type]}."
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        include_archived = (
            request.query_params.get("include_archived", "").lower() in _TRUTHY
        )

        qs = list_user_accounts(
            request.user, type=type_filter, include_archived=include_archived
        )
        return Response(AccountResponseSerializer(qs, many=True).data)

    def post(self, request):
        serializer = AccountCreateSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        account = create_account(
            user=request.user,
            data=AccountCreateDTO(**serializer.validated_data),
        )
        return Response(
            AccountResponseSerializer(account).data,
            status=status.HTTP_201_CREATED,
        )


@account_detail_schema
class AccountDetailView(APIView):
    """Vista para retrieve / update / archive (soft-delete) de una cuenta."""

    permission_classes = [IsAuthenticated]

    def _get_object(self, request, pk: int) -> Account:
        try:
            return Account.objects.get(pk=pk, user=request.user)
        except Account.DoesNotExist as exc:
            raise Http404("Cuenta no encontrada.") from exc

    def get(self, request, pk):
        account = self._get_object(request, pk)
        return Response(AccountResponseSerializer(account).data)

    def patch(self, request, pk):
        account = self._get_object(request, pk)
        serializer = AccountUpdateSerializer(
            instance=account,
            data=request.data,
            partial=True,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        update_account(account, **serializer.validated_data)
        return Response(AccountResponseSerializer(account).data)

    def delete(self, request, pk):
        """Soft-delete: archiva la cuenta (no la borra de la BD)."""
        account = self._get_object(request, pk)
        archive_account(account)
        return Response(status=status.HTTP_204_NO_CONTENT)
