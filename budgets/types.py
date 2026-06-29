from dataclasses import dataclass
from decimal import Decimal

from categories.models import Category

from .models import Budget


@dataclass
class BudgetCreateDTO:
    """DTO para crear un presupuesto desde la capa de servicios."""

    category: Category
    amount: Decimal
    currency: str
    warning_threshold: int = 80
    period_type: str = Budget.PeriodType.MONTHLY
    is_active: bool = True
