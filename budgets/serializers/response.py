from rest_framework import serializers

from categories.models import Category

from budgets.models import Budget
from budgets.services import compute_budget_status, parse_month


class _BudgetNestedCategorySerializer(serializers.ModelSerializer):
    """Versión chica de la categoría, embebida en el presupuesto."""

    class Meta:
        model = Category
        fields = ["id", "name", "kind", "icon", "color"]


class BudgetResponseSerializer(serializers.ModelSerializer):
    """
    Serializer de salida con los campos calculados (`consumed`, `remaining`,
    `percent_used`, `status`) que el frontend usa para la card / progress bar.

    El mes a calcular se inyecta vía `context['month']` (formato 'YYYY-MM'):
    si no viene, usa el mes actual. La view es responsable de pasarlo.
    """

    category = _BudgetNestedCategorySerializer(read_only=True)
    consumed = serializers.DecimalField(
        max_digits=14, decimal_places=2, read_only=True
    )
    remaining = serializers.DecimalField(
        max_digits=14, decimal_places=2, read_only=True
    )
    percent_used = serializers.DecimalField(
        max_digits=8, decimal_places=2, read_only=True
    )
    status = serializers.ChoiceField(choices=Budget.Status.choices, read_only=True)
    period_month = serializers.CharField(read_only=True)

    class Meta:
        model = Budget
        fields = [
            "id",
            "category",
            "amount",
            "currency",
            "period_type",
            "warning_threshold",
            "is_active",
            # Calculados al vuelo:
            "period_month",
            "consumed",
            "remaining",
            "percent_used",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def to_representation(self, budget: Budget):
        """
        Adjunta los campos calculados a la instancia antes de delegar a DRF.
        Así seguimos usando los `DecimalField`/`ChoiceField` declarados arriba
        para que el schema OpenAPI los documente.
        """
        month_str = self.context.get("month")
        year, month = parse_month(month_str)
        stats = compute_budget_status(budget, year=year, month=month)

        budget.consumed = stats["consumed"]
        budget.remaining = stats["remaining"]
        budget.percent_used = stats["percent_used"]
        budget.status = stats["status"]
        budget.period_month = f"{year:04d}-{month:02d}"

        return super().to_representation(budget)
