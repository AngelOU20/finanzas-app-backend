from decimal import Decimal

import factory

from users.factories import UserFactory

from .models import Account


class AccountFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Account

    user = factory.SubFactory(UserFactory)
    name = factory.Sequence(lambda n: f"Cuenta {n}")
    type = Account.Type.BANK
    currency = "USD"
    initial_balance = Decimal("0.00")
    current_balance = Decimal("0.00")
    credit_limit = None
    statement_day = None
    payment_due_day = None
    icon = "wallet"
    color = "#52C41A"
    is_archived = False
