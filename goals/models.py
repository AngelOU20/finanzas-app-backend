from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models

from accounts.models import Account
from users.models import User


class Goal(models.Model):
    """
    Objetivo de ahorro del usuario: una meta de monto a alcanzar, opcionalmente
    con una fecha objetivo. El `current_amount` se mantiene atómicamente por
    los services al crear/borrar `GoalContribution` (mismo patrón que
    `Account.current_balance` con las transacciones).

    `linked_account` es **solo visual** — sirve para mostrar "estoy ahorrando
    en mi caja USD" en la UI. NO se sincroniza automáticamente con el saldo
    real de la cuenta ni con sus transacciones. La decisión es del usuario;
    el backend no enforca nada salvo que la cuenta sea suya.
    """

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="goals",
    )
    name = models.CharField(max_length=128)
    description = models.TextField(blank=True, default="")
    target_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        help_text="Monto objetivo. Debe ser positivo.",
    )
    currency = models.CharField(
        max_length=3,
        help_text="ISO 4217. Los aportes se asumen en esta moneda.",
    )
    current_amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0"),
        help_text="Mantenido por el backend al crear/borrar GoalContribution. Read-only en la API.",
    )
    target_date = models.DateField(
        null=True,
        blank=True,
        help_text="Fecha objetivo opcional. Si está, se calcula el ritmo necesario por mes.",
    )
    icon = models.CharField(max_length=64, blank=True, default="")
    color = models.CharField(max_length=7, blank=True, default="")
    linked_account = models.ForeignKey(
        Account,
        on_delete=models.SET_NULL,
        related_name="linked_goals",
        null=True,
        blank=True,
        help_text="Cuenta de ahorro vinculada (solo visual, sin sync real).",
    )
    is_archived = models.BooleanField(
        default=False,
        help_text="Soft-delete. Los objetivos archivados se ocultan en la lista por default.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["is_archived", "-created_at"]
        verbose_name = "Objetivo"
        verbose_name_plural = "Objetivos"

    def __str__(self) -> str:
        archived = " [archivado]" if self.is_archived else ""
        return f"{self.name} ({self.current_amount}/{self.target_amount} {self.currency}){archived}"


class GoalContribution(models.Model):
    """
    Aporte hacia un objetivo. Cada aporte se persiste como una fila separada
    (no solo agregamos al `current_amount`) para poder mostrar historial con
    fecha + nota y permitir borrar aportes individuales (rollback del monto).
    """

    goal = models.ForeignKey(
        Goal,
        on_delete=models.CASCADE,
        related_name="contributions",
    )
    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        help_text="Monto del aporte. En la moneda del objetivo.",
    )
    date = models.DateField(help_text="Día del aporte (puede ser pasado o futuro).")
    note = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date", "-created_at"]
        verbose_name = "Aporte a objetivo"
        verbose_name_plural = "Aportes a objetivos"
        indexes = [
            models.Index(fields=["goal", "-date"]),
        ]

    def __str__(self) -> str:
        return f"{self.amount} → {self.goal.name} ({self.date})"
