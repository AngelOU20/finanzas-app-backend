import re
from decimal import Decimal

from rest_framework import serializers

from accounts.models import Account

CURRENCY_ISO_PATTERN = re.compile(r"^[A-Z]{3}$")
COLOR_HEX_PATTERN = re.compile(r"^#[0-9A-Fa-f]{6}$")


def _validate_currency(value: str) -> str:
    """ISO 4217 alpha-3 en mayúsculas (USD, ARS, PEN, EUR, ...)."""
    if not CURRENCY_ISO_PATTERN.match(value):
        raise serializers.ValidationError(
            "La moneda debe ser un código ISO 4217 de 3 letras en mayúsculas "
            "(ej. 'USD', 'ARS', 'PEN')."
        )
    return value


def _validate_color(value: str) -> str:
    """Color hex en formato #RRGGBB o cadena vacía."""
    if value == "":
        return value
    if not COLOR_HEX_PATTERN.match(value):
        raise serializers.ValidationError(
            "Color inválido. Debe ser hex en formato #RRGGBB (ej. '#52C41A')."
        )
    return value


def _check_unique_name_for_user(
    *, user, name: str, exclude_pk: int | None = None
) -> None:
    """
    Verifica unicidad de (user, name) a nivel de aplicación para devolver
    400 en vez de 500 al chocar con el UniqueConstraint en BD.
    """
    qs = Account.objects.filter(user=user, name=name)
    if exclude_pk is not None:
        qs = qs.exclude(pk=exclude_pk)
    if qs.exists():
        raise serializers.ValidationError(
            {"name": "Ya tenés una cuenta con ese nombre."}
        )


def _validate_credit_fields(attrs, *, instance: Account | None = None) -> None:
    """
    Valida campos específicos de tarjeta de crédito contra el estado efectivo.

    Para cuentas CREDIT:
    - `credit_limit`, `statement_day` y `payment_due_day` son obligatorios.
    - `initial_balance` representa deuda inicial y no puede superar el límite.

    Para cuentas no CREDIT:
    - Los campos de tarjeta no aplican y deben omitirse/null.
    """
    effective_type = attrs.get("type", instance.type if instance else None)
    initial_balance = attrs.get(
        "initial_balance",
        instance.initial_balance if instance else Decimal("0"),
    )
    credit_limit = attrs.get(
        "credit_limit",
        instance.credit_limit if instance else None,
    )
    statement_day = attrs.get(
        "statement_day",
        instance.statement_day if instance else None,
    )
    payment_due_day = attrs.get(
        "payment_due_day",
        instance.payment_due_day if instance else None,
    )

    if effective_type == Account.Type.CREDIT:
        errors = {}
        if credit_limit is None:
            errors["credit_limit"] = "Requerido para tarjetas de crédito."
        if statement_day is None:
            errors["statement_day"] = "Requerido para tarjetas de crédito."
        if payment_due_day is None:
            errors["payment_due_day"] = "Requerido para tarjetas de crédito."
        if credit_limit is not None and initial_balance > credit_limit:
            errors["initial_balance"] = (
                "La deuda inicial no puede superar la línea de crédito."
            )
        if initial_balance < Decimal("0"):
            errors["initial_balance"] = (
                "La deuda inicial de una tarjeta no puede ser negativa."
            )
        if errors:
            raise serializers.ValidationError(errors)
        return

    forbidden = {}
    for field_name, value in (
        ("credit_limit", credit_limit),
        ("statement_day", statement_day),
        ("payment_due_day", payment_due_day),
    ):
        if value is not None:
            forbidden[field_name] = "Solo aplica a tarjetas de crédito."
    if forbidden:
        raise serializers.ValidationError(forbidden)


class AccountCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear una cuenta. `name`, `type` y `currency` son
    obligatorios. `current_balance` no se acepta — se setea automáticamente
    a partir de `initial_balance` en el service.
    """

    class Meta:
        model = Account
        fields = [
            "name",
            "type",
            "currency",
            "initial_balance",
            "credit_limit",
            "statement_day",
            "payment_due_day",
            "icon",
            "color",
        ]
        extra_kwargs = {
            "initial_balance": {"required": False},
            "credit_limit": {"required": False, "allow_null": True},
            "statement_day": {"required": False, "allow_null": True},
            "payment_due_day": {"required": False, "allow_null": True},
            "icon": {"required": False, "allow_blank": True},
            "color": {"required": False, "allow_blank": True},
        }

    def validate_currency(self, value):
        return _validate_currency(value)

    def validate_color(self, value):
        return _validate_color(value)

    def validate(self, attrs):
        user = self.context["request"].user
        _check_unique_name_for_user(user=user, name=attrs["name"])
        _validate_credit_fields(attrs)
        return attrs


class AccountUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer para PATCH. Todos los campos son opcionales.

    `current_balance` NO está en `fields` — es read-only para el cliente.
    Si el cliente lo manda, se ignora silenciosamente (DRF no falla).

    `is_archived` está expuesto para permitir desarchivar con
    `PATCH {"is_archived": false}` sin necesidad de endpoint dedicado.
    """

    class Meta:
        model = Account
        fields = [
            "name",
            "type",
            "currency",
            "initial_balance",
            "credit_limit",
            "statement_day",
            "payment_due_day",
            "icon",
            "color",
            "is_archived",
        ]
        extra_kwargs = {
            "name": {"required": False},
            "type": {"required": False},
            "currency": {"required": False},
            "initial_balance": {"required": False},
            "credit_limit": {"required": False, "allow_null": True},
            "statement_day": {"required": False, "allow_null": True},
            "payment_due_day": {"required": False, "allow_null": True},
            "icon": {"required": False, "allow_blank": True},
            "color": {"required": False, "allow_blank": True},
            "is_archived": {"required": False},
        }

    def validate_currency(self, value):
        return _validate_currency(value)

    def validate_color(self, value):
        return _validate_color(value)

    def validate(self, attrs):
        # Solo revalidar unicidad si el nombre cambia
        if "name" in attrs and attrs["name"] != self.instance.name:
            user = self.context["request"].user
            _check_unique_name_for_user(
                user=user, name=attrs["name"], exclude_pk=self.instance.pk
            )
        _validate_credit_fields(attrs, instance=self.instance)
        return attrs
