import re

from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from users.models import User
from users.serializers.response import LoginUserDetailSerializer

AVATAR_ID_PATTERN = re.compile(r"^avatar-\d{2}$")
PHONE_E164_PATTERN = re.compile(r"^\+\d{8,15}$")
COUNTRY_ISO_PATTERN = re.compile(r"^[A-Z]{2}$")
ABOUT_MAX_LENGTH = 500


class UserRegistrationSerializer(serializers.ModelSerializer):
    """
    Serializer para el registro de usuarios. Permite crear un nuevo usuario con un nombre de usuario,
    correo electrónico y contraseña. El rol no se expone: todos los registros públicos son siempre USER.

    Se extiende de ModelSerializer (en lugar de Serializer plano) para aprovechar la validación
    automática de campos del modelo: unicidad de email/username, max_length, etc. Sin embargo,
    create() está bloqueado intencionalmente — la creación se delega a la capa de servicios.
    """

    password = serializers.CharField(write_only=True, style={"input_type": "password"})
    password_confirm = serializers.CharField(
        write_only=True, style={"input_type": "password"}, label="Confirmar Contraseña"
    )

    class Meta:
        model = User
        fields = [
            "username",
            "first_name",
            "last_name",
            "email",
            "password",
            "password_confirm",
        ]

    def create(self, validated_data):
        raise NotImplementedError(
            "La creación de usuarios se maneja en la capa de servicios, no en el serializer. Usa create_user() del service."
        )

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate(self, attrs):
        """
        Validación personalizada para asegurar que las contraseñas coincidan. Si las contraseñas no coinciden, se lanza un error de validación.
        """
        # Extraemos el campo password
        password = attrs.get("password")
        # Extraemos el campo password_confirm para compararlo con password, pero lo eliminamos de attrs para que no se intente guardar en el modelo
        password_confirm = attrs.pop("password_confirm", None)

        if password != password_confirm:
            # Si las contraseñas no coinciden, lanzamos un error de validación con un mensaje específico
            raise serializers.ValidationError(
                {"password_confirm": "Las contraseñas no coinciden."}
            )

        return attrs


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Serializer personalizado para obtener tokens JWT. Este serializer se utiliza para personalizar la respuesta del endpoint de login, incluyendo información adicional del usuario junto con los tokens.
    """

    default_error_messages = {
        "no_active_account": "Credenciales incorrectas o la cuenta está inactiva."
    }

    def validate(self, attrs):
        data = super().validate(attrs)
        data["user"] = LoginUserDetailSerializer(self.user).data
        return data


class LogoutSerializer(serializers.Serializer):
    """
    Serializer para el logout de usuarios. Este serializer se utiliza para validar el token de refresh que se enviará para invalidar el token de acceso.
    """

    refresh = serializers.CharField(
        help_text="Token de refresh que se enviará para invalidar el token de acceso."
    )


class ChangePasswordSerializer(serializers.Serializer):
    """
    Serializer para el cambio de contraseña de un usuario autenticado.
    Valida que la contraseña actual sea correcta, que la nueva pase los validadores
    de Django y que coincida con la confirmación.
    """

    old_password = serializers.CharField(
        write_only=True,
        style={"input_type": "password"},
        label="Contraseña actual",
    )
    new_password = serializers.CharField(
        write_only=True,
        style={"input_type": "password"},
        label="Contraseña nueva",
    )
    new_password_confirm = serializers.CharField(
        write_only=True,
        style={"input_type": "password"},
        label="Confirmar contraseña nueva",
    )

    def validate_old_password(self, value):
        # request.user está garantizado porque la vista usa IsAuthenticated
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("La contraseña actual es incorrecta.")
        return value

    def validate_new_password(self, value):
        # Aplicamos los AUTH_PASSWORD_VALIDATORS configurados en settings (longitud, común, etc.)
        user = self.context["request"].user
        validate_password(value, user=user)
        return value

    def validate(self, attrs):
        new_password = attrs.get("new_password")
        new_password_confirm = attrs.pop("new_password_confirm", None)

        if new_password != new_password_confirm:
            raise serializers.ValidationError(
                {"new_password_confirm": "Las contraseñas no coinciden."}
            )

        if attrs.get("old_password") == new_password:
            raise serializers.ValidationError(
                {"new_password": "La contraseña nueva debe ser distinta de la actual."}
            )

        return attrs


class UpdateMeSerializer(serializers.ModelSerializer):
    """
    Serializer para actualizar campos modificables del propio perfil del usuario
    autenticado. Soporta PATCH parcial — los campos no enviados quedan intactos.

    Campos soportados:
    - Identidad: `username`, `first_name`, `last_name`, `avatar`
    - Contacto: `phone_number`
    - Dirección: `country`, `address`, `state`, `city`, `zip_code`
    - Bio: `about`
    - Visibilidad: `is_public`

    El `email` y el `role` NO son editables aquí — cambiar el email amerita un
    flujo de verificación por token, el rol es responsabilidad de administración.

    `username` es único: la validación del ModelSerializer excluye automáticamente
    la fila actual cuando se pasa `instance=`, así que reenviar el mismo username
    no rompe nada.
    """

    class Meta:
        model = User
        fields = [
            "username",
            "first_name",
            "last_name",
            "avatar",
            "phone_number",
            "country",
            "address",
            "state",
            "city",
            "zip_code",
            "about",
            "is_public",
        ]
        extra_kwargs = {
            "username": {"required": False},
            "first_name": {"required": False, "allow_blank": True},
            "last_name": {"required": False, "allow_blank": True},
            "avatar": {"required": False, "allow_blank": True},
            "phone_number": {"required": False, "allow_blank": True},
            "country": {"required": False, "allow_blank": True},
            "address": {"required": False, "allow_blank": True},
            "state": {"required": False, "allow_blank": True},
            "city": {"required": False, "allow_blank": True},
            "zip_code": {"required": False, "allow_blank": True},
            "about": {"required": False, "allow_blank": True},
            "is_public": {"required": False},
        }

    def validate_avatar(self, value):
        # Cadena vacía = el usuario quita su avatar y vuelve a las iniciales
        if value == "":
            return value
        if not AVATAR_ID_PATTERN.match(value):
            raise serializers.ValidationError(
                "Formato inválido. Debe ser 'avatar-NN' (ej. 'avatar-01')."
            )
        return value

    def validate_phone_number(self, value):
        # Vacío permitido = el usuario no informa teléfono
        if value == "":
            return value
        if not PHONE_E164_PATTERN.match(value):
            raise serializers.ValidationError(
                "El teléfono debe estar en formato internacional E.164 "
                "(ej. '+5491112345678')."
            )
        return value

    def validate_country(self, value):
        # Vacío permitido = el usuario no informa país
        if value == "":
            return value
        if not COUNTRY_ISO_PATTERN.match(value):
            raise serializers.ValidationError(
                "El país debe ser un código ISO 3166-1 alpha-2 en mayúsculas "
                "(ej. 'AR', 'US', 'PE')."
            )
        return value

    def validate_about(self, value):
        if value and len(value) > ABOUT_MAX_LENGTH:
            raise serializers.ValidationError(
                f"La bio no puede tener más de {ABOUT_MAX_LENGTH} caracteres."
            )
        return value


class DeleteMeSerializer(serializers.Serializer):
    """
    Serializer para confirmar la eliminación (soft-delete) de la propia cuenta.
    Pide la contraseña actual en el body para que un access token robado no
    pueda usarse para borrar la cuenta.
    """

    password = serializers.CharField(
        write_only=True,
        style={"input_type": "password"},
        help_text="Contraseña actual del usuario, para confirmar la eliminación.",
    )

    def validate_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("La contraseña es incorrecta.")
        return value
