from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.urls import reverse_lazy
from rest_framework import status

from accounts.factories import AccountFactory
from accounts.models import Account
from categories.models import Category
from transactions.models import Transaction
from transactions.services import (
    compute_account_balance,
    create_transaction,
    delete_transaction,
    recompute_account_balance,
    update_transaction,
)
from transactions.types import TransactionCreateDTO


LIST_URL = reverse_lazy("transaction_list_create")


def detail_url(pk: int) -> str:
    return reverse_lazy("transaction_detail", kwargs={"pk": pk})


# =============================================================================
# CRUD básico + auth + ownership
# =============================================================================


@pytest.mark.django_db
class TestTransactionListCreate:
    def test_requires_authentication(self, api_client):
        response = api_client.get(LIST_URL)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_list_returns_only_own_transactions(
        self, api_client, user, other_user, bank_account, expense_category, today
    ):
        # Mía
        create_transaction(
            user=user,
            data=TransactionCreateDTO(
                account=bank_account,
                kind=Transaction.Kind.EXPENSE,
                amount=Decimal("100.00"),
                date=today,
                category=expense_category,
            ),
        )
        # Ajena
        other_account = AccountFactory(user=other_user, currency="ARS")
        other_cat = other_user.categories.get(name="Comida")
        create_transaction(
            user=other_user,
            data=TransactionCreateDTO(
                account=other_account,
                kind=Transaction.Kind.EXPENSE,
                amount=Decimal("50.00"),
                date=today,
                category=other_cat,
            ),
        )

        api_client.force_authenticate(user=user)
        response = api_client.get(LIST_URL)

        assert response.status_code == status.HTTP_200_OK
        assert len(response.json()) == 1
        assert Decimal(response.json()[0]["amount"]) == Decimal("100.00")

    def test_create_expense(
        self, api_client, user, bank_account, expense_category, today
    ):
        api_client.force_authenticate(user=user)
        payload = {
            "account": bank_account.id,
            "category": expense_category.id,
            "kind": "EXPENSE",
            "amount": "350.50",
            "date": today.isoformat(),
            "description": "Almuerzo",
            "tags": ["trabajo"],
        }
        response = api_client.post(LIST_URL, payload, format="json")

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["kind"] == "EXPENSE"
        assert Decimal(data["amount"]) == Decimal("350.50")
        assert data["account"]["id"] == bank_account.id
        assert data["category"]["id"] == expense_category.id
        assert data["to_account"] is None
        assert data["tags"] == ["trabajo"]

    def test_create_income(
        self, api_client, user, bank_account, income_category, today
    ):
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL,
            {
                "account": bank_account.id,
                "category": income_category.id,
                "kind": "INCOME",
                "amount": "1500000.00",
                "date": today.isoformat(),
                "description": "Sueldo mayo",
            },
            format="json",
        )

        assert response.status_code == status.HTTP_201_CREATED
        assert response.json()["kind"] == "INCOME"

    def test_create_transfer(
        self, api_client, user, bank_account, savings_account, today
    ):
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL,
            {
                "account": bank_account.id,
                "to_account": savings_account.id,
                "kind": "TRANSFER",
                "amount": "100000.00",
                "date": today.isoformat(),
            },
            format="json",
        )

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["kind"] == "TRANSFER"
        assert data["account"]["id"] == bank_account.id
        assert data["to_account"]["id"] == savings_account.id
        assert data["category"] is None


# =============================================================================
# Validaciones cruzadas
# =============================================================================


