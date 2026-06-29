from rest_framework import serializers

from accounts.models import Account


class AccountResponseSerializer(serializers.ModelSerializer):
    """Serializer de salida para una cuenta. No expone el FK al user."""

    available_credit = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = Account
        fields = [
            "id",
            "name",
            "type",
            "currency",
            "initial_balance",
            "current_balance",
            "credit_limit",
            "available_credit",
            "statement_day",
            "payment_due_day",
            "icon",
            "color",
            "is_archived",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields
