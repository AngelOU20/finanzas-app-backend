from typing import Any, Callable

from drf_spectacular.utils import (
    OpenApiExample,
    OpenApiResponse,
    extend_schema,
    extend_schema_view,
)

from .serializers import (
    ChangePasswordSerializer,
    DeleteMeSerializer,
    LoginResponseSerializer,
    LogoutSerializer,
    MeResponseSerializer,
    RegisterResponseSerializer,
    UpdateMeSerializer,
    UserRegistrationSerializer,
)

# ESQUEMA DE REGISTRO
register_user_schema: Callable[[Callable[..., Any]], Callable[..., Any]] = (
    extend_schema(
        summary="Registrar un nuevo usuario",
        description="Crea un usuario en el sistema. El rol se asigna automáticamente como USER.",
        request=UserRegistrationSerializer,
        tags=["Autenticación"],
        examples=[
            OpenApiExample(
                name="Valid Registration Example",
                description="Standard data for creating a new user.",
                value={
                    "username": "johndoe",
                    "first_name": "John",
                    "last_name": "Doe",
                    "email": "johndoe@example.com",
                    "password": "SecurePassword123",
                    "password_confirm": "SecurePassword123",
                },
                request_only=True,
            )
        ],
        responses={
            201: RegisterResponseSerializer,
            400: OpenApiResponse(
                description="Error de validación en los datos enviados.",
                response={"type": "object"},
                examples=[
                    OpenApiExample(
                        name="Email duplicado",
                        value={
                            "email": ["Usuario con este correo electrónico ya existe."]
                        },
                    ),
                    OpenApiExample(
                        name="Faltan campos",
                        value={"username": ["Este campo es obligatorio."]},
                    ),
                    OpenApiExample(
                        name="Contraseñas no coinciden",
                        value={"password_confirm": ["Las contraseñas no coinciden."]},
                    ),
                ],
            ),
        },
    )
)

# ESQUEMA DE LOGIN
login_user_schema = extend_schema(
    summary="Iniciar sesión (Obtener Tokens)",
    description="Autentica a un usuario usando sus credenciales. Devuelve los tokens JWT (access y refresh) junto con los datos básicos.",
    tags=["Autenticación"],
    examples=[
        OpenApiExample(
            name="Valid Login Example",
            description="Datos de ejemplo para iniciar sesión con éxito.",
            value={"username": "johndoe", "password": "SecurePassword123"},
            request_only=True,
        )
    ],
    responses={
        200: LoginResponseSerializer,
        401: OpenApiResponse(description="Credenciales incorrectas o cuenta inactiva."),
    },
)

# ESQUEMA DE LOGOUT
logout_user_schema: Callable[[Callable[..., Any]], Callable[..., Any]] = extend_schema(
    summary="Cerrar sesión (Logout)",
    description="Cierra la sesión del usuario actual invalidando su Refresh Token.",
    tags=["Autenticación"],
    request=LogoutSerializer,
    responses={
        204: OpenApiResponse(
            description="Sesión cerrada exitosamente, token invalidado."
        ),
        400: OpenApiResponse(
            description="Error en la solicitud, token inválido o faltante."
        ),
    },
)

# ESQUEMA DE /me (GET + PATCH + DELETE)
me_schema = extend_schema_view(
    get=extend_schema(
        summary="Obtener perfil del usuario autenticado",
        description="Devuelve los datos del usuario asociado al token de acceso enviado en el header Authorization.",
        tags=["Usuarios"],
        responses={
            200: MeResponseSerializer,
            401: OpenApiResponse(
                description="Token de acceso inválido, expirado o ausente."
            ),
        },
    ),
    patch=extend_schema(
        summary="Actualizar campos del perfil del usuario autenticado",
        description=(
            "Permite actualizar campos modificables del propio perfil. Soporta "
            "PATCH parcial: solo los campos enviados se actualizan. Campos "
            "soportados: `username`, `first_name`, `last_name`, `avatar`, "
            "`phone_number`, `country`, `address`, `state`, `city`, `zip_code`, "
            "`about`, `is_public`."
        ),
        tags=["Usuarios"],
        request=UpdateMeSerializer,
        responses={
            200: MeResponseSerializer,
            400: OpenApiResponse(
                description="Error de validación en los datos enviados.",
                response={"type": "object"},
                examples=[
                    OpenApiExample(
                        name="Avatar con formato inválido",
                        value={
                            "avatar": [
                                "Formato inválido. Debe ser 'avatar-NN' (ej. 'avatar-01')."
                            ]
                        },
                    ),
                    OpenApiExample(
                        name="Teléfono fuera de formato E.164",
                        value={
                            "phone_number": [
                                "El teléfono debe estar en formato internacional E.164 (ej. '+5491112345678')."
                            ]
                        },
                    ),
                    OpenApiExample(
                        name="País inválido",
                        value={
                            "country": [
                                "El país debe ser un código ISO 3166-1 alpha-2 en mayúsculas (ej. 'AR', 'US', 'PE')."
                            ]
                        },
                    ),
                    OpenApiExample(
                        name="Bio demasiado larga",
                        value={
                            "about": ["La bio no puede tener más de 500 caracteres."]
                        },
                    ),
                ],
            ),
            401: OpenApiResponse(
                description="Token de acceso inválido, expirado o ausente."
            ),
        },
    ),
    delete=extend_schema(
        summary="Eliminar (desactivar) la propia cuenta",
        description=(
            "Desactiva la cuenta del usuario autenticado (soft-delete). Marca "
            "`is_active=False`, registra `deactivated_at` y blacklistea todos "
            "sus refresh tokens. Para confirmar, se requiere la contraseña "
            "actual en el body. Después del 204, el access token actual del "
            "usuario será rechazado por `is_active=False` y no podrá hacer "
            "refresh porque los tokens están blacklisteados."
        ),
        tags=["Usuarios"],
        request=DeleteMeSerializer,
        responses={
            204: OpenApiResponse(description="Cuenta desactivada exitosamente."),
            400: OpenApiResponse(
                description="Contraseña incorrecta o faltante.",
                response={"type": "object"},
                examples=[
                    OpenApiExample(
                        name="Contraseña incorrecta",
                        value={"password": ["La contraseña es incorrecta."]},
                    ),
                ],
            ),
            401: OpenApiResponse(
                description="Token de acceso inválido, expirado o ausente."
            ),
        },
    ),
)

# ESQUEMA DE CAMBIO DE CONTRASEÑA
change_password_schema: Callable[[Callable[..., Any]], Callable[..., Any]] = (
    extend_schema(
        summary="Cambiar contraseña del usuario autenticado",
        description="Permite al usuario autenticado cambiar su contraseña proporcionando la actual y la nueva (confirmada).",
        tags=["Usuarios"],
        request=ChangePasswordSerializer,
        responses={
            204: OpenApiResponse(description="Contraseña actualizada correctamente."),
            400: OpenApiResponse(
                description="Error de validación: contraseña actual incorrecta, nueva contraseña no válida o no coincide con la confirmación.",
                response={"type": "object"},
                examples=[
                    OpenApiExample(
                        name="Contraseña actual incorrecta",
                        value={"old_password": ["La contraseña actual es incorrecta."]},
                    ),
                    OpenApiExample(
                        name="Contraseñas nuevas no coinciden",
                        value={
                            "new_password_confirm": ["Las contraseñas no coinciden."]
                        },
                    ),
                    OpenApiExample(
                        name="Nueva igual a la actual",
                        value={
                            "new_password": [
                                "La contraseña nueva debe ser distinta de la actual."
                            ]
                        },
                    ),
                ],
            ),
            401: OpenApiResponse(description="Token de acceso inválido o ausente."),
        },
    )
)
