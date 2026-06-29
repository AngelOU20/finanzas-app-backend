from decimal import Decimal
from typing import Optional

from django.db.models import QuerySet

from users.models import User

from .models import Account
from .types import AccountCreateDTO


def list_user_accounts(
    user: User,
    *,
    type: Optional[str] = None,
    include_archived: bool = False,
) -> QuerySet[Account]:
    """
    Devuelve el queryset de cuentas del usuario, filtrado opcionalmente por
    `type` y por estado de archivado. Por defecto excluye las archivadas.
    """
    qs = Account.objects.filter(user=user)
    if not include_archived:
        qs = qs.filter(is_archived=False)
    if type:
        qs = qs.filter(type=type)
    return qs


def _compute_current_balance(account: Account) -> Decimal:
    """
    Calcula el balance actual: `initial_balance + sum(transactions)`.

    Delega al helper puro de `transactions.services` (single source of truth
    sobre cómo se computa el balance). Import lazy para evitar el ciclo
    accounts ↔ transactions.
    """
    from transactions.services import compute_account_balance

    return compute_account_balance(account)


def create_account(*, user: User, data: AccountCreateDTO) -> Account:
    """
    Crea una cuenta para el usuario. Como una cuenta recién creada no tiene
    transacciones asociadas, `current_balance` arranca igual a `initial_balance`.
    Esto evita hacer un query inútil sobre `transactions` antes de tener PK.
    """
    return Account.objects.create(
        user=user,
        name=data.name,
        type=data.type,
        currency=data.currency,
        initial_balance=data.initial_balance,
        current_balance=data.initial_balance,
        credit_limit=data.credit_limit,
        statement_day=data.statement_day,
        payment_due_day=data.payment_due_day,
        icon=data.icon,
        color=data.color,
    )


def update_account(account: Account, **fields) -> Account:
    """
    Actualiza campos de una cuenta. Solo escribe los campos recibidos
    (`update_fields`). Si cambia `initial_balance`, recalcula también
    `current_balance` para mantener la invariante balance derivado = inicial
    + sum(transactions) — hoy sin transacciones, ambos quedan iguales.

    `current_balance` no debe llegar acá: el serializer lo marca como read-only.
    """
    if not fields:
        return account

    for field, value in fields.items():
        setattr(account, field, value)

    update_fields = set(fields.keys())
    if "initial_balance" in fields:
        account.current_balance = _compute_current_balance(account)
        update_fields.add("current_balance")
    update_fields.add("updated_at")

    account.save(update_fields=list(update_fields))
    return account


def archive_account(account: Account) -> Account:
    """
    Soft-delete: marca la cuenta como archivada. Idempotente — llamar dos
    veces no cambia nada salvo el `updated_at`.
    """
    account.is_archived = True
    account.save(update_fields=["is_archived", "updated_at"])
    return account
