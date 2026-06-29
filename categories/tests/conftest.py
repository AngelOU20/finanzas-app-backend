import pytest
from rest_framework.test import APIClient


@pytest.fixture
def api_client():
    """Cliente HTTP para tests de /api/v0/categories/."""
    return APIClient()


@pytest.fixture(autouse=True)
def disable_throttling(settings):
    """Eleva los rates a valores inalcanzables para los tests."""
    settings.REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {
        "anon": "10000/min",
        "user": "10000/min",
        "login_attempts": "10000/min",
        "register_attempts": "10000/min",
    }
