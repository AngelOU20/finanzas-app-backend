from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.urls import reverse_lazy
from rest_framework import status

from accounts.factories import AccountFactory
from goals.factories import GoalContributionFactory, GoalFactory
from goals.models import Goal, GoalContribution
from goals.services import (
    add_contribution,
    compute_goal_stats,
    delete_contribution,
    recompute_goal_current_amount,
)
from goals.types import GoalContributionCreateDTO


LIST_URL = reverse_lazy("goal_list_create")


def detail_url(pk: int) -> str:
    return reverse_lazy("goal_detail", kwargs={"pk": pk})


def contributions_url(goal_id: int) -> str:
    return reverse_lazy(
        "goal_contribution_list_create", kwargs={"goal_id": goal_id}
    )


def contribution_detail_url(goal_id: int, pk: int) -> str:
    return reverse_lazy(
        "goal_contribution_detail",
        kwargs={"goal_id": goal_id, "pk": pk},
    )


# =============================================================================
# CRUD: list + create + ownership
# =============================================================================


@pytest.mark.django_db
class TestGoalListCreate:
    def test_requires_authentication(self, api_client):
        response = api_client.get(LIST_URL)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_list_returns_only_own_goals(self, api_client, user, other_user):
        mine = GoalFactory(user=user, name="Mío")
        GoalFactory(user=other_user, name="Ajeno")

        api_client.force_authenticate(user=user)
        response = api_client.get(LIST_URL)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data) == 1
        assert data[0]["id"] == mine.id

    def test_list_excludes_archived_by_default(self, api_client, user):
        GoalFactory(user=user, name="Activo", is_archived=False)
        GoalFactory(user=user, name="Archivado", is_archived=True)

        api_client.force_authenticate(user=user)
        response = api_client.get(LIST_URL)

        names = [g["name"] for g in response.json()]
        assert names == ["Activo"]

    def test_list_includes_archived_with_query_param(self, api_client, user):
        GoalFactory(user=user, name="Activo", is_archived=False)
        GoalFactory(user=user, name="Archivado", is_archived=True)

        api_client.force_authenticate(user=user)
        response = api_client.get(LIST_URL, {"include_archived": "true"})

        names = {g["name"] for g in response.json()}
        assert names == {"Activo", "Archivado"}

    def test_create_goal(self, api_client, user):
        api_client.force_authenticate(user=user)
        payload = {
            "name": "Vacaciones",
            "description": "A Cancún",
            "target_amount": "5000.00",
            "currency": "USD",
            "target_date": "2026-12-01",
            "icon": "plane",
            "color": "#1890FF",
        }
        response = api_client.post(LIST_URL, payload, format="json")

        assert response.status_code == status.HTTP_201_CREATED
        data = response.json()
        assert data["name"] == "Vacaciones"
        assert Decimal(data["target_amount"]) == Decimal("5000.00")
        assert Decimal(data["current_amount"]) == Decimal("0")  # arranca en 0
        assert data["is_completed"] is False
        assert data["linked_account"] is None

    def test_create_with_linked_account(self, api_client, user, savings_account):
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL,
            {
                "name": "Vacaciones",
                "target_amount": "5000.00",
                "currency": "USD",
                "linked_account": savings_account.id,
            },
            format="json",
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert response.json()["linked_account"]["id"] == savings_account.id

    def test_cannot_link_other_users_account(
        self, api_client, user, other_user
    ):
        other_account = AccountFactory(user=other_user, currency="USD")
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL,
            {
                "name": "Test",
                "target_amount": "100.00",
                "currency": "USD",
                "linked_account": other_account.id,
            },
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "linked_account" in response.data

    def test_create_ignores_client_provided_current_amount(self, api_client, user):
        """`current_amount` no está en los fields del create serializer."""
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL,
            {
                "name": "Test",
                "target_amount": "100.00",
                "currency": "USD",
                "current_amount": "9999",  # intento de truco
            },
            format="json",
        )
        assert response.status_code == status.HTTP_201_CREATED
        assert Decimal(response.json()["current_amount"]) == Decimal("0")


