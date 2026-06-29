from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from users.models import User


class Account(models.Model):
    """
    Cuenta financiera del usuario (bancaria, efectivo, tarjeta de crédito,
    ahorros). Sirve como origen / destino de transacciones.

    Decisiones clave:
    - En BANK/CASH/SAVINGS, `current_balance` representa dinero propio
      disponible.
    - En CREDIT, `current_balance` representa deuda actual con el banco. El
      crédito disponible se deriva como `credit_limit - current_balance`.
    - `initial_balance` es el saldo/deuda inicial informado al crear la cuenta
      y se puede editar luego para corregir errores de carga.
    - `current_balance` es **derivado**: arranca igual a `initial_balance` y
      refleja `initial_balance + sum(transactions)`.
    - `is_archived` implementa soft-delete: las cuentas no se borran de la BD
      para preservar el historial de transacciones futuro.
    """

    class Type(models.TextChoices):
        BANK = "BANK", "Cuenta bancaria"
        CASH = "CASH", "Efectivo"
        CREDIT = "CREDIT", "Tarjeta de crédito"
        SAVINGS = "SAVINGS", "Ahorros"

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="accounts",
    )
    name = models.CharField(max_length=64)
    type = models.CharField(max_length=10, choices=Type.choices)
    currency = models.CharField(
        max_length=3,
        help_text="Código ISO 4217 en mayúsculas (ej. 'USD', 'ARS', 'PEN').",
    )
    initial_balance = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0"),
        help_text="Saldo inicial al dar de alta la cuenta.",
    )
    current_balance = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        default=Decimal("0"),
        help_text=(
            "Saldo derivado. En BANK/CASH/SAVINGS es dinero disponible; "
            "en CREDIT es deuda actual."
        ),
    )
    credit_limit = models.DecimalField(
        max_digits=14,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0.01"))],
        help_text="Línea de crédito total. Solo aplica a cuentas CREDIT.",
    )
    statement_day = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(31)],
        help_text="Día de cierre del ciclo de facturación. Solo aplica a CREDIT.",
    )
    payment_due_day = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(31)],
        help_text="Día límite de pago. Solo aplica a CREDIT.",
    )
    icon = models.CharField(
        max_length=64,
        blank=True,
        default="",
        help_text="Key lógica del icono (ej. 'wallet'). El frontend la resuelve vía ICON_REGISTRY.",
    )
    color = models.CharField(
        max_length=7,
        blank=True,
        default="",
        help_text="Color hex con #, ej. '#52C41A'. Vacío = el frontend usa el color default por type.",
    )
    is_archived = models.BooleanField(
        default=False,
        help_text="Soft-delete: una cuenta archivada no aparece en listas por default ni se usa para nuevas transacciones.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Cuenta"
        verbose_name_plural = "Cuentas"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "name"],
                name="accounts_unique_user_name",
            )
        ]

    def __str__(self) -> str:
        archived = " [archivada]" if self.is_archived else ""
        return f"{self.name} ({self.get_type_display()}, {self.currency}){archived}"

    @property
    def available_credit(self) -> Decimal | None:
        """Crédito disponible para tarjetas; `None` para cuentas no crediticias."""
        if self.type != self.Type.CREDIT or self.credit_limit is None:
            return None
        return self.credit_limit - self.current_balance
