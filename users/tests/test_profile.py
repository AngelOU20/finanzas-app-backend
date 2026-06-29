import pytest
from django.urls import reverse_lazy
from rest_framework import status
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from users.factories import UserFactory


@pytest.mark.django_db
class TestMeProfile:
    """Tests para el endpoint /api/v0/users/me/ (GET y PATCH)."""

    url = reverse_lazy("me")

    def test_get_me_includes_avatar_field(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        response = api_client.get(self.url)

        assert response.status_code == status.HTTP_200_OK
        assert "avatar" in response.data
        assert response.data["avatar"] == ""

    def test_patch_me_updates_avatar(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            self.url, {"avatar": "avatar-03"}, format="json"
        )

        assert response.status_code == status.HTTP_200_OK
        assert response.data["avatar"] == "avatar-03"

        user.refresh_from_db()
        assert user.avatar == "avatar-03"

    def test_patch_me_allows_clearing_avatar(self, api_client):
        user = UserFactory(avatar="avatar-05")
        api_client.force_authenticate(user=user)

        response = api_client.patch(self.url, {"avatar": ""}, format="json")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["avatar"] == ""

        user.refresh_from_db()
        assert user.avatar == ""

    def test_patch_me_rejects_invalid_avatar_format(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        response = api_client.patch(self.url, {"avatar": "foo"}, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "avatar" in response.data

    def test_patch_me_requires_authentication(self, api_client):
        response = api_client.patch(self.url, {"avatar": "avatar-01"}, format="json")

        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_patch_me_updates_first_and_last_name(self, api_client):
        user = UserFactory(first_name="Old", last_name="Name")
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            self.url,
            {"first_name": "Julio", "last_name": "Ucharima"},
            format="json",
        )

        assert response.status_code == status.HTTP_200_OK
        assert response.data["first_name"] == "Julio"
        assert response.data["last_name"] == "Ucharima"

        user.refresh_from_db()
        assert user.first_name == "Julio"
        assert user.last_name == "Ucharima"

    def test_patch_me_updates_username(self, api_client):
        user = UserFactory(username="oldname")
        api_client.force_authenticate(user=user)

        response = api_client.patch(self.url, {"username": "newname"}, format="json")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["username"] == "newname"

        user.refresh_from_db()
        assert user.username == "newname"

    def test_patch_me_rejects_duplicate_username(self, api_client):
        UserFactory(username="taken")
        user = UserFactory(username="mine")
        api_client.force_authenticate(user=user)

        response = api_client.patch(self.url, {"username": "taken"}, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "username" in response.data

        user.refresh_from_db()
        assert user.username == "mine"

    def test_patch_me_allows_same_username_noop(self, api_client):
        """Reenviar el mismo username no debe disparar un error de unicidad."""
        user = UserFactory(username="julio")
        api_client.force_authenticate(user=user)

        response = api_client.patch(self.url, {"username": "julio"}, format="json")

        assert response.status_code == status.HTTP_200_OK
        assert response.data["username"] == "julio"

    def test_patch_me_rejects_invalid_username_format(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        # Espacios y caracteres especiales no permitidos por UnicodeUsernameValidator
        response = api_client.patch(
            self.url, {"username": "con espacios!"}, format="json"
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "username" in response.data

    def test_patch_me_updates_multiple_fields_at_once(self, api_client):
        """Una llamada con todos los campos a la vez (el caso 'actualizar perfil')."""
        user = UserFactory(username="old", first_name="A", last_name="B")
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            self.url,
            {
                "username": "new",
                "first_name": "Julio",
                "last_name": "Ucharima",
                "avatar": "avatar-07",
            },
            format="json",
        )

        assert response.status_code == status.HTTP_200_OK
        user.refresh_from_db()
        assert user.username == "new"
        assert user.first_name == "Julio"
        assert user.last_name == "Ucharima"
        assert user.avatar == "avatar-07"

    def test_patch_me_with_empty_body_is_noop(self, api_client):
        user = UserFactory(username="estable", first_name="Igual")
        api_client.force_authenticate(user=user)

        response = api_client.patch(self.url, {}, format="json")

        assert response.status_code == status.HTTP_200_OK
        user.refresh_from_db()
        assert user.username == "estable"
        assert user.first_name == "Igual"

    # --- Perfil extendido: contacto, dirección, bio, visibilidad ---

    def test_get_me_includes_all_extended_fields(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        response = api_client.get(self.url)

        assert response.status_code == status.HTTP_200_OK
        for field in [
            "phone_number",
            "country",
            "address",
            "state",
            "city",
            "zip_code",
            "about",
            "is_public",
        ]:
            assert field in response.data

    def test_patch_me_updates_phone_country_and_address(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        payload = {
            "phone_number": "+5491112345678",
            "country": "AR",
            "address": "Av. Corrientes 1234",
            "state": "Buenos Aires",
            "city": "Capital Federal",
            "zip_code": "C1043",
        }
        response = api_client.patch(self.url, payload, format="json")

        assert response.status_code == status.HTTP_200_OK
        user.refresh_from_db()
        assert user.phone_number == "+5491112345678"
        assert user.country == "AR"
        assert user.address == "Av. Corrientes 1234"
        assert user.state == "Buenos Aires"
        assert user.city == "Capital Federal"
        assert user.zip_code == "C1043"

    def test_patch_me_updates_about_and_is_public(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            self.url,
            {"about": "Apasionado por la inversión y el ahorro.", "is_public": True},
            format="json",
        )

        assert response.status_code == status.HTTP_200_OK
        user.refresh_from_db()
        assert user.about == "Apasionado por la inversión y el ahorro."
        assert user.is_public is True

    def test_patch_me_accepts_empty_phone_number(self, api_client):
        """Cadena vacía debe ser aceptada para 'limpiar' el teléfono."""
        user = UserFactory(phone_number="+5491112345678")
        api_client.force_authenticate(user=user)

        response = api_client.patch(self.url, {"phone_number": ""}, format="json")

        assert response.status_code == status.HTTP_200_OK
        user.refresh_from_db()
        assert user.phone_number == ""

    def test_patch_me_rejects_invalid_phone_format(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        for bad in ["123456789", "+abc12345678", "+12 34 56 78", "12345678910"]:
            response = api_client.patch(
                self.url, {"phone_number": bad}, format="json"
            )
            assert response.status_code == status.HTTP_400_BAD_REQUEST, (
                f"esperaba 400 para phone_number={bad!r}"
            )
            assert "phone_number" in response.data

    def test_patch_me_rejects_invalid_country_code(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        for bad in ["arg", "AR1", "ar", "ARG", "a"]:
            response = api_client.patch(self.url, {"country": bad}, format="json")
            assert response.status_code == status.HTTP_400_BAD_REQUEST, (
                f"esperaba 400 para country={bad!r}"
            )
            assert "country" in response.data

    def test_patch_me_rejects_about_over_500_chars(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            self.url, {"about": "x" * 501}, format="json"
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "about" in response.data

    def test_patch_me_accepts_about_exactly_500_chars(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        response = api_client.patch(
            self.url, {"about": "x" * 500}, format="json"
        )

        assert response.status_code == status.HTTP_200_OK
        user.refresh_from_db()
        assert len(user.about) == 500

    def test_patch_me_updates_full_extended_profile_in_one_call(self, api_client):
        """Caso 'Guardar perfil' del frontend: payload completo en un PATCH."""
        user = UserFactory()
        api_client.force_authenticate(user=user)

        payload = {
            "username": "julio.nuevo",
            "first_name": "Julio",
            "last_name": "Ucharima",
            "avatar": "avatar-03",
            "phone_number": "+5491112345678",
            "country": "AR",
            "address": "Av. Corrientes 1234",
            "state": "Buenos Aires",
            "city": "Capital Federal",
            "zip_code": "C1043",
            "about": "Apasionado por la inversión.",
            "is_public": True,
        }
        response = api_client.patch(self.url, payload, format="json")

        assert response.status_code == status.HTTP_200_OK
        user.refresh_from_db()
        for field, value in payload.items():
            assert getattr(user, field) == value, f"{field} no se actualizó"


@pytest.mark.django_db
class TestDeleteMe:
    """Tests para DELETE /api/v0/users/me/ (soft-delete)."""

    url = reverse_lazy("me")

    def test_delete_requires_authentication(self, api_client):
        response = api_client.delete(self.url, {"password": "x"}, format="json")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

    def test_delete_with_correct_password_deactivates_user(self, api_client):
        user = UserFactory(password="TestPassword123!")
        api_client.force_authenticate(user=user)

        response = api_client.delete(
            self.url, {"password": "TestPassword123!"}, format="json"
        )

        assert response.status_code == status.HTTP_204_NO_CONTENT
        user.refresh_from_db()
        assert user.is_active is False
        assert user.deactivated_at is not None

    def test_delete_with_wrong_password_returns_400(self, api_client):
        user = UserFactory(password="TestPassword123!")
        api_client.force_authenticate(user=user)

        response = api_client.delete(
            self.url, {"password": "WrongPassword456!"}, format="json"
        )

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "password" in response.data
        user.refresh_from_db()
        assert user.is_active is True
        assert user.deactivated_at is None

    def test_delete_without_password_returns_400(self, api_client):
        user = UserFactory()
        api_client.force_authenticate(user=user)

        response = api_client.delete(self.url, {}, format="json")

        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "password" in response.data

    def test_delete_blacklists_all_refresh_tokens(self, api_client):
        """Después del 204, todos los refresh tokens del usuario quedan blacklisteados."""
        user = UserFactory(password="TestPassword123!")
        # Simulamos 2 sesiones activas (ej. móvil + web)
        RefreshToken.for_user(user)
        RefreshToken.for_user(user)
        assert OutstandingToken.objects.filter(user=user).count() == 2

        api_client.force_authenticate(user=user)
        response = api_client.delete(
            self.url, {"password": "TestPassword123!"}, format="json"
        )
        assert response.status_code == status.HTTP_204_NO_CONTENT

        outstanding = OutstandingToken.objects.filter(user=user)
        assert outstanding.count() == 2  # los tokens no se borran, se marcan
        for token in outstanding:
            assert BlacklistedToken.objects.filter(token=token).exists()

    def test_deactivated_user_jwt_is_rejected(self, api_client):
        """
        Tras DELETE, el access token previo debe ser rechazado porque
        JWTAuthentication chequea is_active.
        """
        user = UserFactory(password="TestPassword123!")
        access = AccessToken.for_user(user)
        api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")

        # Eliminamos la cuenta con el mismo token
        response = api_client.delete(
            self.url, {"password": "TestPassword123!"}, format="json"
        )
        assert response.status_code == status.HTTP_204_NO_CONTENT

        # El mismo access token ya no sirve
        response = api_client.get(self.url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
