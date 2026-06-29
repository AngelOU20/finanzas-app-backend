from datetime import date
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from accounts.factories import AccountFactory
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
    return UserFactory()


@pytest.fixture
def other_user(db):
    return UserFactory()


@pytest.fixture
def savings_account(user):
    return AccountFactory(
        user=user,
        name="USD Savings",
        currency="USD",
        initial_balance=Decimal("0"),
        current_balance=Decimal("0"),
    )


@pytest.fixture
def today():
    return date.today()
