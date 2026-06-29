import pytest
from django.urls import reverse_lazy
from rest_framework import status

from navigation.factories import MenuItemFactory, MenuSectionFactory
from navigation.models import MenuItem, MenuSection
from users.factories import UserFactory
from users.models import User


@pytest.fixture
def clean_menu(db):
    """
    Limpia el menú sembrado por la migración 0002 para que cada test
    arme su propio escenario controlado. Tests que quieren verificar la
    semilla pueden no usar este fixture.
    """
    MenuItem.objects.all().delete()
    MenuSection.objects.all().delete()


@pytest.mark.django_db
class TestMenuEndpoint:
    """Tests para GET /api/v0/menu/"""

    url = reverse_lazy("menu")

    def test_requires_authentication(self, api_client):
        response = api_client.get(self.url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_returns_seeded_menu_for_authenticated_user(self, api_client):
        """
        Verifica que la migración 0002 sembró el menú esperado y que el
        endpoint lo devuelve para un usuario USER (que ve todo en el seed).
        """
        user = UserFactory()
        api_client.force_authenticate(user=user)

        response = api_client.get(self.url)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        # Debe haber al menos las 2 secciones del seed
        subheaders = [s["subheader"] for s in data]
        assert "General" in subheaders
        assert "Finanzas" in subheaders

        # En "Finanzas" debe estar Transacciones con sus 2 hijos
        finanzas = next(s for s in data if s["subheader"] == "Finanzas")
        transacciones = next(
            i for i in finanzas["items"] if i["title"] == "Transacciones"
        )
        assert "children" in transacciones
        child_titles = [c["title"] for c in transacciones["children"]]
        assert child_titles == ["Listado", "Nueva"]

    def test_omits_optional_empty_fields(self, api_client, clean_menu):
        """
        Cuando caption/info/disabled/children están vacíos, no deben aparecer
        en la respuesta (response esparsa para matchear el contrato del front).
        """
        section = MenuSectionFactory(subheader="Test")
        MenuItemFactory(
            section=section,
            title="Solo",
            path="/solo",
            icon="home",
            # sin caption, info, disabled ni hijos
        )

        user = UserFactory()
        api_client.force_authenticate(user=user)

        response = api_client.get(self.url)
        assert response.status_code == status.HTTP_200_OK

        item = response.json()[0]["items"][0]
        assert set(item.keys()) == {"title", "path", "icon"}

    def test_includes_optional_fields_when_set(self, api_client, clean_menu):
        section = MenuSectionFactory(subheader="Test")
        MenuItemFactory(
            section=section,
            title="Full",
            path="/full",
            icon="wallet",
            caption="extra",
            info="+5",
            disabled=True,
        )

        user = UserFactory()
        api_client.force_authenticate(user=user)

        response = api_client.get(self.url)
        item = response.json()[0]["items"][0]

        assert item["caption"] == "extra"
        assert item["info"] == "+5"
        assert item["disabled"] is True

    def test_filters_items_by_role(self, api_client, clean_menu):
        """
        Un USER no debe ver items marcados como solo ADMIN, y viceversa.
        """
        section = MenuSectionFactory(subheader="Mix")
        MenuItemFactory(
            section=section,
            title="Para todos",
            path="/all",
            icon="home",
            visible_to_roles=[User.Role.ADMIN.value, User.Role.USER.value],
            order=0,
        )
        MenuItemFactory(
            section=section,
            title="Solo Admin",
            path="/admin-only",
            icon="user",
            visible_to_roles=[User.Role.ADMIN.value],
            order=1,
        )

        user = UserFactory(role=User.Role.USER)
        api_client.force_authenticate(user=user)
        response = api_client.get(self.url)
        titles = [i["title"] for i in response.json()[0]["items"]]
        assert titles == ["Para todos"]

        admin = UserFactory(role=User.Role.ADMIN)
        api_client.force_authenticate(user=admin)
        response = api_client.get(self.url)
        titles = [i["title"] for i in response.json()[0]["items"]]
        assert titles == ["Para todos", "Solo Admin"]

    def test_section_with_no_visible_items_is_omitted(self, api_client, clean_menu):
        """Si todos los items de una sección quedan filtrados, la sección no aparece."""
        section = MenuSectionFactory(subheader="Solo Admins")
        MenuItemFactory(
            section=section,
            title="Admin only",
            path="/admin-only",
            visible_to_roles=[User.Role.ADMIN.value],
        )

        user = UserFactory(role=User.Role.USER)
        api_client.force_authenticate(user=user)
        response = api_client.get(self.url)

        subheaders = [s["subheader"] for s in response.json()]
        assert "Solo Admins" not in subheaders

    def test_invisible_children_are_filtered(self, api_client, clean_menu):
        """
        Los children que no son visibles para el rol del usuario se filtran,
        pero el padre sigue apareciendo si él sí es visible.
        """
        section = MenuSectionFactory(subheader="Test")
        parent = MenuItemFactory(
            section=section,
            title="Padre",
            path="/p",
            visible_to_roles=[User.Role.ADMIN.value, User.Role.USER.value],
        )
        MenuItemFactory(
            section=section,
            parent=parent,
            title="Hijo USER",
            path="/p/user",
            visible_to_roles=[User.Role.USER.value],
            order=0,
        )
        MenuItemFactory(
            section=section,
            parent=parent,
            title="Hijo ADMIN",
            path="/p/admin",
            visible_to_roles=[User.Role.ADMIN.value],
            order=1,
        )

        user = UserFactory(role=User.Role.USER)
        api_client.force_authenticate(user=user)
        response = api_client.get(self.url)

        parent_payload = response.json()[0]["items"][0]
        child_titles = [c["title"] for c in parent_payload["children"]]
        assert child_titles == ["Hijo USER"]

    def test_respects_section_and_item_order(self, api_client, clean_menu):
        s_b = MenuSectionFactory(subheader="B", order=1)
        s_a = MenuSectionFactory(subheader="A", order=0)
        MenuItemFactory(section=s_b, title="Z", path="/z", order=0)
        MenuItemFactory(section=s_a, title="Beta", path="/beta", order=1)
        MenuItemFactory(section=s_a, title="Alpha", path="/alpha", order=0)

        user = UserFactory()
        api_client.force_authenticate(user=user)
        response = api_client.get(self.url)

        data = response.json()
        assert [s["subheader"] for s in data] == ["A", "B"]
        assert [i["title"] for i in data[0]["items"]] == ["Alpha", "Beta"]