@pytest.mark.django_db
class TestTransactionValidations:
    def test_income_requires_category(self, api_client, user, bank_account, today):
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL,
            {
                "account": bank_account.id,
                "kind": "INCOME",
                "amount": "100.00",
                "date": today.isoformat(),
            },
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "category" in response.data

    def test_income_rejects_expense_category(
        self, api_client, user, bank_account, expense_category, today
    ):
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL,
            {
                "account": bank_account.id,
                "category": expense_category.id,
                "kind": "INCOME",
                "amount": "100.00",
                "date": today.isoformat(),
            },
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "category" in response.data

    def test_expense_rejects_to_account(
        self, api_client, user, bank_account, savings_account, expense_category, today
    ):
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL,
            {
                "account": bank_account.id,
                "to_account": savings_account.id,
                "category": expense_category.id,
                "kind": "EXPENSE",
                "amount": "100.00",
                "date": today.isoformat(),
            },
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "to_account" in response.data

    def test_transfer_requires_to_account(
        self, api_client, user, bank_account, today
    ):
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL,
            {
                "account": bank_account.id,
                "kind": "TRANSFER",
                "amount": "100.00",
                "date": today.isoformat(),
            },
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "to_account" in response.data

    def test_transfer_rejects_category(
        self,
        api_client,
        user,
        bank_account,
        savings_account,
        expense_category,
        today,
    ):
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL,
            {
                "account": bank_account.id,
                "to_account": savings_account.id,
                "category": expense_category.id,
                "kind": "TRANSFER",
                "amount": "100.00",
                "date": today.isoformat(),
            },
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "category" in response.data

    def test_transfer_rejects_same_account(
        self, api_client, user, bank_account, today
    ):
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL,
            {
                "account": bank_account.id,
                "to_account": bank_account.id,
                "kind": "TRANSFER",
                "amount": "100.00",
                "date": today.isoformat(),
            },
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "to_account" in response.data

    def test_transfer_rejects_different_currency(
        self, api_client, user, bank_account, usd_account, today
    ):
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL,
            {
                "account": bank_account.id,  # ARS
                "to_account": usd_account.id,  # USD
                "kind": "TRANSFER",
                "amount": "100.00",
                "date": today.isoformat(),
            },
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "to_account" in response.data

    def test_amount_must_be_positive(
        self, api_client, user, bank_account, expense_category, today
    ):
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL,
            {
                "account": bank_account.id,
                "category": expense_category.id,
                "kind": "EXPENSE",
                "amount": "0",
                "date": today.isoformat(),
            },
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "amount" in response.data

    def test_cannot_use_other_users_account(
        self, api_client, user, other_user, today
    ):
        other_account = AccountFactory(user=other_user, currency="ARS")
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL,
            {
                "account": other_account.id,
                "kind": "EXPENSE",
                "amount": "100.00",
                "date": today.isoformat(),
            },
            format="json",
        )
        # El queryset del PrimaryKeyRelatedField filtra al user actual,
        # así que el id de otro user devuelve "no existe" → 400 en `account`
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "account" in response.data

    def test_cannot_use_archived_account_on_create(
        self, api_client, user, expense_category, today
    ):
        archived = AccountFactory(
            user=user, currency="ARS", is_archived=True
        )
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL,
            {
                "account": archived.id,
                "category": expense_category.id,
                "kind": "EXPENSE",
                "amount": "100.00",
                "date": today.isoformat(),
            },
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "account" in response.data

    def test_tags_must_be_list(
        self, api_client, user, bank_account, expense_category, today
    ):
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL,
            {
                "account": bank_account.id,
                "category": expense_category.id,
                "kind": "EXPENSE",
                "amount": "100.00",
                "date": today.isoformat(),
                "tags": "no_es_lista",
            },
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "tags" in response.data

    def test_tags_max_count(
        self, api_client, user, bank_account, expense_category, today
    ):
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL,
            {
                "account": bank_account.id,
                "category": expense_category.id,
                "kind": "EXPENSE",
                "amount": "100.00",
                "date": today.isoformat(),
                "tags": [f"tag{i}" for i in range(11)],
            },
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "tags" in response.data

    def test_tags_get_deduped_and_stripped(
        self, api_client, user, bank_account, expense_category, today
    ):
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL,
            {
                "account": bank_account.id,
                "category": expense_category.id,
                "kind": "EXPENSE",
                "amount": "100.00",
                "date": today.isoformat(),
                "tags": ["  trabajo  ", "trabajo", "casa", ""],
            },
            format="json",
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert response.json()["tags"] == ["trabajo", "casa"]


# =============================================================================
# Detail (GET / PATCH / DELETE)
# =============================================================================


