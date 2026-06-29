from dataclasses import dataclass
from decimal import Decimal
from typing import Optional

from .models import Account


@dataclass
class AccountCreateDTO:
    """DTO para crear una cuenta desde la capa de servicios."""

    name: str
    type: Account.Type
    currency: str
    initial_balance: Decimal = Decimal("0")
    credit_limit: Optional[Decimal] = None
    statement_day: Optional[int] = None
    payment_due_day: Optional[int] = None
    icon: str = ""
    color: str = ""
