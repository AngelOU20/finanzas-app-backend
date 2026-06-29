from decimal import Decimal

import factory

from users.factories import UserFactory

from .models import Budget


class BudgetFactory(factory.django.DjangoModelFactory):
    """
    Factory base. El user trae sus categorías default sembradas por el signal,
    por lo que normalmente vamos a querer pasar `category=...` explícitamente
    en los tests para apuntar a una conocida.
    """

    class Meta:
        model = Budget

    user = factory.SubFactory(UserFactory)
    # `category` se debe pasar explícito en los tests (o usar las helpers de fixtures);
    # no asumimos defaults para evitar acoplamiento con el signal de categories.
    amount = Decimal("500.00")
    currency = "ARS"
    period_type = Budget.PeriodType.MONTHLY
    warning_threshold = 80
    is_active = True
