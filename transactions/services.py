from datetime import date as date_cls
from decimal import Decimal
from typing import Optional

from django.db import transaction as db_transaction
from django.db.models import Q, QuerySet, Sum

from accounts.models import Account
from users.models import User

from .models import Transaction
from .types import TransactionCreateDTO

# --- Cálculo de balances ---


def _account_delta(tx: Transaction) -> Decimal:
    """
    Cuánto cambia `account.current_balance` por una transacción.

    En cuentas CREDIT, `current_balance` representa deuda:
    - EXPENSE / TRANSFER desde la tarjeta: aumenta deuda
    - INCOME hacia la tarjeta: reduce deuda (devolución/ajuste)

    En cuentas no crediticias, `current_balance` representa dinero propio:
    - INCOME:   +amount (entra a la cuenta)
    - EXPENSE:  -amount (sale de la cuenta)
    - TRANSFER: -amount (sale de la cuenta origen)
    """
    if tx.account.type == Account.Type.CREDIT:
        if tx.kind == Transaction.Kind.INCOME:
            return -tx.amount
        if tx.kind in (Transaction.Kind.EXPENSE, Transaction.Kind.TRANSFER):
            return tx.amount
        return Decimal("0")

    if tx.kind == Transaction.Kind.INCOME:
        return tx.amount
    if tx.kind == Transaction.Kind.EXPENSE:
        return -tx.amount
    if tx.kind == Transaction.Kind.TRANSFER:
        return -tx.amount
    return Decimal("0")


def _to_account_delta(tx: Transaction) -> Decimal:
    """
    Cuánto cambia `to_account.current_balance`.

    En una transferencia hacia CREDIT, el monto es un pago y reduce la deuda.
    En cuentas no crediticias, aumenta el dinero disponible.
    """
    if tx.kind == Transaction.Kind.TRANSFER and tx.to_account is not None:
        if tx.to_account.type == Account.Type.CREDIT:
            return -tx.amount
        return tx.amount
    return Decimal("0")


def compute_account_balance(account: Account) -> Decimal:
    """
    Calcula el balance actual de la cuenta desde cero: `initial_balance +
    sum(transactions)`. Sin efectos secundarios — devuelve el Decimal.

    Esta es la única fuente de verdad sobre cómo se calcula `current_balance`;
    el resto del código suma deltas incrementales (rápido) y este recompute
    se usa para reconciliar.
    """
    sums = Transaction.objects.filter(user=account.user).aggregate(
        income=Sum("amount", filter=Q(account=account, kind=Transaction.Kind.INCOME)),
        expense=Sum("amount", filter=Q(account=account, kind=Transaction.Kind.EXPENSE)),
        transfer_out=Sum(
            "amount", filter=Q(account=account, kind=Transaction.Kind.TRANSFER)
        ),
        transfer_in=Sum(
            "amount", filter=Q(to_account=account, kind=Transaction.Kind.TRANSFER)
        ),
    )
    income = sums["income"] or Decimal("0")
    expense = sums["expense"] or Decimal("0")
    transfer_out = sums["transfer_out"] or Decimal("0")
    transfer_in = sums["transfer_in"] or Decimal("0")

    if account.type == Account.Type.CREDIT:
        return account.initial_balance - income + expense + transfer_out - transfer_in
    return account.initial_balance + income - expense + transfer_in - transfer_out


def recompute_account_balance(account: Account) -> Account:
    """Variante con side-effect: recalcula `current_balance` y lo persiste."""
    account.current_balance = compute_account_balance(account)
    account.save(update_fields=["current_balance", "updated_at"])
    return account


# --- CRUD con manejo atómico de balances ---


def _lock_accounts(account_ids: list[int]) -> dict[int, Account]:
    """
    Lockea las cuentas afectadas para la transacción actual usando
    `select_for_update`. Ordena por id para evitar deadlocks cuando dos writers
    concurrentes intentan lockear el mismo par de cuentas en orden distinto.
    """
    ordered_ids = sorted(set(account_ids))
    qs = Account.objects.select_for_update().filter(id__in=ordered_ids).order_by("id")
    return {acc.id: acc for acc in qs}


@db_transaction.atomic
def create_transaction(*, user: User, data: TransactionCreateDTO) -> Transaction:
    """
    Crea una transacción y actualiza los balances de las cuentas afectadas
    atómicamente. Lockea las cuentas con `select_for_update` para evitar
    races con escritores concurrentes.
    """
    account_ids = [data.account.id]
    if data.to_account is not None:
        account_ids.append(data.to_account.id)
    locked = _lock_accounts(account_ids)

    tx = Transaction.objects.create(
        user=user,
        account=locked[data.account.id],
        to_account=locked.get(data.to_account.id) if data.to_account else None,
        category=data.category,
        kind=data.kind,
        amount=data.amount,
        date=data.date,
        description=data.description,
        tags=data.tags,
        is_hidden=data.is_hidden,
    )

    _apply_balance_delta(locked[data.account.id], _account_delta(tx))
    if tx.to_account_id is not None:
        _apply_balance_delta(locked[tx.to_account_id], _to_account_delta(tx))

    return tx


