from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from categories.models import Category
from users.models import User


class Budget(models.Model):
    """
    Presupuesto: límite de gasto en una categoría EXPENSE para un período
    (por ahora solo mensual). El consumo (`consumed`) se calcula on-demand
    sumando las transacciones EXPENSE de la categoría con la misma `currency`
    en el mes solicitado — no se persiste para evitar drift.

    `Status` no se persiste; se calcula en el response a partir de
    `percent_used` vs `warning_threshold`.
    """

    class PeriodType(models.TextChoices):
        MONTHLY = "MONTHLY", "Mensual"
        # Futuro: WEEKLY, YEARLY si la demanda aparece

    class Status(models.TextChoices):
        ON_TRACK = "ON_TRACK", "En curso"
        WARNING = "WARNING", "Alerta"
        OVER = "OVER", "Excedido"

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="budgets",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name="budgets",
        help_text="Categoría EXPENSE a limitar. Validado en serializer.",
    )
    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        help_text="Límite de gasto para el período.",
    )
    currency = models.CharField(
        max_length=3,
        help_text="ISO 4217 (USD, ARS, ...). Solo cuentan tx de cuentas con esta moneda.",
    )
    period_type = models.CharField(
        max_length=10,
        choices=PeriodType.choices,
        default=PeriodType.MONTHLY,
    )
    warning_threshold = models.PositiveIntegerField(
        default=80,
        validators=[MinValueValidator(1), MaxValueValidator(99)],
        help_text="Porcentaje (1-99) a partir del cual el status pasa a WARNING.",
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Si es False, el presupuesto está pausado (no se notifica ni se muestra como activo).",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Presupuesto"
        verbose_name_plural = "Presupuestos"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "category", "period_type"],
                name="budgets_unique_user_category_period",
            )
        ]

    def __str__(self) -> str:
        paused = " [pausado]" if not self.is_active else ""
        return f"{self.category.name}: {self.amount} {self.currency}/{self.period_type}{paused}"
