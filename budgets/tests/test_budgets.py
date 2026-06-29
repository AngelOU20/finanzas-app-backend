from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.urls import reverse_lazy
from rest_framework import status

from accounts.factories import AccountFactory
from budgets.factories import BudgetFactory
from budgets.models import Budget
from budgets.services import compute_budget_status
from transactions.services import create_transaction
from transactions.models import Transaction
from transactions.types import TransactionCreateDTO


LIST_URL = reverse_lazy("budget_list_create")


def detail_url(pk: int) -> str:
    return reverse_lazy("budget_detail", kwargs={"pk": pk})


def tx_url(pk: int) -> str:
    return reverse_lazy("budget_transactions", kwargs={"pk": pk})


def _spend(user, account, category, amount, when):
    """Helper para crear una EXPENSE que consume el presupuesto."""
    return create_transaction(
        user=user,
        data=TransactionCreateDTO(
            account=account,
            kind=Transaction.Kind.EXPENSE,
            amount=Decimal(str(amount)),
            date=when,
            category=category,
        ),
    )


# =============================================================================
# Auth + ownership
# =============================================================================


@pytest.mark.django_db
class TestBudgetListCreate:
    def test_requires_authentication(self, api_client):
        response = api_client.get(LIST_URL)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_list_returns_only_own_budgets(
        self, api_client, user, other_user, expense_category
    ):
        BudgetFactory(user=user, category=expense_category, amount=Decimal("500"))
        other_cat = other_user.categories.get(name="Comida")
        BudgetFactory(
            user=other_user, category=other_cat, amount=Decimal("999")
        )

        api_client.force_authenticate(user=user)
        response = api_client.get(LIST_URL)

        assert response.status_code == status.HTTP_200_OK
        assert len(response.json()) == 1
        assert Decimal(response.json()[0]["amount"]) == Decimal("500.00")

    def test_only_active_filter(
        self, api_client, user, expense_category, other_expense_category
    ):
        BudgetFactory(user=user, category=expense_category, is_active=True)
        BudgetFactory(
            user=user, category=other_expense_category, is_active=False
        )

        api_client.force_authenticate(user=user)
        response = api_client.get(LIST_URL, {"only_active": "true"})
        assert len(response.json()) == 1
        assert response.json()[0]["is_active"] is True


# =============================================================================
# Validaciones
# =============================================================================


@pytest.mark.django_db
class TestBudgetValidations:
    def _payload(self, category, **overrides):
        data = {
            "category": category.id,
            "amount": "500.00",
            "currency": "ARS",
        }
        data.update(overrides)
        return data

    def test_create_budget(self, api_client, user, expense_category):
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL, self._payload(expense_category), format="json"
        )
        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["category"]["id"] == expense_category.id
        assert Decimal(data["amount"]) == Decimal("500.00")
        assert data["currency"] == "ARS"
        assert data["period_type"] == "MONTHLY"
        assert data["warning_threshold"] == 80
        # Sin tx aún: consumed=0, status=ON_TRACK
        assert Decimal(data["consumed"]) == Decimal("0")
        assert Decimal(data["remaining"]) == Decimal("500.00")
        assert data["status"] == "ON_TRACK"

    def test_create_rejects_income_category(
        self, api_client, user, income_category
    ):
        api_client.force_authenticate(user=user)
        # El queryset del PrimaryKeyRelatedField ya filtra solo EXPENSE,
        # así que income devuelve "no existe" → 400 sobre `category`.
        response = api_client.post(
            LIST_URL, self._payload(income_category), format="json"
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "category" in response.data

    def test_create_rejects_other_users_category(
        self, api_client, user, other_user
    ):
        other_cat = other_user.categories.get(name="Comida")
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL, self._payload(other_cat), format="json"
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "category" in response.data

    def test_create_rejects_zero_amount(
        self, api_client, user, expense_category
    ):
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL,
            self._payload(expense_category, amount="0"),
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "amount" in response.data

    def test_create_rejects_invalid_currency(
        self, api_client, user, expense_category
    ):
        api_client.force_authenticate(user=user)
        for bad in ["ars", "AR", "ARSS"]:
            response = api_client.post(
                LIST_URL,
                self._payload(expense_category, currency=bad),
                format="json",
            )
            assert response.status_code == status.HTTP_400_BAD_REQUEST, (
                f"currency={bad!r} debería 400"
            )
            assert "currency" in response.data

    def test_create_rejects_warning_threshold_out_of_range(
        self, api_client, user, expense_category
    ):
        api_client.force_authenticate(user=user)
        for bad in [0, 100, 150, -5]:
            response = api_client.post(
                LIST_URL,
                self._payload(expense_category, warning_threshold=bad),
                format="json",
            )
            assert response.status_code == status.HTTP_400_BAD_REQUEST, (
                f"warning_threshold={bad} debería 400"
            )

    def test_create_rejects_duplicate_category_period(
        self, api_client, user, expense_category
    ):
        BudgetFactory(user=user, category=expense_category)
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL, self._payload(expense_category), format="json"
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "category" in response.data

    def test_create_allows_same_category_different_users(
        self, api_client, user, other_user
    ):
        other_cat = other_user.categories.get(name="Comida")
        BudgetFactory(user=other_user, category=other_cat)

        my_cat = user.categories.get(name="Comida")
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL, self._payload(my_cat), format="json"
        )
        assert response.status_code == status.HTTP_201_CREATED


