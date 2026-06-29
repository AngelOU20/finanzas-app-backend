from datetime import date
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from accounts.factories import AccountFactory
from categories.models import Category
from users.factories import UserFactory


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture(autouse=True)
def disable_throttling(settings):
    settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {
        "anon": "10000/min",
        "user": "10000/min",
        "login_attempts": "10000/min",
        "register_attempts": "10000/min",
    }


@pytest.fixture
def user(db):
    """Usuario con sus categorías default ya sembradas por el signal."""
    return UserFactory()


@pytest.fixture
def other_user(db):
    return UserFactory()


@pytest.fixture
def bank_account(user):
    return AccountFactory(
        user=user,
        name="Cuenta ARS",
        currency="ARS",
        initial_balance=Decimal("0"),
        current_balance=Decimal("0"),
    )


@pytest.fixture
def savings_account(user):
    return AccountFactory(
        user=user,
        name="Ahorro ARS",
        currency="ARS",
        initial_balance=Decimal("0"),
        current_balance=Decimal("0"),
    )


@pytest.fixture
def usd_account(user):
    return AccountFactory(
        user=user,
        name="USD Wallet",
        currency="USD",
        initial_balance=Decimal("0"),
        current_balance=Decimal("0"),
    )


@pytest.fixture
def expense_category(user):
    """`Comida` sembrada por el signal."""
    return user.categories.get(name="Comida", kind=Category.Kind.EXPENSE)


@pytest.fixture
def income_category(user):
    """`Salario` sembrada por el signal."""
    return user.categories.get(name="Salario", kind=Category.Kind.INCOME)


@pytest.fixture
def today():
    return date.today()
