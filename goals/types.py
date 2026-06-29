from dataclasses import dataclass
from datetime import date as date_cls
from decimal import Decimal
from typing import Optional

from accounts.models import Account


@dataclass
class GoalCreateDTO:
    """DTO para crear un objetivo desde la capa de servicios."""

    name: str
    target_amount: Decimal
    currency: str
    description: str = ""
    target_date: Optional[date_cls] = None
    icon: str = ""
    color: str = ""
    linked_account: Optional[Account] = None


@dataclass
class GoalContributionCreateDTO:
    """DTO para crear un aporte hacia un objetivo."""

    amount: Decimal
    date: date_cls
    note: str = ""