@pytest.mark.django_db
class TestTransactionDetail:
    def _make_expense(self, user, account, category, today, amount="100.00"):
        return create_transaction(
            user=user,
            data=TransactionCreateDTO(
                account=account,
                kind=Transaction.Kind.EXPENSE,
                amount=Decimal(amount),
                date=today,
                category=category,
            ),
        )

    def test_get_returns_own_transaction(
        self, api_client, user, bank_account, expense_category, today
    ):
        tx = self._make_expense(user, bank_account, expense_category, today)
        api_client.force_authenticate(user=user)
        response = api_client.get(detail_url(tx.id))
        assert response.status_code == status.HTTP_200_OK

    def test_get_returns_404_for_other_user(
        self,
        api_client,
        user,
        other_user,
        bank_account,
        expense_category,
        today,
    ):
        tx = self._make_expense(user, bank_account, expense_category, today)
        api_client.force_authenticate(user=other_user)
        response = api_client.get(detail_url(tx.id))
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_patch_updates_amount(
        self, api_client, user, bank_account, expense_category, today
    ):
        tx = self._make_expense(user, bank_account, expense_category, today)
        api_client.force_authenticate(user=user)
        response = api_client.patch(
            detail_url(tx.id), {"amount": "250.00"}, format="json"
        )
        assert response.status_code == status.HTTP_200_OK
        tx.refresh_from_db()
        assert tx.amount == Decimal("250.00")

    def test_delete_removes_row(
        self, api_client, user, bank_account, expense_category, today
    ):
        tx = self._make_expense(user, bank_account, expense_category, today)
        api_client.force_authenticate(user=user)
        response = api_client.delete(detail_url(tx.id))
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Transaction.objects.filter(pk=tx.id).exists()


# =============================================================================
# Impacto en balances (el corazón del módulo)
# =============================================================================