# =============================================================================
# Status computation (lógica de negocio core)
# =============================================================================


@pytest.mark.django_db
class TestBudgetStatusCompute:
    def test_zero_consumed_when_no_transactions(
        self, user, expense_category, today
    ):
        budget = BudgetFactory(
            user=user, category=expense_category, amount=Decimal("500")
        )
        stats = compute_budget_status(budget, year=today.year, month=today.month)
        assert stats["consumed"] == Decimal("0")
        assert stats["remaining"] == Decimal("500")
        assert stats["percent_used"] == Decimal("0.00")
        assert stats["status"] == Budget.Status.ON_TRACK

    def test_status_on_track_below_threshold(
        self, user, ars_account, expense_category, today
    ):
        budget = BudgetFactory(
            user=user,
            category=expense_category,
            amount=Decimal("500"),
            currency="ARS",
            warning_threshold=80,
        )
        _spend(user, ars_account, expense_category, "100", today)  # 20%

        stats = compute_budget_status(budget, year=today.year, month=today.month)
        assert stats["consumed"] == Decimal("100")
        assert stats["percent_used"] == Decimal("20.00")
        assert stats["status"] == Budget.Status.ON_TRACK

    def test_status_warning_at_threshold(
        self, user, ars_account, expense_category, today
    ):
        budget = BudgetFactory(
            user=user,
            category=expense_category,
            amount=Decimal("500"),
            currency="ARS",
            warning_threshold=80,
        )
        _spend(user, ars_account, expense_category, "400", today)  # 80%

        stats = compute_budget_status(budget, year=today.year, month=today.month)
        assert stats["status"] == Budget.Status.WARNING

    def test_status_over_at_100_percent(
        self, user, ars_account, expense_category, today
    ):
        budget = BudgetFactory(
            user=user,
            category=expense_category,
            amount=Decimal("500"),
            currency="ARS",
        )
        _spend(user, ars_account, expense_category, "600", today)  # 120%

        stats = compute_budget_status(budget, year=today.year, month=today.month)
        assert stats["consumed"] == Decimal("600")
        assert stats["remaining"] == Decimal("-100")
        assert stats["percent_used"] == Decimal("120.00")
        assert stats["status"] == Budget.Status.OVER

    def test_only_counts_matching_currency(
        self, user, ars_account, usd_account, expense_category, today
    ):
        """Si el presupuesto es en ARS, tx en USD no deben contar."""
        budget = BudgetFactory(
            user=user,
            category=expense_category,
            amount=Decimal("500"),
            currency="ARS",
        )
        _spend(user, ars_account, expense_category, "100", today)
        _spend(user, usd_account, expense_category, "9999", today)  # no cuenta

        stats = compute_budget_status(budget, year=today.year, month=today.month)
        assert stats["consumed"] == Decimal("100")

    def test_only_counts_matching_month(
        self, user, ars_account, expense_category, today
    ):
        budget = BudgetFactory(
            user=user,
            category=expense_category,
            amount=Decimal("500"),
            currency="ARS",
        )
        _spend(user, ars_account, expense_category, "100", today)
        last_month = today - timedelta(days=35)
        _spend(user, ars_account, expense_category, "200", last_month)  # no cuenta

        stats = compute_budget_status(budget, year=today.year, month=today.month)
        assert stats["consumed"] == Decimal("100")

    def test_only_counts_matching_category(
        self, user, ars_account, expense_category, other_expense_category, today
    ):
        budget = BudgetFactory(
            user=user,
            category=expense_category,
            amount=Decimal("500"),
            currency="ARS",
        )
        _spend(user, ars_account, expense_category, "100", today)
        _spend(
            user, ars_account, other_expense_category, "200", today
        )  # otra categoría, no cuenta

        stats = compute_budget_status(budget, year=today.year, month=today.month)
        assert stats["consumed"] == Decimal("100")

    def test_income_transactions_dont_count(
        self, user, ars_account, expense_category, income_category, today
    ):
        budget = BudgetFactory(
            user=user,
            category=expense_category,
            amount=Decimal("500"),
            currency="ARS",
        )
        # INCOME en la misma cuenta pero con income_category — no aplica
        create_transaction(
            user=user,
            data=TransactionCreateDTO(
                account=ars_account,
                kind=Transaction.Kind.INCOME,
                amount=Decimal("1000"),
                date=today,
                category=income_category,
            ),
        )
        stats = compute_budget_status(budget, year=today.year, month=today.month)
        assert stats["consumed"] == Decimal("0")

    def test_custom_warning_threshold(
        self, user, ars_account, expense_category, today
    ):
        """Threshold=50 → WARNING al llegar a 50%, no a 80%."""
        budget = BudgetFactory(
            user=user,
            category=expense_category,
            amount=Decimal("1000"),
            currency="ARS",
            warning_threshold=50,
        )
        _spend(user, ars_account, expense_category, "500", today)  # exactamente 50%

        stats = compute_budget_status(budget, year=today.year, month=today.month)
        assert stats["status"] == Budget.Status.WARNING


