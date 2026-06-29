from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Modelo de usuario personalizado que extiende el usuario de Django AbstractUser. Agrega campos adicionales como email y role para diferenciar entre usuarios normales y administradores.
    """

    # Definimos las opciones de rol utilizando TextChoices para facilitar la selección de roles en el modelo
    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Administrador"
        USER = "USER", "Usuario"

    # Agregamos nuestros campos personalizados
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.USER)
    avatar = models.CharField(
        max_length=32,
        blank=True,
        default="",
        help_text="ID del avatar elegido (ej. 'avatar-01'). Vacío = mostrar iniciales.",
    )

    # Contacto
    phone_number = models.CharField(
        max_length=32,
        blank=True,
        default="",
        help_text="Teléfono en formato E.164 (ej. '+5491112345678'). Vacío = no informado.",
    )

    # Dirección
    country = models.CharField(
        max_length=2,
        blank=True,
        default="",
        help_text="País como ISO 3166-1 alpha-2 (ej. 'AR', 'PE'). El frontend resuelve el nombre completo.",
    )
    address = models.CharField(max_length=255, blank=True, default="")
    state = models.CharField(max_length=120, blank=True, default="")
    city = models.CharField(max_length=120, blank=True, default="")
    zip_code = models.CharField(max_length=20, blank=True, default="")

    # Bio
    about = models.TextField(
        blank=True,
        default="",
        help_text="Bio del usuario. Limitada a 500 caracteres a nivel de serializer.",
    )

    # Visibilidad del perfil
    is_public = models.BooleanField(
        default=False,
        help_text="Si True, el perfil es visible para otros usuarios.",
    )

    # Estado de la cuenta (soft-delete)
    deactivated_at = models.DateTimeField(
        null=True,
        blank=True,
        default=None,
        help_text="Timestamp del soft-delete vía DELETE /me/. Null = cuenta activa.",
    )

    # Sobrescribimos el método __str__ para mostrar el nombre de usuario y el rol
    def __str__(self):
        return f"{self.username} - {self.get_role_display()}"
