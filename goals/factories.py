from datetime import date, timedelta
from decimal import Decimal

import factory

from users.factories import UserFactory

from .models import Goal, GoalContribution


class GoalFactory(factory.django.DjangoModelFactory):
    """
    Factory base para objetivos. `current_amount` por default = 0, como en
    creación real. Los tests que necesitan un objetivo con aportes deben
    usar `add_contribution` para mantener la coherencia (o setear
    `current_amount` directo aceptando que no hay aportes en BD).
    """

    class Meta:
        model = Goal

    user = factory.SubFactory(UserFactory)
    name = factory.Sequence(lambda n: f"Objetivo {n}")
    description = ""
    target_amount = Decimal("1000.00")
    currency = "USD"
    current_amount = Decimal("0.00")
    target_date = None
    icon = "target"
    color = "#1890FF"
    linked_account = None
    is_archived = False


class GoalContributionFactory(factory.django.DjangoModelFactory):
    """
    Factory para aportes. CUIDADO: bypassea el service `add_contribution`, por
    lo que NO actualiza `goal.current_amount`. Útil para tests de listado o
    historial; para tests de impacto en `current_amount` usar el service.
    """

    class Meta:
        model = GoalContribution

    goal = factory.SubFactory(GoalFactory)
    amount = Decimal("100.00")
    date = factory.LazyFunction(lambda: date.today() - timedelta(days=1))
    note = ""
