from decimal import Decimal

from rest_framework import serializers

from accounts.models import Account
from categories.models import Category

from transactions.models import Transaction

MAX_TAGS = 10
MAX_TAG_LENGTH = 32


def _validate_tags(value):
    """Validador compartido para `tags`. Devuelve la lista normalizada (strip + dedupe)."""
    if not isinstance(value, list):
        raise serializers.ValidationError("Tags debe ser una lista de strings.")
    if len(value) > MAX_TAGS:
        raise serializers.ValidationError(f"Máximo {MAX_TAGS} tags por transacción.")

    cleaned: list[str] = []
    seen: set[str] = set()
    for raw in value:
        if not isinstance(raw, str):
            raise serializers.ValidationError("Cada tag debe ser un string.")
        tag = raw.strip()
        if not tag:
            continue
        if len(tag) > MAX_TAG_LENGTH:
            raise serializers.ValidationError(
                f"Cada tag puede tener hasta {MAX_TAG_LENGTH} caracteres (recibido '{tag[:40]}...')."
            )
        if tag in seen:
            continue  # dedupe silencioso
        seen.add(tag)
        cleaned.append(tag)
    return cleaned


def _scope_relations_to_user(serializer, request_user) -> None:
    """
    Restringe los querysets de los `PrimaryKeyRelatedField` para que el usuario
    solo pueda referenciar sus propias cuentas y categorías. Esto evita un IDOR
    donde un usuario referencia recursos de otro pasando el id en el body.
    """
    serializer.fields["account"].queryset = Account.objects.filter(user=request_user)
    serializer.fields["to_account"].queryset = Account.objects.filter(user=request_user)
    serializer.fields["category"].queryset = Category.objects.filter(user=request_user)


def _validate_consistency(*, kind, account, to_account, category) -> None:
    """
    Reglas cruzadas entre `kind`, `category`, `account` y `to_account`.
    Centralizado para reutilizar entre Create y Update.
    """
    if kind in (Transaction.Kind.INCOME, Transaction.Kind.EXPENSE):
        if category is None:
            raise serializers.ValidationError(
                {"category": "Requerida para INCOME/EXPENSE."}
            )
        if category.kind != kind:
            raise serializers.ValidationError(
                {
                    "category": (
                        f"La categoría es de tipo '{category.kind}' pero la transacción "
                        f"es '{kind}'. Deben coincidir."
                    )
                }
            )
        if to_account is not None:
            raise serializers.ValidationError(
                {"to_account": "Solo aplica a transferencias."}
            )
    elif kind == Transaction.Kind.TRANSFER:
        if to_account is None:
            raise serializers.ValidationError(
                {"to_account": "Requerida para transferencias."}
            )
        if category is not None:
            raise serializers.ValidationError(
                {"category": "Las transferencias no llevan categoría."}
            )
        if account.id == to_account.id:
            raise serializers.ValidationError(
                {"to_account": "No podés transferir a la misma cuenta."}
            )
        if account.currency != to_account.currency:
            raise serializers.ValidationError(
                {
                    "to_account": (
                        f"Las cuentas deben tener la misma moneda "
                        f"({account.currency} vs {to_account.currency})."
                    )
                }
            )


class TransactionCreateSerializer(serializers.ModelSerializer):
    """
    Serializer para crear una transacción. `account` es obligatoria.
    `to_account` y `category` dependen del `kind` (ver `_validate_consistency`).
    """

    account = serializers.PrimaryKeyRelatedField(queryset=Account.objects.none())
    to_account = serializers.PrimaryKeyRelatedField(
        queryset=Account.objects.none(), required=False, allow_null=True
    )
    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.none(), required=False, allow_null=True
    )

    class Meta:
        model = Transaction
        fields = [
            "account",
            "to_account",
            "category",
            "kind",
            "amount",
            "date",
            "description",
            "tags",
            "is_hidden",
        ]
        extra_kwargs = {
            "description": {"required": False, "allow_blank": True},
            "tags": {"required": False},
            "is_hidden": {"required": False},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            _scope_relations_to_user(self, request.user)

    def validate_amount(self, value):
        if value <= Decimal("0"):
            raise serializers.ValidationError("El monto debe ser positivo.")
        return value

    def validate_tags(self, value):
        return _validate_tags(value)

    def validate(self, attrs):
        account = attrs["account"]
        to_account = attrs.get("to_account")
        kind = attrs["kind"]

        # En create no permitimos usar cuentas archivadas
        if account.is_archived:
            raise serializers.ValidationError(
                {"account": "La cuenta origen está archivada."}
            )
        if to_account is not None and to_account.is_archived:
            raise serializers.ValidationError(
                {"to_account": "La cuenta destino está archivada."}
            )

        _validate_consistency(
            kind=kind,
            account=account,
            to_account=to_account,
            category=attrs.get("category"),
        )
        return attrs


class TransactionUpdateSerializer(serializers.ModelSerializer):
    """
    Serializer para PATCH. Todos los campos son opcionales; la validación
    cruzada se hace contra el estado **efectivo** (instance + attrs).
    """

    account = serializers.PrimaryKeyRelatedField(
        queryset=Account.objects.none(), required=False
    )
    to_account = serializers.PrimaryKeyRelatedField(
        queryset=Account.objects.none(), required=False, allow_null=True
    )
    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.none(), required=False, allow_null=True
    )

    class Meta:
        model = Transaction
        fields = [
            "account",
            "to_account",
            "category",
            "kind",
            "amount",
            "date",
            "description",
            "tags",
            "is_hidden",
        ]
        extra_kwargs = {
            "account": {"required": False},
            "kind": {"required": False},
            "amount": {"required": False},
            "date": {"required": False},
            "description": {"required": False, "allow_blank": True},
            "tags": {"required": False},
            "is_hidden": {"required": False},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            _scope_relations_to_user(self, request.user)

    def validate_amount(self, value):
        if value <= Decimal("0"):
            raise serializers.ValidationError("El monto debe ser positivo.")
        return value

    def validate_tags(self, value):
        return _validate_tags(value)

    def validate(self, attrs):
        # Estado efectivo = instance + cambios del PATCH
        kind = attrs.get("kind", self.instance.kind)
        account = attrs.get("account", self.instance.account)
        # to_account y category pueden venir explícitamente como None
        to_account = (
            attrs["to_account"]
            if "to_account" in attrs
            else self.instance.to_account
        )
        category = (
            attrs["category"] if "category" in attrs else self.instance.category
        )

        _validate_consistency(
            kind=kind, account=account, to_account=to_account, category=category
        )
        return attrs