# =============================================================================
# Validaciones de create / update
# =============================================================================


@pytest.mark.django_db
class TestGoalValidations:
    def test_rejects_zero_target_amount(self, api_client, user):
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL,
            {"name": "X", "target_amount": "0", "currency": "USD"},
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "target_amount" in response.data

    def test_rejects_invalid_currency(self, api_client, user):
        api_client.force_authenticate(user=user)
        for bad in ["usd", "US", "USDD"]:
            response = api_client.post(
                LIST_URL,
                {"name": "X", "target_amount": "100", "currency": bad},
                format="json",
            )
            assert response.status_code == status.HTTP_400_BAD_REQUEST
            assert "currency" in response.data

    def test_rejects_invalid_color(self, api_client, user):
        api_client.force_authenticate(user=user)
        response = api_client.post(
            LIST_URL,
            {
                "name": "X",
                "target_amount": "100",
                "currency": "USD",
                "color": "rojo",
            },
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "color" in response.data


# =============================================================================
# Detail / PATCH / DELETE
# =============================================================================


@pytest.mark.django_db
class TestGoalDetail:
    def test_get_returns_own_goal(self, api_client, user):
        goal = GoalFactory(user=user)
        api_client.force_authenticate(user=user)
        response = api_client.get(detail_url(goal.id))
        assert response.status_code == status.HTTP_200_OK

    def test_get_returns_404_for_other_user(
        self, api_client, user, other_user
    ):
        goal = GoalFactory(user=user)
        api_client.force_authenticate(user=other_user)
        response = api_client.get(detail_url(goal.id))
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_patch_updates_name_and_target(self, api_client, user):
        goal = GoalFactory(
            user=user, name="Old", target_amount=Decimal("100")
        )
        api_client.force_authenticate(user=user)
        response = api_client.patch(
            detail_url(goal.id),
            {"name": "New", "target_amount": "500.00"},
            format="json",
        )
        assert response.status_code == status.HTTP_200_OK
        goal.refresh_from_db()
        assert goal.name == "New"
        assert goal.target_amount == Decimal("500.00")

    def test_patch_ignores_client_provided_current_amount(
        self, api_client, user
    ):
        goal = GoalFactory(user=user, current_amount=Decimal("100"))
        api_client.force_authenticate(user=user)
        response = api_client.patch(
            detail_url(goal.id),
            {"current_amount": "9999"},
            format="json",
        )
        assert response.status_code == status.HTTP_200_OK
        goal.refresh_from_db()
        assert goal.current_amount == Decimal("100")  # no cambió

    def test_delete_archives_goal(self, api_client, user):
        goal = GoalFactory(user=user, is_archived=False)
        api_client.force_authenticate(user=user)
        response = api_client.delete(detail_url(goal.id))
        assert response.status_code == status.HTTP_204_NO_CONTENT
        goal.refresh_from_db()
        assert goal.is_archived is True
        # El registro sigue en la BD
        assert Goal.objects.filter(pk=goal.id).exists()

    def test_patch_can_unarchive(self, api_client, user):
        goal = GoalFactory(user=user, is_archived=True)
        api_client.force_authenticate(user=user)
        response = api_client.patch(
            detail_url(goal.id), {"is_archived": False}, format="json"
        )
        assert response.status_code == status.HTTP_200_OK
        goal.refresh_from_db()
        assert goal.is_archived is False


# =============================================================================
# Contribuciones: atomic balance updates (el corazón del módulo)
# =============================================================================


@pytest.mark.django_db
class TestGoalContributions:
    def test_add_contribution_via_api_updates_current_amount(
        self, api_client, user, today
    ):
        goal = GoalFactory(
            user=user, target_amount=Decimal("1000"), current_amount=Decimal("0")
        )
        api_client.force_authenticate(user=user)

        response = api_client.post(
            contributions_url(goal.id),
            {"amount": "200.00", "date": today.isoformat(), "note": "Bono"},
            format="json",
        )

        assert response.status_code == status.HTTP_201_CREATED
        goal.refresh_from_db()
        assert goal.current_amount == Decimal("200.00")
        # El response del aporte trae los campos básicos
        assert Decimal(response.json()["amount"]) == Decimal("200.00")
        assert response.json()["note"] == "Bono"

    def test_multiple_contributions_accumulate(self, user, today):
        goal = GoalFactory(
            user=user, target_amount=Decimal("1000"), current_amount=Decimal("0")
        )
        for amount in ("100", "150", "50"):
            add_contribution(
                goal=goal,
                data=GoalContributionCreateDTO(
                    amount=Decimal(amount), date=today
                ),
            )
        goal.refresh_from_db()
        assert goal.current_amount == Decimal("300.00")

    def test_delete_contribution_reverses_amount(self, user, today):
        goal = GoalFactory(
            user=user, target_amount=Decimal("1000"), current_amount=Decimal("0")
        )
        c1 = add_contribution(
            goal=goal,
            data=GoalContributionCreateDTO(amount=Decimal("200"), date=today),
        )
        add_contribution(
            goal=goal,
            data=GoalContributionCreateDTO(amount=Decimal("100"), date=today),
        )
        goal.refresh_from_db()
        assert goal.current_amount == Decimal("300.00")

        delete_contribution(c1)
        goal.refresh_from_db()
        assert goal.current_amount == Decimal("100.00")

    def test_delete_contribution_via_api(self, api_client, user, today):
        goal = GoalFactory(user=user, current_amount=Decimal("0"))
        contribution = add_contribution(
            goal=goal,
            data=GoalContributionCreateDTO(amount=Decimal("300"), date=today),
        )
        api_client.force_authenticate(user=user)
        response = api_client.delete(
            contribution_detail_url(goal.id, contribution.id)
        )

        assert response.status_code == status.HTTP_204_NO_CONTENT
        goal.refresh_from_db()
        assert goal.current_amount == Decimal("0")
        assert not GoalContribution.objects.filter(pk=contribution.id).exists()

    def test_list_contributions_ordered_by_date_desc(
        self, api_client, user, today
    ):
        goal = GoalFactory(user=user)
        # Creamos directo con la factory (no actualiza current_amount, ok para test de listado)
        GoalContributionFactory(
            goal=goal, amount=Decimal("100"), date=today - timedelta(days=10)
        )
        GoalContributionFactory(
            goal=goal, amount=Decimal("200"), date=today
        )
        GoalContributionFactory(
            goal=goal, amount=Decimal("150"), date=today - timedelta(days=5)
        )

        api_client.force_authenticate(user=user)
        response = api_client.get(contributions_url(goal.id))
        amounts = [Decimal(c["amount"]) for c in response.json()]
        assert amounts == [Decimal("200"), Decimal("150"), Decimal("100")]

    def test_add_contribution_rejects_zero_amount(
        self, api_client, user, today
    ):
        goal = GoalFactory(user=user)
        api_client.force_authenticate(user=user)
        response = api_client.post(
            contributions_url(goal.id),
            {"amount": "0", "date": today.isoformat()},
            format="json",
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "amount" in response.data

    def test_add_contribution_to_other_users_goal_returns_404(
        self, api_client, user, other_user, today
    ):
        goal = GoalFactory(user=user)
        api_client.force_authenticate(user=other_user)
        response = api_client.post(
            contributions_url(goal.id),
            {"amount": "100", "date": today.isoformat()},
            format="json",
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_other_users_contribution_returns_404(
        self, api_client, user, other_user, today
    ):
        goal = GoalFactory(user=user)
        contribution = add_contribution(
            goal=goal,
            data=GoalContributionCreateDTO(amount=Decimal("100"), date=today),
        )
        api_client.force_authenticate(user=other_user)
        response = api_client.delete(
            contribution_detail_url(goal.id, contribution.id)
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND
        # El aporte no se borró
        assert GoalContribution.objects.filter(pk=contribution.id).exists()

    def test_recompute_fixes_drift(self, user, today):
        """Si por algún motivo `current_amount` derivó, el recompute lo arregla."""
        goal = GoalFactory(user=user, current_amount=Decimal("0"))
        add_contribution(
            goal=goal,
            data=GoalContributionCreateDTO(amount=Decimal("100"), date=today),
        )
        # Forzamos drift
        goal.current_amount = Decimal("99999")
        goal.save(update_fields=["current_amount"])

        recompute_goal_current_amount(goal)
        goal.refresh_from_db()
        assert goal.current_amount == Decimal("100.00")


# =============================================================================
# Stats: percent / remaining / monthly_pace_needed / on_track
# =============================================================================


@pytest.mark.django_db
class TestGoalStats:
    def test_percent_completed_basic(self, user):
        goal = GoalFactory(
            user=user,
            target_amount=Decimal("1000"),
            current_amount=Decimal("250"),
        )
        stats = compute_goal_stats(goal)
        assert stats["percent_completed"] == Decimal("25.00")
        assert stats["remaining"] == Decimal("750")
        assert stats["is_completed"] is False

    def test_percent_completed_caps_at_100(self, user):
        """Si current > target, percent se capa a 100 (no overshoot en el radial)."""
        goal = GoalFactory(
            user=user,
            target_amount=Decimal("1000"),
            current_amount=Decimal("1500"),
        )
        stats = compute_goal_stats(goal)
        assert stats["percent_completed"] == Decimal("100.00")
        assert stats["remaining"] == Decimal("0")  # clamped
        assert stats["is_completed"] is True

    def test_no_target_date_means_no_pace_or_on_track(self, user):
        goal = GoalFactory(
            user=user,
            target_amount=Decimal("1000"),
            current_amount=Decimal("100"),
            target_date=None,
        )
        stats = compute_goal_stats(goal)
        assert stats["monthly_pace_needed"] is None
        assert stats["months_remaining"] is None
        assert stats["on_track"] is None

    def test_monthly_pace_needed_with_target_date(self, user, today):
        # 10 meses para juntar 1000, faltan 800 → 80/mes
        future = today + timedelta(days=305)  # ~10 meses
        goal = GoalFactory(
            user=user,
            target_amount=Decimal("1000"),
            current_amount=Decimal("200"),
            target_date=future,
        )
        stats = compute_goal_stats(goal)
        # Aproximadamente 80 — chequeo loose porque depende de días/mes
        assert stats["monthly_pace_needed"] is not None
        assert Decimal("70") < stats["monthly_pace_needed"] < Decimal("90")

    def test_pace_is_zero_when_completed(self, user, today):
        future = today + timedelta(days=180)
        goal = GoalFactory(
            user=user,
            target_amount=Decimal("100"),
            current_amount=Decimal("100"),
            target_date=future,
        )
        stats = compute_goal_stats(goal)
        assert stats["monthly_pace_needed"] == Decimal("0.00")
        assert stats["is_completed"] is True
        assert stats["on_track"] is True

    def test_pace_equals_remaining_when_target_date_passed(self, user, today):
        """target_date en el pasado y no completado → necesitás todo ya."""
        past = today - timedelta(days=30)
        goal = GoalFactory(
            user=user,
            target_amount=Decimal("1000"),
            current_amount=Decimal("400"),
            target_date=past,
        )
        stats = compute_goal_stats(goal)
        assert stats["months_remaining"] == Decimal("0.00")
        # remaining=600, pace=remaining (lo necesitás ahora)
        assert stats["monthly_pace_needed"] == Decimal("600.00")
        assert stats["on_track"] is False


# =============================================================================
# Response del endpoint incluye los campos calculados
# =============================================================================


@pytest.mark.django_db
class TestGoalEndpointComputed:
    def test_get_includes_stats(self, api_client, user, today):
        goal = GoalFactory(
            user=user,
            target_amount=Decimal("1000"),
            current_amount=Decimal("250"),
            target_date=None,
        )
        api_client.force_authenticate(user=user)
        response = api_client.get(detail_url(goal.id))
        data = response.json()
        assert Decimal(data["percent_completed"]) == Decimal("25.00")
        assert Decimal(data["remaining"]) == Decimal("750.00")
        assert data["is_completed"] is False
        assert data["months_remaining"] is None
        assert data["monthly_pace_needed"] is None
        assert data["on_track"] is None