# =============================================================================
# List/Detail con campos calculados a través de la API
# =============================================================================


@pytest.mark.django_db
class TestBudgetEndpointComputed:
    def test_list_includes_computed_fields_for_current_month(
        self, api_client, user, ars_account, expense_category, today
    ):
        budget = BudgetFactory(
            user=user,
            category=expense_category,
            amount=Decimal("500"),
            currency="ARS",
        )
        _spend(user, ars_account, expense_category, "200", today)

        api_client.force_authenticate(user=user)
        response = api_client.get(LIST_URL)
        assert response.status_code == status.HTTP_200_OK
        data = response.json()[0]
        assert Decimal(data["consumed"]) == Decimal("200")
        assert Decimal(data["remaining"]) == Decimal("300")
        assert Decimal(data["percent_used"]) == Decimal("40.00")
        assert data["status"] == "ON_TRACK"
        assert data["period_month"] == today.strftime("%Y-%m")

    def test_list_with_month_param_uses_that_month(
        self, api_client, user, ars_account, expense_category, today
    ):
        budget = BudgetFactory(
            user=user,
            category=expense_category,
            amount=Decimal("500"),
            currency="ARS",
        )
        last_month_date = today.replace(day=1) - timedelta(days=1)
        _spend(user, ars_account, expense_category, "400", last_month_date)

        api_client.force_authenticate(user=user)
        last_month = last_month_date.strftime("%Y-%m")
        response = api_client.get(LIST_URL, {"month": last_month})
        data = response.json()[0]
        assert Decimal(data["consumed"]) == Decimal("400")
        assert data["period_month"] == last_month

    def test_list_rejects_invalid_month_format(self, api_client, user):
        api_client.force_authenticate(user=user)
        response = api_client.get(LIST_URL, {"month": "mayo-2026"})
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "month" in response.data


# =============================================================================
# Detail / Patch / Delete
# =============================================================================