@pytest.mark.django_db
class TestBalanceUpdates:
    def test_income_increases_account_balance(
        self, user, bank_account, income_category, today
    ):
        bank_account.initial_balance = Decimal("0")
        bank_account.current_balance = Decimal("0")
        bank_account.save()

        create_transaction(
            user=user,
            data=TransactionCreateDTO(
                account=bank_account,
                kind=Transaction.Kind.INCOME,
                amount=Decimal("500.00"),
                date=today,
                category=income_category,
            ),
        )
        bank_account.refresh_from_db()
        assert bank_account.current_balance == Decimal("500.00")

    def test_expense_decreases_account_balance(
        self, user, bank_account, expense_category, today
    ):
        bank_account.initial_balance = Decimal("1000")
        bank_account.current_balance = Decimal("1000")
        bank_account.save()

        create_transaction(
            user=user,
            data=TransactionCreateDTO(
                account=bank_account,
                kind=Transaction.Kind.EXPENSE,
                amount=Decimal("300.00"),
                date=today,
                category=expense_category,
            ),
        )
        bank_account.refresh_from_db()
        assert bank_account.current_balance == Decimal("700.00")

    def test_transfer_moves_balance_between_accounts(
        self, user, bank_account, savings_account, today
    ):
        bank_account.initial_balance = Decimal("1000")
        bank_account.current_balance = Decimal("1000")
        bank_account.save()
        savings_account.initial_balance = Decimal("500")
        savings_account.current_balance = Decimal("500")
        savings_account.save()

        create_transaction(
            user=user,
            data=TransactionCreateDTO(
                account=bank_account,
                to_account=savings_account,
                kind=Transaction.Kind.TRANSFER,
                amount=Decimal("400.00"),
                date=today,
            ),
        )

        bank_account.refresh_from_db()
        savings_account.refresh_from_db()
        assert bank_account.current_balance == Decimal("600.00")
        assert savings_account.current_balance == Decimal("900.00")

    def test_credit_card_expense_increases_debt(
        self, user, expense_category, today
    ):
        credit_card = AccountFactory(
            user=user,
            name="Visa",
            type=Account.Type.CREDIT,
            currency="PEN",
            initial_balance=Decimal("0"),
            current_balance=Decimal("0"),
            credit_limit=Decimal("5000"),
            statement_day=20,
            payment_due_day=5,
        )

        create_transaction(
            user=user,
            data=TransactionCreateDTO(
                account=credit_card,
                kind=Transaction.Kind.EXPENSE,
                amount=Decimal("350.00"),
                date=today,
                category=expense_category,
            ),
        )

        credit_card.refresh_from_db()
        assert credit_card.current_balance == Decimal("350.00")
        assert credit_card.available_credit == Decimal("4650.00")

    def test_transfer_to_credit_card_pays_down_debt(self, user, today):
        bank = AccountFactory(
            user=user,
            name="Banco PEN",
            type=Account.Type.BANK,
            currency="PEN",
            initial_balance=Decimal("1000"),
            current_balance=Decimal("1000"),
        )
        credit_card = AccountFactory(
            user=user,
            name="Visa",
            type=Account.Type.CREDIT,
            currency="PEN",
            initial_balance=Decimal("800"),
            current_balance=Decimal("800"),
            credit_limit=Decimal("5000"),
            statement_day=20,
            payment_due_day=5,
        )

        create_transaction(
            user=user,
            data=TransactionCreateDTO(
                account=bank,
                to_account=credit_card,
                kind=Transaction.Kind.TRANSFER,
                amount=Decimal("300.00"),
                date=today,
            ),
        )

        bank.refresh_from_db()
        credit_card.refresh_from_db()
        assert bank.current_balance == Decimal("700.00")
        assert credit_card.current_balance == Decimal("500.00")
        assert credit_card.available_credit == Decimal("4500.00")

    def test_credit_card_recompute_matches_debt_formula(
        self, user, bank_account, expense_category, today
    ):
        bank_account.currency = "PEN"
        bank_account.initial_balance = Decimal("1000")
        bank_account.current_balance = Decimal("1000")
        bank_account.save()
        credit_card = AccountFactory(
            user=user,
            name="Visa",
            type=Account.Type.CREDIT,
            currency="PEN",
            initial_balance=Decimal("100"),
            current_balance=Decimal("100"),
            credit_limit=Decimal("5000"),
            statement_day=20,
            payment_due_day=5,
        )

        create_transaction(
            user=user,
            data=TransactionCreateDTO(
                account=credit_card,
                kind=Transaction.Kind.EXPENSE,
                amount=Decimal("200"),
                date=today,
                category=expense_category,
            ),
        )
        create_transaction(
            user=user,
            data=TransactionCreateDTO(
                account=bank_account,
                to_account=credit_card,
                kind=Transaction.Kind.TRANSFER,
                amount=Decimal("50"),
                date=today,
            ),
        )

        credit_card.refresh_from_db()
        assert credit_card.current_balance == Decimal("250.00")
        assert compute_account_balance(credit_card) == Decimal("250.00")

    def test_delete_reverses_balance(
        self, user, bank_account, expense_category, today
    ):
        bank_account.initial_balance = Decimal("1000")
        bank_account.current_balance = Decimal("1000")
        bank_account.save()

        tx = create_transaction(
            user=user,
            data=TransactionCreateDTO(
                account=bank_account,
                kind=Transaction.Kind.EXPENSE,
                amount=Decimal("400.00"),
                date=today,
                category=expense_category,
            ),
        )
        bank_account.refresh_from_db()
        assert bank_account.current_balance == Decimal("600.00")

        delete_transaction(tx)
        bank_account.refresh_from_db()
        assert bank_account.current_balance == Decimal("1000.00")

    def test_update_amount_reconciles_balance(
        self, user, bank_account, expense_category, today
    ):
        bank_account.initial_balance = Decimal("1000")
        bank_account.current_balance = Decimal("1000")
        bank_account.save()

        tx = create_transaction(
            user=user,
            data=TransactionCreateDTO(
                account=bank_account,
                kind=Transaction.Kind.EXPENSE,
                amount=Decimal("100.00"),
                date=today,
                category=expense_category,
            ),
        )
        # 1000 - 100 = 900

        update_transaction(tx, amount=Decimal("300.00"))
        bank_account.refresh_from_db()
        # revierte 100 (vuelve a 1000) y aplica 300 (queda 700)
        assert bank_account.current_balance == Decimal("700.00")

    def test_update_changing_account_moves_balance(
        self, user, bank_account, savings_account, expense_category, today
    ):
        bank_account.initial_balance = Decimal("1000")
        bank_account.current_balance = Decimal("1000")
        bank_account.save()
        savings_account.initial_balance = Decimal("1000")
        savings_account.current_balance = Decimal("1000")
        savings_account.save()

        tx = create_transaction(
            user=user,
            data=TransactionCreateDTO(
                account=bank_account,
                kind=Transaction.Kind.EXPENSE,
                amount=Decimal("200.00"),
                date=today,
                category=expense_category,
            ),
        )
        # bank: 1000 - 200 = 800; savings: 1000

        update_transaction(tx, account=savings_account)
        bank_account.refresh_from_db()
        savings_account.refresh_from_db()
        # bank: vuelve a 1000 (revierte); savings: 1000 - 200 = 800
        assert bank_account.current_balance == Decimal("1000.00")
        assert savings_account.current_balance == Decimal("800.00")

    def test_compute_account_balance_matches_initial_plus_transactions(
        self, user, bank_account, savings_account, income_category, expense_category, today
    ):
        """Validación de la fórmula: el recompute debe matchear el delta acumulado."""
        bank_account.initial_balance = Decimal("100")
        bank_account.current_balance = Decimal("100")
        bank_account.save()

        # +500 income, -200 expense, -50 transfer-out
        create_transaction(
            user=user,
            data=TransactionCreateDTO(
                account=bank_account,
                kind=Transaction.Kind.INCOME,
                amount=Decimal("500"),
                date=today,
                category=income_category,
            ),
        )
        create_transaction(
            user=user,
            data=TransactionCreateDTO(
                account=bank_account,
                kind=Transaction.Kind.EXPENSE,
                amount=Decimal("200"),
                date=today,
                category=expense_category,
            ),
        )
        create_transaction(
            user=user,
            data=TransactionCreateDTO(
                account=bank_account,
                to_account=savings_account,
                kind=Transaction.Kind.TRANSFER,
                amount=Decimal("50"),
                date=today,
            ),
        )

        bank_account.refresh_from_db()
        # Delta acumulado vía service
        assert bank_account.current_balance == Decimal("350.00")
        # Recompute desde cero debe dar el mismo número
        assert compute_account_balance(bank_account) == Decimal("350.00")

    def test_recompute_fixes_drift(
        self, user, bank_account, expense_category, today
    ):
        """Si por algún motivo el balance derivó, el recompute lo arregla."""
        bank_account.initial_balance = Decimal("100")
        bank_account.current_balance = Decimal("100")
        bank_account.save()

        create_transaction(
            user=user,
            data=TransactionCreateDTO(
                account=bank_account,
                kind=Transaction.Kind.EXPENSE,
                amount=Decimal("30"),
                date=today,
                category=expense_category,
            ),
        )
        # Simulamos drift escribiendo un valor incorrecto
        bank_account.current_balance = Decimal("999999.00")
        bank_account.save(update_fields=["current_balance"])

        recompute_account_balance(bank_account)
        bank_account.refresh_from_db()
        assert bank_account.current_balance == Decimal("70.00")


