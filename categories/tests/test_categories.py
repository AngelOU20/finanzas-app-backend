import pytest
from django.urls import reverse_lazy
from rest_framework import status

from categories.defaults import DEFAULT_CATEGORIES
from categories.factories import CategoryFactory
from categories.models import Category
from users.factories import UserFactory


@pytest.mark.django_db
class TestCategoryListCreate:
    """Tests para GET / POST /api/v0/categories/."""

    url = reverse_lazy("category_list_create")

    def test_requires_authentication(self, api_client):
        response = api_client.get(self.url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_list_returns_only_own_categories(self, api_client):
        """Un usuario no debe ver las categorías de otro."""
        me = UserFactory()
        other = UserFactory()
        # `me` ya tiene los defaults sembrados por el signal — los borramos para aislar
        Category.objects.filter(user=me).delete()
        Category.objects.filter(user=other).delete()

        mine = CategoryFactory(user=me, name="Mía", kind=Category.Kind.EXPENSE)
        CategoryFactory(user=other, name="Ajena", kind=Category.Kind.EXPENSE)

        api_client.force_authenticate(user=me)
        response = api_client.get(self.url)

        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert len(data) == 1
        assert data[0]["id"] == mine.id

    def test_list_filters_by_kind(self, api_client):
        user = UserFactory()
        Category.objects.filter(user=user).delete()

        CategoryFactory(user=user, name="Gasto 1", kind=Category.Kind.EXPENSE)
        CategoryFactory(user=user, name="Gasto 2", kind=Category.Kind.EXPENSE)
        CategoryFactory(user=user, name="Ingreso 1", kind=Category.Kind.INCOME)

        api_client.force_authenticate(user=user)

        response = api_client.get(self.url, {"kind": "EXPENSE"})
        assert response.status_code == status.HTTP_200_OK
        assert len(response.json()) == 2
        assert all(c["kind"] == "EXPENSE" for c in response.json())

        response = api_client.get(self.url, {"kind": "INCOME"})
        assert len(response.json()) == 1
        assert response.json()[0]["name"] == "Ingreso 1"

    def test_list_rejects_invalid_kind(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        response = api_client.get(self.url, {"kind": "INVALID"})

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "kind" in response.data

    def test_create_category(self, api_client):
        user = UserFactory()
        Category.objects.filter(user=user).delete()
        api_client.force_authenticate(user=user)

        payload = {
            "name": "Café",
            "kind": "EXPENSE",
            "icon": "cup",
            "color": "#8B4513",
        }
        response = api_client.post(self.url, payload, format="json")

        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["name"] == "Café"
        assert response.data["kind"] == "EXPENSE"
        assert response.data["icon"] == "cup"
        assert response.data["color"] == "#8B4513"
        assert "id" in response.data

        created = Category.objects.get(pk=response.data["id"])
        assert created.user == user

    def test_create_rejects_duplicate_name_and_kind(self, api_client):
        user = UserFactory()
        # El signal ya creó "Comida" como default — la usamos para verificar
        # el rechazo del duplicado sin tener que crear otra.
        assert user.categories.filter(
            name="Comida", kind=Category.Kind.EXPENSE
        ).exists()
        api_client.force_authenticate(user=user)

        response = api_client.post(
            self.url,
            {"name": "Comida", "kind": "EXPENSE"},
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "name" in response.data

    def test_create_allows_same_name_different_kind(self, api_client):
        """'Préstamo' puede existir como ingreso y como gasto."""
        user = UserFactory()
        CategoryFactory(user=user, name="Préstamo", kind=Category.Kind.EXPENSE)
        api_client.force_authenticate(user=user)

        response = api_client.post(
            self.url,
            {"name": "Préstamo", "kind": "INCOME"},
            format="json",
        )

        assert response.status_code == status.HTTP_201_CREATED

    def test_create_rejects_invalid_color(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        response = api_client.post(
            self.url,
            {"name": "Test", "kind": "EXPENSE", "color": "rojo"},
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "color" in response.data


@pytest.mark.django_db
class TestCategoryDetail:
    """Tests para GET / PATCH / DELETE /api/v0/categories/<id>/."""

    def url(self, pk: int) -> str:
        return reverse_lazy("category_detail", kwargs={"pk": pk})

    def test_get_returns_own_category(self, api_client):
        user = UserFactory()
        # Aprovechamos el "Comida" creado por el signal en lugar de duplicarlo
        category = user.categories.get(name="Comida", kind=Category.Kind.EXPENSE)
        api_client.force_authenticate(user=user)

        response = api_client.get(self.url(category.id))

        assert response.status_code == status.HTTP_200_OK
        assert response.data["name"] == "Comida"

    def test_get_returns_404_for_other_users_category(self, api_client):
        """Ver la categoría de otro debe ser 404, no 403 (no filtrar info)."""
        owner = UserFactory()
        intruder = UserFactory()
        category = CategoryFactory(user=owner)

        api_client.force_authenticate(user=intruder)
        response = api_client.get(self.url(category.id))

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_patch_updates_fields(self, api_client):
        user = UserFactory()
        category = CategoryFactory(user=user, name="Viejo", color="#000000")
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            self.url(category.id),
            {"name": "Nuevo", "color": "#FF6B6B"},
            format="json",
        )

        assert response.status_code == status.HTTP_200_OK
        category.refresh_from_db()
        assert category.name == "Nuevo"
        assert category.color == "#FF6B6B"

    def test_patch_rejects_duplicate_on_rename(self, api_client):
        user = UserFactory()
        CategoryFactory(user=user, name="Existente", kind=Category.Kind.EXPENSE)
        target = CategoryFactory(user=user, name="A renombrar", kind=Category.Kind.EXPENSE)
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            self.url(target.id),
            {"name": "Existente"},
            format="json",
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        target.refresh_from_db()
        assert target.name == "A renombrar"

    def test_patch_other_users_category_returns_404(self, api_client):
        owner = UserFactory()
        intruder = UserFactory()
        category = CategoryFactory(user=owner)

        api_client.force_authenticate(user=intruder)
        response = api_client.patch(self.url(category.id), {"name": "Hack"}, format="json")

        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_delete_removes_own_category(self, api_client):
        user = UserFactory()
        category = CategoryFactory(user=user)
        api_client.force_authenticate(user=user)

        response = api_client.delete(self.url(category.id))

        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert not Category.objects.filter(pk=category.id).exists()

    def test_delete_other_users_category_returns_404(self, api_client):
        owner = UserFactory()
        intruder = UserFactory()
        category = CategoryFactory(user=owner)

        api_client.force_authenticate(user=intruder)
        response = api_client.delete(self.url(category.id))

        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert Category.objects.filter(pk=category.id).exists()


@pytest.mark.django_db
class TestDefaultCategoriesOnSignup:
    """Verifica que el signal post_save crea defaults para nuevos usuarios."""

    def test_signal_seeds_defaults_for_new_user(self):
        user = UserFactory()
        names = set(user.categories.values_list("name", flat=True))
        expected = {entry["name"] for entry in DEFAULT_CATEGORIES}
        assert expected.issubset(names)

    def test_seed_includes_both_kinds(self):
        user = UserFactory()
        kinds = set(user.categories.values_list("kind", flat=True))
        assert "INCOME" in kinds
        assert "EXPENSE" in kinds

    def test_seed_is_idempotent(self):
        """Llamar create_default_categories dos veces no debe crear duplicados."""
        from categories.services import create_default_categories

        user = UserFactory()
        initial_count = user.categories.count()

        create_default_categories(user)
        assert user.categories.count() == initial_count
