from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models

from accounts.models import Account
from categories.models import Category
from users.models import User


class Transaction(models.Model):
    """
    Movimiento financiero del usuario: ingreso, gasto o transferencia entre
    cuentas propias.

    Diseño single-row para transferencias: una sola fila representa la operación
    completa (sale de `account`, entra a `to_account`). Esto matchea cómo se
    muestra en la UI (una entrada por transferencia) y simplifica los queries.

    Reglas de integridad (validadas en serializer, no a nivel BD para evitar
    contraints rígidas que complican migraciones futuras):
      - INCOME / EXPENSE: `category` requerida, `category.kind == self.kind`,
        `to_account` debe ser null.
      - TRANSFER: `to_account` requerida, `category` debe ser null,
        `to_account != account`, ambas cuentas con la misma `currency`.
      - `amount > 0` siempre. El signo se deriva del `kind` al impactar saldos.
    """

    class Kind(models.TextChoices):
        INCOME = "INCOME", "Ingreso"
        EXPENSE = "EXPENSE", "Gasto"
        TRANSFER = "TRANSFER", "Transferencia"

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="transactions",
    )
    account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="transactions_out",
        help_text="Cuenta origen para EXPENSE/TRANSFER; cuenta destino para INCOME.",
    )
    to_account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="transactions_in",
        null=True,
        blank=True,
        help_text="Cuenta destino (solo TRANSFER). Null para INCOME/EXPENSE.",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="transactions",
        null=True,
        blank=True,
        help_text="Categoría del movimiento (solo INCOME/EXPENSE). Null para TRANSFER.",
    )
    kind = models.CharField(max_length=10, choices=Kind.choices)
    amount = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
        help_text="Monto siempre positivo. El signo final lo determina `kind`.",
    )
    date = models.DateField(help_text="Día efectivo del movimiento.")
    description = models.CharField(max_length=255, blank=True, default="")
    tags = models.JSONField(
        default=list,
        blank=True,
        help_text="Lista de strings (ej. ['recurrente', 'trabajo']). Máx. 10 tags de 32 chars cada uno.",
    )
    is_hidden = models.BooleanField(
        default=False,
        help_text=(
            "Filtro **solo visual**: si True, la tx no aparece en el listado por default "
            "(usar `?include_hidden=true` para verla). NO afecta balances, presupuestos "
            "ni cualquier cálculo financiero — sigue contando para todos los reportes."
        ),
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date", "-created_at"]
        verbose_name = "Transacción"
        verbose_name_plural = "Transacciones"
        indexes = [
            models.Index(fields=["user", "-date"]),
            models.Index(fields=["account", "-date"]),
            models.Index(fields=["category"]),
            models.Index(fields=["kind"]),
        ]

    def __str__(self) -> str:
        return f"{self.get_kind_display()} {self.amount} {self.account.currency} ({self.date})"
