from rest_framework import serializers

from accounts.models import Account
from categories.models import Category

from transactions.models import Transaction


class _NestedAccountSerializer(serializers.ModelSerializer):
    """Versión chica de la cuenta, embebida en la transacción para evitar joins en el front."""

    class Meta:
        model = Account
        fields = ["id", "name", "type", "currency", "icon", "color"]


class _NestedCategorySerializer(serializers.ModelSerializer):
    """Versión chica de la categoría."""

    class Meta:
        model = Category
        fields = ["id", "name", "kind", "icon", "color"]


class TransactionResponseSerializer(serializers.ModelSerializer):
    """
    Serializer de salida con las FKs expandidas para minimizar round-trips del
    frontend. `to_account` y `category` pueden ser null según el `kind`.
    """

    account = _NestedAccountSerializer(read_only=True)
    to_account = _NestedAccountSerializer(read_only=True, allow_null=True)
    category = _NestedCategorySerializer(read_only=True, allow_null=True)

    class Meta:
        model = Transaction
        fields = [
            "id",
            "kind",
            "amount",
            "date",
            "description",
            "tags",
            "is_hidden",
            "account",
            "to_account",
            "category",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields
