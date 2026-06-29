# Generated manually on 2026-06-29

from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0001_create_account"),
    ]

    operations = [
        migrations.AddField(
            model_name="account",
            name="credit_limit",
            field=models.DecimalField(
                blank=True,
                decimal_places=2,
                help_text="Línea de crédito total. Solo aplica a cuentas CREDIT.",
                max_digits=14,
                null=True,
                validators=[MinValueValidator(Decimal("0.01"))],
            ),
        ),
        migrations.AddField(
            model_name="account",
            name="statement_day",
            field=models.PositiveSmallIntegerField(
                blank=True,
                help_text="Día de cierre del ciclo de facturación. Solo aplica a CREDIT.",
                null=True,
                validators=[MinValueValidator(1), MaxValueValidator(31)],
            ),
        ),
        migrations.AddField(
            model_name="account",
            name="payment_due_day",
            field=models.PositiveSmallIntegerField(
                blank=True,
                help_text="Día límite de pago. Solo aplica a CREDIT.",
                null=True,
                validators=[MinValueValidator(1), MaxValueValidator(31)],
            ),
        ),
        migrations.AlterField(
            model_name="account",
            name="current_balance",
            field=models.DecimalField(
                decimal_places=2,
                default=Decimal("0"),
                help_text="Saldo derivado. En BANK/CASH/SAVINGS es dinero disponible; en CREDIT es deuda actual.",
                max_digits=14,
            ),
        ),
    ]