# =============================================================================
# Filtros
# =============================================================================


@pytest.mark.django_db
class TestTransactionFilters:
    @pytest.fixture
    def seed_transactions(
        self,
        user,
        bank_account,
        savings_account,
        income_category,
        expense_category,
        today,
    ):
        # 3 EXPENSE de Comida
        for amount in ("100", "200", "300"):
            create_transaction(
                user=user,
                data=TransactionCreateDTO(
                    account=bank_account,
                    kind=Transaction.Kind.EXPENSE,
                    amount=Decimal(amount),
                    date=today,
                    category=expense_category,
                    description=f"Compra de {amount}",
                    tags=["mercado"],
                ),
            )
        # 1 INCOME de Salario en mes diferente
        last_month = today - timedelta(days=35)
        create_transaction(
            user=user,
            data=TransactionCreateDTO(
                account=bank_account,
                kind=Transaction.Kind.INCOME,
                amount=Decimal("5000"),
                date=last_month,
                category=income_category,
                description="Sueldo",
            ),
        )
        # 1 TRANSFER bank → savings
        create_transaction(
            user=user,
            data=TransactionCreateDTO(
                account=bank_account,
                to_account=savings_account,
                kind=Transaction.Kind.TRANSFER,
                amount=Decimal("1000"),
                date=today,
            ),
        )

    def test_filter_by_kind(self, api_client, user, seed_transactions):
        api_client.force_authenticate(user=user)
        response = api_client.get(LIST_URL, {"kind": "EXPENSE"})
        assert response.status_code == status.HTTP_200_OK
        assert len(response.json()) == 3
        assert all(t["kind"] == "EXPENSE" for t in response.json())

    def test_filter_by_category(
        self, api_client, user, expense_category, seed_transactions
    ):
        api_client.force_authenticate(user=user)
        response = api_client.get(LIST_URL, {"category": expense_category.id})
        assert response.status_code == status.HTTP_200_OK
        assert len(response.json()) == 3

    def test_filter_by_account_includes_transfers(
        self, api_client, user, savings_account, seed_transactions
    ):
        """Filtrar por una cuenta debe incluir transferencias *hacia* esa cuenta."""
        api_client.force_authenticate(user=user)
        response = api_client.get(LIST_URL, {"account": savings_account.id})
        assert response.status_code == status.HTTP_200_OK
        # Solo la TRANSFER tiene to_account=savings
        assert len(response.json()) == 1
        assert response.json()[0]["kind"] == "TRANSFER"

    def test_filter_by_month(
        self, api_client, user, today, seed_transactions
    ):
        api_client.force_authenticate(user=user)
        current_month = today.strftime("%Y-%m")
        response = api_client.get(LIST_URL, {"month": current_month})
        # 3 EXPENSE + 1 TRANSFER del mes actual (la INCOME es de hace ~35 días)
        assert len(response.json()) == 4

    def test_filter_by_amount_range(
        self, api_client, user, seed_transactions
    ):
        api_client.force_authenticate(user=user)
        response = api_client.get(
            LIST_URL, {"amount_min": "150", "amount_max": "1500"}
        )
        # 200, 300, 1000 entran → 3 resultados
        amounts = {Decimal(t["amount"]) for t in response.json()}
        assert amounts == {Decimal("200"), Decimal("300"), Decimal("1000")}

    def test_filter_by_tag(self, api_client, user, seed_transactions):
        api_client.force_authenticate(user=user)
        response = api_client.get(LIST_URL, {"tag": "mercado"})
        # Las 3 EXPENSE tienen ese tag
        assert len(response.json()) == 3

    def test_search_in_description(self, api_client, user, seed_transactions):
        api_client.force_authenticate(user=user)
        response = api_client.get(LIST_URL, {"search": "Sueldo"})
        assert len(response.json()) == 1
        assert response.json()[0]["kind"] == "INCOME"

    def test_invalid_filter_returns_400(self, api_client, user):
        api_client.force_authenticate(user=user)
        response = api_client.get(LIST_URL, {"month": "2026-XX"})
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "month" in response.data

    def test_invalid_kind_returns_400(self, api_client, user):
        api_client.force_authenticate(user=user)
        response = api_client.get(LIST_URL, {"kind": "FOO"})
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "kind" in response.data


