from datetime import date as date_cls
from decimal import Decimal
from typing import Optional

from django.db import transaction as db_transaction
from django.db.models import QuerySet, Sum

from users.models import User

from .models import Goal, GoalContribution
from .types import GoalContributionCreateDTO, GoalCreateDTO

# Días promedio por mes en el calendario gregoriano (365.25 / 12).
# Lo usamos para convertir días en "meses" en los cálculos de ritmo.
_AVG_DAYS_PER_MONTH = Decimal("30.4375")


# --- CRUD de Goal ---


def list_user_goals(
    user: User, *, include_archived: bool = False
) -> QuerySet[Goal]:
    qs = Goal.objects.filter(user=user).select_related("linked_account")
    if not include_archived:
        qs = qs.filter(is_archived=False)
    return qs


def create_goal(*, user: User, data: GoalCreateDTO) -> Goal:
    return Goal.objects.create(
        user=user,
        name=data.name,
        description=data.description,
        target_amount=data.target_amount,
        currency=data.currency,
        target_date=data.target_date,
        icon=data.icon,
        color=data.color,
        linked_account=data.linked_account,
        # `current_amount` arranca en 0; se actualiza con aportes
    )


def update_goal(goal: Goal, **fields) -> Goal:
    """
    Actualiza campos de un objetivo. `current_amount` NO debe llegar acá
    (el serializer lo marca read-only); cambia solo vía aportes.
    """
    if not fields:
        return goal
    for field, value in fields.items():
        setattr(goal, field, value)
    goal.save(update_fields=list(fields.keys()) + ["updated_at"])
    return goal


def archive_goal(goal: Goal) -> Goal:
    """Soft-delete: idempotente."""
    goal.is_archived = True
    goal.save(update_fields=["is_archived", "updated_at"])
    return goal


# --- Aportes (Contribution) con manejo atómico de current_amount ---


@db_transaction.atomic
def add_contribution(
    *, goal: Goal, data: GoalContributionCreateDTO
) -> GoalContribution:
    """
    Agrega un aporte y suma el monto al `current_amount` del objetivo de
    forma atómica. Lockeamos el objetivo con `select_for_update` para evitar
    races cuando llegan aportes concurrentes.
    """
    locked_goal = Goal.objects.select_for_update().get(pk=goal.pk)

    contribution = GoalContribution.objects.create(
        goal=locked_goal,
        amount=data.amount,
        date=data.date,
        note=data.note,
    )

    locked_goal.current_amount = locked_goal.current_amount + data.amount
    locked_goal.save(update_fields=["current_amount", "updated_at"])

    # Refrescar el objeto del caller para que vea el nuevo current_amount
    goal.current_amount = locked_goal.current_amount
    return contribution


@db_transaction.atomic
def delete_contribution(contribution: GoalContribution) -> None:
    """Borra un aporte y revierte su impacto en `current_amount`."""
    locked_goal = Goal.objects.select_for_update().get(pk=contribution.goal_id)
    locked_goal.current_amount = locked_goal.current_amount - contribution.amount
    locked_goal.save(update_fields=["current_amount", "updated_at"])
    contribution.delete()


def list_goal_contributions(goal: Goal) -> QuerySet[GoalContribution]:
    return GoalContribution.objects.filter(goal=goal)


def recompute_goal_current_amount(goal: Goal) -> Goal:
    """
    Recalcula `current_amount` desde cero (suma de aportes). Usar solo para
    reconciliación manual si los balances derivaron. La operatoria normal
    es vía add/delete contribution con deltas incrementales.
    """
    total = (
        GoalContribution.objects.filter(goal=goal).aggregate(s=Sum("amount"))["s"]
        or Decimal("0")
    )
    goal.current_amount = total
    goal.save(update_fields=["current_amount", "updated_at"])
    return goal


# --- Cálculos derivados (no persisten) ---


def _months_between(start: date_cls, end: date_cls) -> Decimal:
    """Devuelve la cantidad aproximada de meses entre dos fechas (≥ 0)."""
    if end <= start:
        return Decimal("0")
    days = (end - start).days
    return Decimal(days) / _AVG_DAYS_PER_MONTH


def compute_goal_stats(goal: Goal, *, as_of: Optional[date_cls] = None) -> dict:
    """
    Calcula los campos derivados del objetivo:
      - is_completed: bool
      - remaining: Decimal (clamped a 0)
      - percent_completed: Decimal (clamped a 100)
      - months_remaining: Decimal | None (None si no hay target_date)
      - monthly_pace_needed: Decimal | None (None si no hay target_date)
      - on_track: bool | None (None si no hay target_date)

    `on_track` se evalúa de forma lineal: cuánto debería tener acumulado a esta
    altura si el ahorro fuera parejo desde `created_at` hasta `target_date`.
    """
    as_of = as_of or date_cls.today()

    is_completed = goal.current_amount >= goal.target_amount
    remaining_raw = goal.target_amount - goal.current_amount
    remaining = remaining_raw if remaining_raw > 0 else Decimal("0")

    # target_amount > 0 está garantizado por el validator
    percent_raw = (goal.current_amount / goal.target_amount) * Decimal("100")
    percent_capped = min(percent_raw, Decimal("100"))
    percent_completed = percent_capped.quantize(Decimal("0.01"))

    months_remaining: Optional[Decimal] = None
    monthly_pace_needed: Optional[Decimal] = None
    on_track: Optional[bool] = None

    if goal.target_date is not None:
        months_remaining = _months_between(as_of, goal.target_date).quantize(
            Decimal("0.01")
        )

        if is_completed:
            monthly_pace_needed = Decimal("0.00")
        elif months_remaining > 0:
            monthly_pace_needed = (remaining / months_remaining).quantize(
                Decimal("0.01")
            )
        else:
            # target_date pasó y no completaste: necesitás todo lo que falta YA
            monthly_pace_needed = remaining.quantize(Decimal("0.01"))

        # Progreso lineal esperado a esta altura
        created_date = goal.created_at.date()
        total_months = _months_between(created_date, goal.target_date)
        if is_completed:
            on_track = True
        elif total_months <= 0:
            # Objetivo creado en o después de su target_date — degenerado
            on_track = is_completed
        else:
            elapsed = min(_months_between(created_date, as_of), total_months)
            expected_by_now = goal.target_amount * (elapsed / total_months)
            on_track = goal.current_amount >= expected_by_now

    return {
        "is_completed": is_completed,
        "remaining": remaining,
        "percent_completed": percent_completed,
        "months_remaining": months_remaining,
        "monthly_pace_needed": monthly_pace_needed,
        "on_track": on_track,
    }
