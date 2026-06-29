import re
from decimal import Decimal

from rest_framework import serializers

from categories.models import Category

from budgets.models import Budget

CURRENCY_ISO_PATTERN = re.compile(r"^[A-Z]{3}$")


def _validate_currency(value: str) -> str:
    if not CURRENCY_ISO_PATTERN.match(value):
        raise serializers.ValidationError(
            "La moneda debe ser un código ISO 4217 de 3 letras en mayúsculas "
            "(ej. 'USD', 'ARS', 'PEN')."
        )
    return value


def _check_unique_for_user(
    *, user, category: Category, period_type: str, exclude_pk: int | None = None
) -> None:
    """
    Unicidad (user, category, period_type) — un usuario solo puede tener un
    presupuesto por categoría y período. Devuelve 400 en lugar de 500 al
    chocar con el UniqueConstraint en BD.
    """
    qs = Budget.objects.filter(
        user=user, category=category, period_type=period_type
    )
    if exclude_pk is not None:
        qs = qs.exclude(pk=exclude_pk)
    if qs.exists():
        raise serializers.ValidationError(
            {
                "category": (
                    "Ya tenés un presupuesto activo para esta categoría y período. "
                    "Editá el existente o cambiá el período."
                )
            }
        )


def _validate_category_is_expense(category: Category) -> None:
    if category.kind != Category.Kind.EXPENSE:
        raise serializers.ValidationError(
            {"category": "Solo se pueden presupuestar categorías de tipo EXPENSE (gasto)."}
        )


def _scope_category_to_user(serializer, request_user) -> None:
    serializer.fields["category"].queryset = Category.objects.filter(
        user=request_user, kind=Category.Kind.EXPENSE
    )


class BudgetCreateSerializer(serializers.ModelSerializer):
    """Serializer para crear un presupuesto."""

    category = serializers.PrimaryKeyRelatedField(queryset=Category.objects.none())

    class Meta:
        model = Budget
        fields = [
            "category",
            "amount",
            "currency",
            "period_type",
            "warning_threshold",
            "is_active",
        ]
        extra_kwargs = {
            "period_type": {"required": False},
            "warning_threshold": {"required": False},
            "is_active": {"required": False},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            _scope_category_to_user(self, request.user)

    def validate_amount(self, value):
        if value <= Decimal("0"):
            raise serializers.ValidationError("El monto debe ser positivo.")
        return value

    def validate_currency(self, value):
        return _validate_currency(value)

    def validate(self, attrs):
        user = self.context["request"].user
        category = attrs["category"]
        period_type = attrs.get("period_type", Budget.PeriodType.MONTHLY)

        _validate_category_is_expense(category)
        _check_unique_for_user(
            user=user, category=category, period_type=period_type
        )
        return attrs


class BudgetUpdateSerializer(serializers.ModelSerializer):
    """Serializer para PATCH. Todos los campos opcionales."""

    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.none(), required=False
    )

    class Meta:
        model = Budget
        fields = [
            "category",
            "amount",
            "currency",
            "period_type",
            "warning_threshold",
            "is_active",
        ]
        extra_kwargs = {
            "amount": {"required": False},
            "currency": {"required": False},
            "period_type": {"required": False},
            "warning_threshold": {"required": False},
            "is_active": {"required": False},
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        request = self.context.get("request")
        if request and request.user.is_authenticated:
            _scope_category_to_user(self, request.user)

    def validate_amount(self, value):
        if value <= Decimal("0"):
            raise serializers.ValidationError("El monto debe ser positivo.")
        return value

    def validate_currency(self, value):
        return _validate_currency(value)

    def validate(self, attrs):
        user = self.context["request"].user
        category = attrs.get("category", self.instance.category)
        period_type = attrs.get("period_type", self.instance.period_type)

        _validate_category_is_expense(category)

        # Revalidar unicidad solo si cambia category o period_type
        if (
            attrs.get("category", self.instance.category) != self.instance.category
            or attrs.get("period_type", self.instance.period_type)
            != self.instance.period_type
        ):
            _check_unique_for_user(
                user=user,
                category=category,
                period_type=period_type,
                exclude_pk=self.instance.pk,
            )
        return attrs