# =============================================================================
# Integración con accounts: cambiar initial_balance recomputa current
# =============================================================================


@pytest.mark.django_db
class TestHiddenTransactions:
    """
    `is_hidden` es un flag puramente visual: filtra el listado por default
    pero NO afecta balances de cuentas ni consumo de presupuestos.
    """

    def _make_expense(self, user, account, category, today, amount="100"):
        return create_transaction(
            user=user,
            data=TransactionCreateDTO(
                account=account,
                kind=Transaction.Kind.EXPENSE,
                amount=Decimal(amount),
                date=today,
                category=category,
            ),
        )

    def test_is_hidden_defaults_to_false(
        self, api_client, user, bank_account, expense_category, today
    ):
        tx = self._make_expense(user, bank_account, expense_category, today)
        assert tx.is_hidden is False

        api_client.force_authenticate(user=user)
        response = api_client.get(detail_url(tx.id))
        assert response.json()["is_hidden"] is False

    def test_patch_toggles_is_hidden(
        self, api_client, user, bank_account, expense_category, today
    ):
        tx = self._make_expense(user, bank_account, expense_category, today)
        api_client.force_authenticate(user=user)

        # Ocultar
        response = api_client.patch(
            detail_url(tx.id), {"is_hidden": True}, format="json"
        )
        assert response.status_code == status.HTTP_200_OK
        tx.refresh_from_db()
        assert tx.is_hidden is True

        # Mostrar de nuevo
        response = api_client.patch(
            detail_url(tx.id), {"is_hidden": False}, format="json"
        )
        tx.refresh_from_db()
        assert tx.is_hidden is False

    def test_can_create_already_hidden(
        self, api_client, user, bank_account, expense_category, today
    ):
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL,
            {
                "account": bank_account.id,
                "category": expense_category.id,
                "kind": "EXPENSE",
                "amount": "100.00",
                "date": today.isoformat(),
                "is_hidden": True,
            },
            format="json",
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert response.json()["is_hidden"] is True

    def test_list_excludes_hidden_by_default(
        self, api_client, user, bank_account, expense_category, today
    ):
        visible = self._make_expense(user, bank_account, expense_category, today, "100")
        hidden = self._make_expense(user, bank_account, expense_category, today, "200")
        update_transaction(hidden, is_hidden=True)

        api_client.force_authenticate(user=user)
        response = api_client.get(LIST_URL)

        ids = [t["id"] for t in response.json()]
        assert visible.id in ids
        assert hidden.id not in ids

    def test_list_with_include_hidden_returns_all(
        self, api_client, user, bank_account, expense_category, today
    ):
        visible = self._make_expense(user, bank_account, expense_category, today, "100")
        hidden = self._make_expense(user, bank_account, expense_category, today, "200")
        update_transaction(hidden, is_hidden=True)

        api_client.force_authenticate(user=user)
        response = api_client.get(LIST_URL, {"include_hidden": "true"})

        ids = {t["id"] for t in response.json()}
        assert ids == {visible.id, hidden.id}

    def test_include_hidden_combines_with_other_filters(
        self, api_client, user, bank_account, expense_category, income_category, today
    ):
        # 1 EXPENSE visible, 1 EXPENSE hidden, 1 INCOME visible
        self._make_expense(user, bank_account, expense_category, today, "100")
        hidden = self._make_expense(user, bank_account, expense_category, today, "200")
        update_transaction(hidden, is_hidden=True)
        create_transaction(
            user=user,
            data=TransactionCreateDTO(
                account=bank_account,
                kind=Transaction.Kind.INCOME,
                amount=Decimal("500"),
                date=today,
                category=income_category,
            ),
        )

        api_client.force_authenticate(user=user)
        response = api_client.get(
            LIST_URL, {"kind": "EXPENSE", "include_hidden": "true"}
        )
        # Solo las 2 EXPENSE (visible + hidden), no la INCOME
        assert len(response.json()) == 2
        assert all(t["kind"] == "EXPENSE" for t in response.json())

    def test_hidden_transaction_still_affects_account_balance(
        self, user, bank_account, expense_category, today
    ):
        """Toggle is_hidden NO debe cambiar el balance de la cuenta."""
        bank_account.initial_balance = Decimal("1000")
        bank_account.current_balance = Decimal("1000")
        bank_account.save()

        tx = self._make_expense(user, bank_account, expense_category, today, "300")
        bank_account.refresh_from_db()
        assert bank_account.current_balance == Decimal("700")

        update_transaction(tx, is_hidden=True)
        bank_account.refresh_from_db()
        assert bank_account.current_balance == Decimal("700")  # sin cambios

        update_transaction(tx, is_hidden=False)
        bank_account.refresh_from_db()
        assert bank_account.current_balance == Decimal("700")  # sin cambios

    def test_hidden_transaction_still_counts_in_budget_consumed(
        self, user, bank_account, expense_category, today
    ):
        """Sanity check cross-módulo: el consumo del budget no se entera de `is_hidden`."""
        from budgets.factories import BudgetFactory
        from budgets.services import compute_budget_status

        budget = BudgetFactory(
            user=user,
            category=expense_category,
            amount=Decimal("500"),
            currency=bank_account.currency,
        )

        tx = self._make_expense(user, bank_account, expense_category, today, "150")
        update_transaction(tx, is_hidden=True)

        stats = compute_budget_status(
            budget, year=today.year, month=today.month
        )
        # Aunque la tx esté oculta, sigue sumando al consumo
        assert stats["consumed"] == Decimal("150")