@pytest.mark.django_db
class TestBudgetDetail:
    def test_get_other_users_budget_returns_404(
        self, api_client, user, other_user, expense_category
    ):
        budget = BudgetFactory(user=user, category=expense_category)
        api_client.force_authenticate(user=other_user)
        response = api_client.get(detail_url(budget.id))
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_patch_updates_amount_and_threshold(
        self, api_client, user, expense_category
    ):
        budget = BudgetFactory(
            user=user,
            category=expense_category,
            amount=Decimal("500"),
            warning_threshold=80,
        )
        api_client.force_authenticate(user=user)
        response = api_client.patch(
            detail_url(budget.id),
            {"amount": "1000.00", "warning_threshold": 60},
            format="json",
        )
        assert response.status_code == status.HTTP_200_OK
        budget.refresh_from_db()
        assert budget.amount == Decimal("1000.00")
        assert budget.warning_threshold == 60

    def test_patch_can_pause_and_reactivate(
        self, api_client, user, expense_category
    ):
        budget = BudgetFactory(
            user=user, category=expense_category, is_active=True
        )
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            detail_url(budget.id), {"is_active": False}, format="json"
        )
        assert response.status_code == status.HTTP_200_OK
        budget.refresh_from_db()
        assert budget.is_active is False

        response = api_client.patch(
            detail_url(budget.id), {"is_active": True}, format="json"
        )
        budget.refresh_from_db()
        assert budget.is_active is True

    def test_delete_removes_budget(
        self, api_client, user, expense_category
    ):
        budget = BudgetFactory(user=user, category=expense_category)
        api_client.force_authenticate(user=user)
        response = api_client.delete(detail_url(budget.id))
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Budget.objects.filter(pk=budget.id).exists()

    def test_delete_other_users_budget_returns_404(
        self, api_client, user, other_user, expense_category
    ):
        budget = BudgetFactory(user=user, category=expense_category)
        api_client.force_authenticate(user=other_user)
        response = api_client.delete(detail_url(budget.id))
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert Budget.objects.filter(pk=budget.id).exists()


# =============================================================================
# Endpoint /budgets/{id}/transactions/
# =============================================================================


@pytest.mark.django_db
class TestBudgetTransactionsEndpoint:
    def test_returns_only_matching_transactions(
        self,
        api_client,
        user,
        ars_account,
        usd_account,
        expense_category,
        other_expense_category,
        today,
    ):
        budget = BudgetFactory(
            user=user,
            category=expense_category,
            amount=Decimal("1000"),
            currency="ARS",
        )

        # Matchea
        _spend(user, ars_account, expense_category, "100", today)
        _spend(user, ars_account, expense_category, "200", today)
        # No matchea (otra categoría)
        _spend(user, ars_account, other_expense_category, "50", today)
        # No matchea (otra moneda)
        _spend(user, usd_account, expense_category, "999", today)
        # No matchea (otro mes)
        last_month_date = today.replace(day=1) - timedelta(days=1)
        _spend(user, ars_account, expense_category, "777", last_month_date)

        api_client.force_authenticate(user=user)
        response = api_client.get(tx_url(budget.id))
        assert response.status_code == status.HTTP_200_OK
        amounts = sorted(Decimal(t["amount"]) for t in response.json())
        assert amounts == [Decimal("100"), Decimal("200")]

    def test_filter_by_month_param(
        self, api_client, user, ars_account, expense_category, today
    ):
        budget = BudgetFactory(
            user=user,
            category=expense_category,
            amount=Decimal("1000"),
            currency="ARS",
        )
        last_month_date = today.replace(day=1) - timedelta(days=1)
        _spend(user, ars_account, expense_category, "777", last_month_date)
        _spend(user, ars_account, expense_category, "100", today)

        api_client.force_authenticate(user=user)
        last_month = last_month_date.strftime("%Y-%m")
        response = api_client.get(tx_url(budget.id), {"month": last_month})
        amounts = [Decimal(t["amount"]) for t in response.json()]
        assert amounts == [Decimal("777")]

    def test_other_users_budget_returns_404(
        self, api_client, user, other_user, expense_category
    ):
        budget = BudgetFactory(user=user, category=expense_category)
        api_client.force_authenticate(user=other_user)
        response = api_client.get(tx_url(budget.id))
        assert response.status_code == status.HTTP_404_NOT_FOUND
