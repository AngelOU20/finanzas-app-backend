from datetime import date
from decimal import Decimal

import factory

from accounts.factories import AccountFactory
from users.factories import UserFactory

from .models import Transaction


class TransactionFactory(factory.django.DjangoModelFactory):
    """
    Factory base. Por defecto crea una transacción de tipo EXPENSE sin
    categoría (cuidado: a nivel modelo no falla pero a nivel serializer sí).
    Los tests que necesitan coherencia con `kind` deben pasar `category=`
    explícitamente o usar las subfactories.

    Nota: esta factory NO toca balances — bypassea el service. Es para
    construir transacciones rápidamente en tests que verifican otras cosas
    (filtros, listings, ownership). Para tests que verifican impacto de
    balances usá los services directamente.
    """

    class Meta:
        model = Transaction

    user = factory.SubFactory(UserFactory)
    account = factory.SubFactory(
        AccountFactory, user=factory.SelfAttribute("..user")
    )
    to_account = None
    category = None
    kind = Transaction.Kind.EXPENSE
    amount = Decimal("100.00")
    date = factory.LazyFunction(date.today)
    description = ""
    tags = factory.LazyFunction(list)
