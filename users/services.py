from django.utils import timezone
from rest_framework_simplejwt.token_blacklist.models import (
    BlacklistedToken,
    OutstandingToken,
)
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User
from .types import ChangePasswordDTO, UserCreateDTO


def create_user(data: UserCreateDTO) -> User:
    """
    Crea un nuevo usuario en la base de datos utilizando los datos proporcionados en el DTO. El DTO debe contener el nombre de usuario, correo electrónico, contraseña y rol del usuario. La función devuelve el usuario creado.
    """
    user = User.objects.create_user(
        username=data.username,
        email=data.email,
        first_name=data.first_name,
        last_name=data.last_name,
        password=data.password,
        role=data.role,
    )
    return user


def logout_user(refresh_token: str) -> None:
    """
    Invalida el refresh token agregándolo a la lista negra.
    Lanza TokenError / InvalidToken si el token es inválido o ya fue blacklisteado.
    """
    token = RefreshToken(refresh_token)
    token.blacklist()


def change_password(data: ChangePasswordDTO) -> None:
    """
    Cambia la contraseña del usuario. Asume que la nueva contraseña ya pasó
    por los validadores y que la actual ya fue verificada en el serializer.
    """
    data.user.set_password(data.new_password)
    data.user.save(update_fields=["password"])


def update_user_profile(user: User, **fields) -> User:
    """
    Actualiza campos del perfil del usuario. Solo escribe los campos recibidos
    (update_fields) para minimizar la query y evitar tocar columnas no afectadas.
    Asume que `fields` ya viene validado por UpdateMeSerializer.

    Si no se pasa ningún campo, no toca la base — es un no-op idempotente.
    """
    if not fields:
        return user
    for field, value in fields.items():
        setattr(user, field, value)
    user.save(update_fields=list(fields.keys()))
    return user


def deactivate_user(user: User) -> None:
    """
    Soft-delete: marca al usuario como inactivo, registra el timestamp y
    blacklistea todos sus refresh tokens en circulación.

    Los access tokens que el usuario tenga emitidos seguirán siendo rechazados
    por `JWTAuthentication.get_user` porque chequea `is_active=True`, así que
    no hace falta blacklistearlos (igual son stateless y expiran en 15 min).
    """
    user.is_active = False
    user.deactivated_at = timezone.now()
    user.save(update_fields=["is_active", "deactivated_at"])

    # Blacklist de todos los refresh tokens del usuario para impedir refresh
    for token in OutstandingToken.objects.filter(user=user):
        BlacklistedToken.objects.get_or_create(token=token)
