"""
services/balance_service.py — Perhitungan saldo (service layer).

Aturan (ADR-03): saldo SELALU diturunkan dari transaksi, tidak pernah
disimpan sebagai angka yang diubah manual.

    Saldo = starting_balance + SUM(INCOME aktif) − SUM(EXPENSE aktif)

Saldo awal periode = saldo sampai (tanggal awal − 1 hari).
"""

from __future__ import annotations

import datetime as dt
import logging
from dataclasses import dataclass

from sqlalchemy import case, func, select

from core import permissions as perms
from core.auth import Session as AuthSession
from core.auth import require_session
from database.connection import session_scope
from database.models import (
    TX_ACTIVE,
    TX_EXPENSE,
    TX_INCOME,
    Transaction,
    VillageSettings,
)

logger = logging.getLogger("kasdesa.balance")


@dataclass
class BalanceSummary:
    starting_balance: int
    total_income: int
    total_expense: int
    balance: int
    transaction_count: int

    @property
    def net(self) -> int:
        return self.total_income - self.total_expense


def _require_view(sess: AuthSession | None) -> AuthSession:
    sess = sess or require_session()
    perms.require(sess, perms.PERM_BALANCE_VIEW)
    return sess


def _get_starting_balance(db) -> int:
    row = db.get(VillageSettings, 1)
    return int(row.starting_balance) if row and row.starting_balance else 0


def _aggregate(db, start: dt.date | None, end: dt.date | None):
    """Return (total_income, total_expense, count) untuk rentang aktif."""
    income_expr = func.coalesce(
        func.sum(
            case((Transaction.transaction_type == TX_INCOME, Transaction.amount), else_=0)
        ),
        0,
    )
    expense_expr = func.coalesce(
        func.sum(
            case((Transaction.transaction_type == TX_EXPENSE, Transaction.amount), else_=0)
        ),
        0,
    )
    stmt = select(income_expr, expense_expr, func.count(Transaction.id))
    stmt = stmt.where(Transaction.status == TX_ACTIVE)
    if start is not None:
        stmt = stmt.where(Transaction.transaction_date >= start)
    if end is not None:
        stmt = stmt.where(Transaction.transaction_date <= end)
    row = db.execute(stmt).one()
    return int(row[0]), int(row[1]), int(row[2])


def get_summary(
    sess: AuthSession | None = None,
    start: dt.date | None = None,
    end: dt.date | None = None,
) -> BalanceSummary:
    """Ringkasan saldo untuk rentang (default: seluruh data).

    balance = starting_balance + income − expense (hanya transaksi aktif).
    """
    _require_view(sess)
    with session_scope() as db:
        starting = _get_starting_balance(db)
        income, expense, count = _aggregate(db, start, end)
        balance = starting + income - expense
        return BalanceSummary(
            starting_balance=starting,
            total_income=income,
            total_expense=expense,
            balance=balance,
            transaction_count=count,
        )


def get_balance_up_to(sess: AuthSession | None, date_inclusive: dt.date) -> int:
    """Saldo aktif sampai tanggal tertentu (inklusif)."""
    _require_view(sess)
    with session_scope() as db:
        starting = _get_starting_balance(db)
        income, expense, _ = _aggregate(db, None, date_inclusive)
        return starting + income - expense


def get_period_balance(
    sess: AuthSession | None, start: dt.date, end: dt.date
) -> dict:
    """Saldo awal/akhir periode + total pemasukan/pengeluaran periode.

    Dipakai laporan (Phase 9) dan halaman Saldo Kas (Phase 8).
    """
    _require_view(sess)
    if start > end:
        from core.exceptions import ValidationError

        raise ValidationError("Tanggal awal melebihi tanggal akhir.",
                              field="date_range")

    with session_scope() as db:
        starting = _get_starting_balance(db)
        # saldo sampai sehari sebelum periode
        prev_end = start - dt.timedelta(days=1)
        prev_income, prev_expense, _ = _aggregate(db, None, prev_end)
        opening = starting + prev_income - prev_expense

        income, expense, count = _aggregate(db, start, end)
        closing = opening + income - expense

        return {
            "starting_balance": starting,
            "opening_balance": opening,
            "total_income": income,
            "total_expense": expense,
            "closing_balance": closing,
            "transaction_count": count,
            "start": start,
            "end": end,
        }


def list_balance_breakdown(
    sess: AuthSession | None,
    start: dt.date | None = None,
    end: dt.date | None = None,
) -> list[dict]:
    """Rincian transaksi pembentuk saldo (untuk rekonsiliasi)."""
    _require_view(sess)
    from sqlalchemy.orm import joinedload

    with session_scope() as db:
        stmt = (
            select(Transaction)
            .options(joinedload(Transaction.category))
            .where(Transaction.status == TX_ACTIVE)
            .order_by(Transaction.transaction_date.desc(), Transaction.id.desc())
        )
        if start is not None:
            stmt = stmt.where(Transaction.transaction_date >= start)
        if end is not None:
            stmt = stmt.where(Transaction.transaction_date <= end)

        rows = db.execute(stmt).unique().scalars().all()
        return [
            {
                "id": t.id,
                "code": t.transaction_code,
                "date": t.transaction_date,
                "type": t.transaction_type,
                "category": t.category.name if t.category else "-",
                "amount": t.amount,
                "description": t.description or "",
                "source_or_recipient": t.source_or_recipient,
            }
            for t in rows
        ]