@pytest.mark.django_db
class TestAccountIntegration:
    def test_changing_initial_balance_via_api_recomputes_current(
        self, api_client, user, bank_account, expense_category, today
    ):
        """
        PATCH /accounts/{id}/ con `initial_balance` distinto debe recomputar
        `current_balance = nuevo_initial + sum(transactions)`.
        """
        bank_account.initial_balance = Decimal("100")
        bank_account.current_balance = Decimal("100")
        bank_account.save()

        # -30 expense → current = 70
        create_transaction(
            user=user,
            data=TransactionCreateDTO(
                account=bank_account,
                kind=Transaction.Kind.EXPENSE,
                amount=Decimal("30"),
                date=today,
                category=expense_category,
            ),
        )
        bank_account.refresh_from_db()
        assert bank_account.current_balance == Decimal("70.00")

        # Subimos initial_balance a 500 → current debe ser 500 - 30 = 470
        api_client.force_authenticate(user=user)
        response = api_client.patch(
            f"/api/v0/accounts/{bank_account.id}/",
            {"initial_balance": "500.00"},
            format="json",
        )
        assert response.status_code == status.HTTP_200_OK
        bank_account.refresh_from_db()
        assert bank_account.initial_balance == Decimal("500.00")
        assert bank_account.current_balance == Decimal("470.00")
