from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Optional

from accounts.models import Account
from categories.models import Category

from .models import Transaction


@dataclass
class TransactionCreateDTO:
    """DTO para crear una transacción desde la capa de servicios."""

    account: Account
    kind: Transaction.Kind
    amount: Decimal
    date: date
    to_account: Optional[Account] = None
    category: Optional[Category] = None
    description: str = ""
    tags: list[str] = field(default_factory=list)
    is_hidden: bool = False
