from decimal import Decimal

import pytest
from django.urls import reverse_lazy
from rest_framework import status

from accounts.factories import AccountFactory
from accounts.models import Account
from users.factories import UserFactory


@pytest.mark.django_db
class TestAccountListCreate:
    """Tests para GET / POST /api/v0/accounts/."""

    url = reverse_lazy("account_list_create")

    def test_requires_authentication(self, api_client):
        response = api_client.get(self.url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_list_returns_only_own_accounts(self, api_client):
        me = UserFactory()
        other = UserFactory()
        mine = AccountFactory(user=me, name="Mía")
        AccountFactory(user=other, name="Ajena")

        api_client.force_authenticate(user=me)
        response = api_client.get(self.url)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data) == 1
        assert data[0]["id"] == mine.id

    def test_list_excludes_archived_by_default(self, api_client):
        user = UserFactory()
        AccountFactory(user=user, name="Activa", is_archived=False)
        AccountFactory(user=user, name="Archivada", is_archived=True)

        api_client.force_authenticate(user=user)
        response = api_client.get(self.url)

        names = [a["name"] for a in response.json()]
        assert "Activa" in names
        assert "Archivada" not in names

    def test_list_includes_archived_with_query_param(self, api_client):
        user = UserFactory()
        AccountFactory(user=user, name="Activa", is_archived=False)
        AccountFactory(user=user, name="Archivada", is_archived=True)

        api_client.force_authenticate(user=user)
        response = api_client.get(self.url, {"include_archived": "true"})

        names = {a["name"] for a in response.json()}
        assert names == {"Activa", "Archivada"}

    def test_list_filters_by_type(self, api_client):
        user = UserFactory()
        AccountFactory(user=user, name="Banco 1", type=Account.Type.BANK)
        AccountFactory(user=user, name="Efectivo", type=Account.Type.CASH)
        AccountFactory(user=user, name="Tarjeta", type=Account.Type.CREDIT)

        api_client.force_authenticate(user=user)
        response = api_client.get(self.url, {"type": "BANK"})

        assert response.status_code == status.HTTP_200_OK
        assert len(response.json()) == 1
        assert response.json()[0]["type"] == "BANK"

    def test_list_rejects_invalid_type(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        response = api_client.get(self.url, {"type": "INVALID"})

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "type" in response.data

    def test_create_account(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        payload = {
            "name": "Cuenta sueldo",
            "type": "BANK",
            "currency": "ARS",
            "initial_balance": "1500000.00",
            "icon": "wallet",
            "color": "#52C41A",
        }
        response = api_client.post(self.url, payload, format="json")

        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["name"] == "Cuenta sueldo"
        assert response.data["type"] == "BANK"
        assert response.data["currency"] == "ARS"
        # current_balance se inicializa con initial_balance
        assert Decimal(response.data["initial_balance"]) == Decimal("1500000.00")
        assert Decimal(response.data["current_balance"]) == Decimal("1500000.00")
        assert response.data["is_archived"] is False

        created = Account.objects.get(pk=response.data["id"])
        assert created.user == user

    def test_create_credit_card_account(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        response = api_client.post(
            self.url,
            {
                "name": "Visa Banco",
                "type": "CREDIT",
                "currency": "PEN",
                "initial_balance": "250.00",
                "credit_limit": "5000.00",
                "statement_day": 20,
                "payment_due_day": 5,
                "icon": "credit-card",
                "color": "#1677FF",
            },
            format="json",
        )

        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["type"] == "CREDIT"
        assert Decimal(response.data["current_balance"]) == Decimal("250.00")
        assert Decimal(response.data["credit_limit"]) == Decimal("5000.00")
        assert Decimal(response.data["available_credit"]) == Decimal("4750.00")
        assert response.data["statement_day"] == 20
        assert response.data["payment_due_day"] == 5

    def test_create_credit_card_requires_credit_fields(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        response = api_client.post(
            self.url,
            {"name": "Visa", "type": "CREDIT", "currency": "PEN"},
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "credit_limit" in response.data
        assert "statement_day" in response.data
        assert "payment_due_day" in response.data

    def test_create_non_credit_rejects_credit_fields(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        response = api_client.post(
            self.url,
            {
                "name": "Cuenta sueldo",
                "type": "BANK",
                "currency": "PEN",
                "credit_limit": "5000.00",
            },
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "credit_limit" in response.data

    def test_create_credit_card_rejects_debt_over_limit(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        response = api_client.post(
            self.url,
            {
                "name": "Visa",
                "type": "CREDIT",
                "currency": "PEN",
                "initial_balance": "6000.00",
                "credit_limit": "5000.00",
                "statement_day": 20,
                "payment_due_day": 5,
            },
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "initial_balance" in response.data

    def test_create_defaults_initial_balance_to_zero(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        response = api_client.post(
            self.url,
            {"name": "Vacía", "type": "CASH", "currency": "USD"},
            format="json",
        )

        assert response.status_code == status.HTTP_201_CREATED
        assert Decimal(response.data["initial_balance"]) == Decimal("0")
        assert Decimal(response.data["current_balance"]) == Decimal("0")

    def test_create_rejects_duplicate_name(self, api_client):
        user = UserFactory()
        AccountFactory(user=user, name="Cuenta sueldo")
        api_client.force_authenticate(user=user)

        response = api_client.post(
            self.url,
            {"name": "Cuenta sueldo", "type": "BANK", "currency": "ARS"},
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "name" in response.data

    def test_create_allows_same_name_different_users(self, api_client):
        """El UniqueConstraint es por (user, name) — no global."""
        user1 = UserFactory()
        user2 = UserFactory()
        AccountFactory(user=user1, name="Cuenta sueldo")

        api_client.force_authenticate(user=user2)
        response = api_client.post(
            self.url,
            {"name": "Cuenta sueldo", "type": "BANK", "currency": "USD"},
            format="json",
        )

        assert response.status_code == status.HTTP_201_CREATED

    def test_create_rejects_invalid_currency(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        for bad in ["usd", "US", "USDD", "12X"]:
            response = api_client.post(
                self.url,
                {"name": f"Test {bad}", "type": "BANK", "currency": bad},
                format="json",
            )
            assert response.status_code == status.HTTP_400_BAD_REQUEST, (
                f"esperaba 400 para currency={bad!r}"
            )
            assert "currency" in response.data

    def test_create_rejects_invalid_color(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        response = api_client.post(
            self.url,
            {
                "name": "Test",
                "type": "BANK",
                "currency": "USD",
                "color": "rojo",
            },
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "color" in response.data

    def test_create_ignores_client_provided_current_balance(self, api_client):
        """`current_balance` no está en los fields del serializer — se ignora."""
        user = UserFactory()
        api_client.force_authenticate(user=user)

        response = api_client.post(
            self.url,
            {
                "name": "Test",
                "type": "BANK",
                "currency": "USD",
                "initial_balance": "100.00",
                "current_balance": "999999.00",  # intento de truco
            },
            format="json",
        )

        assert response.status_code == status.HTTP_201_CREATED
        # current_balance se setea desde initial_balance, no desde lo que mandó el cliente
        assert Decimal(response.data["current_balance"]) == Decimal("100.00")


@pytest.mark.django_db
class TestAccountDetail:
    """Tests para GET / PATCH / DELETE /api/v0/accounts/<id>/."""

    def url(self, pk: int) -> str:
        return reverse_lazy("account_detail", kwargs={"pk": pk})

    def test_get_returns_own_account(self, api_client):
        user = UserFactory()
        account = AccountFactory(user=user, name="Mía")
        api_client.force_authenticate(user=user)

        response = api_client.get(self.url(account.id))

        assert response.status_code == status.HTTP_200_OK
        assert response.data["name"] == "Mía"

    def test_get_returns_404_for_other_users_account(self, api_client):
        owner = UserFactory()
        intruder = UserFactory()
        account = AccountFactory(user=owner)

        api_client.force_authenticate(user=intruder)
        response = api_client.get(self.url(account.id))

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_patch_updates_simple_fields(self, api_client):
        user = UserFactory()
        account = AccountFactory(
            user=user, name="Viejo nombre", icon="wallet", color="#000000"
        )
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            self.url(account.id),
            {"name": "Nuevo nombre", "color": "#52C41A"},
            format="json",
        )

        assert response.status_code == status.HTTP_200_OK
        account.refresh_from_db()
        assert account.name == "Nuevo nombre"
        assert account.color == "#52C41A"

    def test_patch_initial_balance_recalculates_current_balance(self, api_client):
        """
        Por ahora sin transacciones, cambiar initial_balance debe propagarse
        a current_balance automáticamente.
        """
        user = UserFactory()
        account = AccountFactory(
            user=user,
            initial_balance=Decimal("100.00"),
            current_balance=Decimal("100.00"),
        )
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            self.url(account.id),
            {"initial_balance": "500.00"},
            format="json",
        )

        assert response.status_code == status.HTTP_200_OK
        account.refresh_from_db()
        assert account.initial_balance == Decimal("500.00")
        assert account.current_balance == Decimal("500.00")

    def test_patch_credit_limit_updates_available_credit(self, api_client):
        user = UserFactory()
        account = AccountFactory(
            user=user,
            type=Account.Type.CREDIT,
            initial_balance=Decimal("300.00"),
            current_balance=Decimal("300.00"),
            credit_limit=Decimal("1000.00"),
            statement_day=20,
            payment_due_day=5,
        )
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            self.url(account.id),
            {"credit_limit": "2000.00"},
            format="json",
        )

        assert response.status_code == status.HTTP_200_OK
        account.refresh_from_db()
        assert account.credit_limit == Decimal("2000.00")
        assert Decimal(response.data["available_credit"]) == Decimal("1700.00")

    def test_patch_ignores_client_provided_current_balance(self, api_client):
        """El cliente no puede modificar `current_balance` directamente."""
        user = UserFactory()
        account = AccountFactory(
            user=user,
            initial_balance=Decimal("100.00"),
            current_balance=Decimal("100.00"),
        )
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            self.url(account.id),
            {"current_balance": "999999.00"},
            format="json",
        )

        assert response.status_code == status.HTTP_200_OK
        account.refresh_from_db()
        # No cambia: el campo no está en AccountUpdateSerializer
        assert account.current_balance == Decimal("100.00")

    def test_patch_can_archive_and_unarchive(self, api_client):
        user = UserFactory()
        account = AccountFactory(user=user, is_archived=False)
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            self.url(account.id), {"is_archived": True}, format="json"
        )
        assert response.status_code == status.HTTP_200_OK
        account.refresh_from_db()
        assert account.is_archived is True

        response = api_client.patch(
            self.url(account.id), {"is_archived": False}, format="json"
        )
        assert response.status_code == status.HTTP_200_OK
        account.refresh_from_db()
        assert account.is_archived is False

    def test_patch_rejects_rename_to_existing_name(self, api_client):
        user = UserFactory()
        AccountFactory(user=user, name="Existente")
        target = AccountFactory(user=user, name="A renombrar")
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            self.url(target.id), {"name": "Existente"}, format="json"
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        target.refresh_from_db()
        assert target.name == "A renombrar"

    def test_patch_other_users_account_returns_404(self, api_client):
        owner = UserFactory()
        intruder = UserFactory()
        account = AccountFactory(user=owner)

        api_client.force_authenticate(user=intruder)
        response = api_client.patch(
            self.url(account.id), {"name": "Hack"}, format="json"
        )

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_archives_the_account(self, api_client):
        """DELETE es soft: marca is_archived=True, no borra el registro."""
        user = UserFactory()
        account = AccountFactory(user=user, is_archived=False)
        api_client.force_authenticate(user=user)

        response = api_client.delete(self.url(account.id))

        assert response.status_code == status.HTTP_204_NO_CONTENT
        account.refresh_from_db()
        assert account.is_archived is True
        # El registro sigue en la BD
        assert Account.objects.filter(pk=account.id).exists()

    def test_delete_already_archived_is_idempotent(self, api_client):
        user = UserFactory()
        account = AccountFactory(user=user, is_archived=True)
        api_client.force_authenticate(user=user)

        response = api_client.delete(self.url(account.id))

        assert response.status_code == status.HTTP_204_NO_CONTENT
        account.refresh_from_db()
        assert account.is_archived is True

    def test_delete_other_users_account_returns_404(self, api_client):
        owner = UserFactory()
        intruder = UserFactory()
        account = AccountFactory(user=owner, is_archived=False)

        api_client.force_authenticate(user=intruder)
        response = api_client.delete(self.url(account.id))

        assert response.status_code == status.HTTP_404_NOT_FOUND
        account.refresh_from_db()
        assert account.is_archived is False
