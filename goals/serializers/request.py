import re
from decimal import Decimal

from rest_framework import serializers

from accounts.models import Account

from goals.models import Goal, GoalContribution

CURRENCY_ISO_PATTERN = re.compile(r"^[A-Z]{3}$")
COLOR_HEX_PATTERN = re.compile(r"^#[0-9A-Fa-f]{6}$")


def _validate_currency(value: str) -> str:
    if not CURRENCY_ISO_PATTERN.match(value):
        raise serializers.ValidationError(
            "La moneda debe ser un código ISO 4217 de 3 letras en mayúsculas "
            "(ej. 'USD', 'ARS', 'PEN')."
        )
    return value


def _validate_color(value: str) -> str:
    if value == "":
        return value
    if not COLOR_HEX_PATTERN.match(value):
        raise serializers.ValidationError(
            "Color inválido. Debe ser hex en formato #RRGGBB (ej. '#52C41A')."
        )
    return value


def _scope_account_to_user(serializer, request_user) -> None:
    """El user solo puede vincular sus propias cuentas (archivadas o no)."""
    serializer.fields["linked_account"].queryset = Account.objects.filter(
        user=request_user
    )


class GoalCreateSerializer(serializers.ModelSerializer):
    """Crear un objetivo. `current_amount` se inicializa en 0 (no se acepta del cliente)."""

    linked_account = serializers.PrimaryKeyRelatedField(
        queryset=Account.objects.none(), required=False, allow_null=True
    )

    class Meta:
        model = Goal
        fields = [
            "name",
            "description",
            "target_amount",
            "currency",
            "target_date",
            "icon",
            "color",
            "linked_account",
        ]
        extra_kwargs = {
            "description": {"required": False, "allow_blank": True},
            "target_date": {"required": False, "allow_null": True},
            "icon": {"required": False, "allow_blank": True},
            "color": {"required": False, "allow_blank": True},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            _scope_account_to_user(self, request.user)

    def validate_target_amount(self, value):
        if value <= Decimal("0"):
            raise serializers.ValidationError("El monto objetivo debe ser positivo.")
        return value

    def validate_currency(self, value):
        return _validate_currency(value)

    def validate_color(self, value):
        return _validate_color(value)


class GoalUpdateSerializer(serializers.ModelSerializer):
    """PATCH. Todos los campos opcionales. `current_amount` no se acepta (read-only)."""

    linked_account = serializers.PrimaryKeyRelatedField(
        queryset=Account.objects.none(), required=False, allow_null=True
    )

    class Meta:
        model = Goal
        fields = [
            "name",
            "description",
            "target_amount",
            "currency",
            "target_date",
            "icon",
            "color",
            "linked_account",
            "is_archived",
        ]
        extra_kwargs = {
            "name": {"required": False},
            "description": {"required": False, "allow_blank": True},
            "target_amount": {"required": False},
            "currency": {"required": False},
            "target_date": {"required": False, "allow_null": True},
            "icon": {"required": False, "allow_blank": True},
            "color": {"required": False, "allow_blank": True},
            "is_archived": {"required": False},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            _scope_account_to_user(self, request.user)

    def validate_target_amount(self, value):
        if value <= Decimal("0"):
            raise serializers.ValidationError("El monto objetivo debe ser positivo.")
        return value

    def validate_currency(self, value):
        return _validate_currency(value)

    def validate_color(self, value):
        return _validate_color(value)


class GoalContributionCreateSerializer(serializers.ModelSerializer):
    """Crear un aporte. La FK al goal la pone la view desde la URL."""

    class Meta:
        model = GoalContribution
        fields = ["amount", "date", "note"]
        extra_kwargs = {
            "note": {"required": False, "allow_blank": True},
        }

    def validate_amount(self, value):
        if value <= Decimal("0"):
            raise serializers.ValidationError("El monto del aporte debe ser positivo.")
        return value
