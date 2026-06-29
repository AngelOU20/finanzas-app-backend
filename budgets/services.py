from datetime import date as date_cls
from decimal import Decimal
from typing import Optional

from django.db.models import QuerySet, Sum

from transactions.models import Transaction
from users.models import User

from .models import Budget
from .types import BudgetCreateDTO


def parse_month(month: Optional[str]) -> tuple[int, int]:
    """
    Parsea 'YYYY-MM' a (year, month). Si `month` es None, devuelve el mes actual.
    El formato del string ya se valida en la view; acá asumimos válido.
    """
    if not month:
        today = date_cls.today()
        return today.year, today.month
    year_str, month_str = month.split("-")
    return int(year_str), int(month_str)


def compute_budget_status(budget: Budget, *, year: int, month: int) -> dict:
    """
    Calcula el consumo de un presupuesto para un mes específico.

    Cuenta transacciones EXPENSE del usuario, en la categoría del presupuesto,
    cuya cuenta esté en la misma moneda que el presupuesto, durante el mes dado.

    Devuelve un dict con `consumed`, `remaining`, `percent_used` (con 2 decimales,
    sin cap superior — puede dar >100 si está excedido) y `status` (string
    según `Budget.Status`).
    """
    consumed = Transaction.objects.filter(
        user=budget.user,
        category=budget.category,
        kind=Transaction.Kind.EXPENSE,
        account__currency=budget.currency,
        date__year=year,
        date__month=month,
    ).aggregate(total=Sum("amount"))["total"] or Decimal("0")

    remaining = budget.amount - consumed

    # amount > 0 está garantizado por el validator del modelo
    percent_raw = (consumed / budget.amount) * Decimal("100")
    percent_used = percent_raw.quantize(Decimal("0.01"))

    if percent_used >= Decimal("100"):
        status = Budget.Status.OVER
    elif percent_used >= Decimal(budget.warning_threshold):
        status = Budget.Status.WARNING
    else:
        status = Budget.Status.ON_TRACK

    return {
        "consumed": consumed,
        "remaining": remaining,
        "percent_used": percent_used,
        "status": status,
    }


def list_user_budgets(user: User, *, only_active: bool = False) -> QuerySet[Budget]:
    qs = Budget.objects.filter(user=user).select_related("category")
    if only_active:
        qs = qs.filter(is_active=True)
    return qs


def create_budget(*, user: User, data: BudgetCreateDTO) -> Budget:
    return Budget.objects.create(
        user=user,
        category=data.category,
        amount=data.amount,
        currency=data.currency,
        period_type=data.period_type,
        warning_threshold=data.warning_threshold,
        is_active=data.is_active,
    )


def update_budget(budget: Budget, **fields) -> Budget:
    if not fields:
        return budget
    for field, value in fields.items():
        setattr(budget, field, value)
    budget.save(update_fields=list(fields.keys()) + ["updated_at"])
    return budget


def delete_budget(budget: Budget) -> None:
    """Hard delete — un presupuesto es configuración, no historial."""
    budget.delete()


def list_budget_transactions(
    budget: Budget, *, year: int, month: int
) -> QuerySet[Transaction]:
    """
    Devuelve las transacciones que están "consumiendo" este presupuesto en el
    mes solicitado. Mismas reglas que `compute_budget_status`.
    """
    return (
        Transaction.objects.filter(
            user=budget.user,
            category=budget.category,
            kind=Transaction.Kind.EXPENSE,
            account__currency=budget.currency,
            date__year=year,
            date__month=month,
        )
        .select_related("account", "to_account", "category")
        .order_by("-date", "-created_at")
    )