@db_transaction.atomic
def update_transaction(tx: Transaction, **fields) -> Transaction:
    """
    Actualiza una transacción y reconcilia los balances: revierte el impacto
    de la versión anterior, aplica el de la nueva. Maneja cambios de account,
    to_account, kind y amount sin perder consistencia.
    """
    if not fields:
        return tx

    # Snapshot del impacto previo antes de modificar
    old_account_id = tx.account_id
    old_to_account_id = tx.to_account_id
    old_account_delta = _account_delta(tx)
    old_to_account_delta = _to_account_delta(tx)

    # Aplicamos cambios al objeto en memoria
    for field_name, value in fields.items():
        setattr(tx, field_name, value)

    new_account_id = tx.account_id
    new_to_account_id = tx.to_account_id

    affected_ids = {
        i
        for i in (
            old_account_id,
            old_to_account_id,
            new_account_id,
            new_to_account_id,
        )
        if i is not None
    }
    locked = _lock_accounts(list(affected_ids))

    # 1) Revertir el impacto viejo
    _apply_balance_delta(locked[old_account_id], -old_account_delta)
    if old_to_account_id is not None:
        _apply_balance_delta(locked[old_to_account_id], -old_to_account_delta)

    # 2) Persistir los nuevos datos de la tx
    tx.save(update_fields=list(fields.keys()) + ["updated_at"])

    # 3) Aplicar el impacto nuevo
    _apply_balance_delta(locked[new_account_id], _account_delta(tx))
    if new_to_account_id is not None:
        _apply_balance_delta(locked[new_to_account_id], _to_account_delta(tx))

    return tx


@db_transaction.atomic
def delete_transaction(tx: Transaction) -> None:
    """Elimina la transacción y revierte el impacto de balance en las cuentas afectadas."""
    affected_ids = [tx.account_id]
    if tx.to_account_id is not None:
        affected_ids.append(tx.to_account_id)
    locked = _lock_accounts(affected_ids)

    _apply_balance_delta(locked[tx.account_id], -_account_delta(tx))
    if tx.to_account_id is not None:
        _apply_balance_delta(locked[tx.to_account_id], -_to_account_delta(tx))

    tx.delete()


def _apply_balance_delta(account: Account, delta: Decimal) -> None:
    """Suma `delta` al `current_balance` de la cuenta y persiste."""
    if delta == 0:
        return
    account.current_balance = account.current_balance + delta
    account.save(update_fields=["current_balance", "updated_at"])


# --- Listado con filtros ---


def list_user_transactions(
    user: User,
    *,
    kind: Optional[str] = None,
    category_id: Optional[int] = None,
    account_id: Optional[int] = None,
    date_from: Optional[date_cls] = None,
    date_to: Optional[date_cls] = None,
    month: Optional[str] = None,  # YYYY-MM
    year: Optional[str] = None,  # YYYY
    amount_min: Optional[Decimal] = None,
    amount_max: Optional[Decimal] = None,
    tag: Optional[str] = None,
    search: Optional[str] = None,
    include_hidden: bool = False,
) -> QuerySet[Transaction]:
    """
    Lista las transacciones del usuario aplicando los filtros recibidos.
    Todos los filtros son opcionales y se combinan con AND.

    `account_id` matchea tanto la cuenta origen como la cuenta destino — esto
    refleja "todo el movimiento de esa cuenta" en la UI.

    Por default oculta las transacciones con `is_hidden=True` (filtro visual,
    sin impacto en balances/budgets). Pasar `include_hidden=True` las incluye.
    """
    qs = Transaction.objects.filter(user=user).select_related(
        "account", "to_account", "category"
    )

    if not include_hidden:
        qs = qs.filter(is_hidden=False)

    if kind:
        qs = qs.filter(kind=kind)
    if category_id is not None:
        qs = qs.filter(category_id=category_id)
    if account_id is not None:
        qs = qs.filter(Q(account_id=account_id) | Q(to_account_id=account_id))

    if month:
        # Formato YYYY-MM
        year_part, month_part = month.split("-")
        qs = qs.filter(date__year=int(year_part), date__month=int(month_part))
    elif year:
        qs = qs.filter(date__year=int(year))

    if date_from:
        qs = qs.filter(date__gte=date_from)
    if date_to:
        qs = qs.filter(date__lte=date_to)

    if amount_min is not None:
        qs = qs.filter(amount__gte=amount_min)
    if amount_max is not None:
        qs = qs.filter(amount__lte=amount_max)

    if tag:
        # Match exacto: la lista JSON contiene este string
        qs = qs.filter(tags__contains=[tag])

    if search:
        qs = qs.filter(description__icontains=search)

    return qs
