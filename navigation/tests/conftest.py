import pytest
from rest_framework.test import APIClient


@pytest.fixture
def api_client():
    """Cliente HTTP para tests del endpoint /menu/."""
    return APIClient()


@pytest.fixture(autouse=True)
def disable_throttling(settings):
    """
    Eleva los rates de throttling a valores que nunca se alcanzan en tests
    (mismo patrón que users/tests/conftest.py).
    """
    settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {
        "anon": "10000/min",
        "user": "10000/min",
        "login_attempts": "10000/min",
        "register_attempts": "10000/min",
    }
