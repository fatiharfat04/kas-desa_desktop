"""
services/dashboard_service.py — Data dashboard (semua angka dari DB).

Menyediakan: ringkasan kartu, deret bulanan pemasukan/pengeluaran,
rekap kategori pengeluaran, transaksi terbaru. Semua angka nyata dari
SQLite — tidak ada hardcoded value.
"""

from __future__ import annotations

import datetime as dt
import logging
from typing import Sequence

from sqlalchemy import case, func, select
from sqlalchemy.orm import joinedload

from core import permissions as perms
from core.auth import Session as AuthSession
from core.auth import require_session
from database.connection import session_scope
from database.models import (
    TX_ACTIVE,
    TX_EXPENSE,
    TX_INCOME,
    Category,
    Transaction,
)
from services.balance_service import BalanceSummary, get_summary

logger = logging.getLogger("kasdesa.dashboard")


def _require_view(sess: AuthSession | None) -> AuthSession:
    sess = sess or require_session()
    perms.require(sess, perms.PERM_DASHBOARD_VIEW)
    return sess


def get_dashboard_data(
    sess: AuthSession | None = None,
    start: dt.date | None = None,
    end: dt.date | None = None,
    months: int = 6,
) -> dict:
    """Seluruh data yang ditampilkan dashboard.

    - summary: saldo, total pemasukan, total pengeluaran, jumlah transaksi
    - monthly: deret (label bulan, income, expense) `months` bulan terakhir
    - expense_by_category: rekap pengeluaran per kategori pada rentang
    - recent: 10 transaksi terbaru (aktif maupun void, ditandai status)
    """
    _require_view(sess)

    summary = get_summary(sess, start, end)
    monthly = _monthly_series(months, start=start, end=end)
    expense_by_category = _expense_by_category(start, end)
    recent = _recent_transactions(10)

    return {
        "summary": summary,
        "monthly": monthly,
        "expense_by_category": expense_by_category,
        "recent": recent,
        "range": (start, end),
    }


def _monthly_series(
    months: int,
    start: dt.date | None = None,
    end: dt.date | None = None,
) -> list[dict]:
    """Deret pemasukan/pengeluaran per bulan (n bulan terakhir)."""
    from utils.date_format import last_n_months

    pairs = last_n_months(months)
    with session_scope() as db:
        result = []
        for year, month in pairs:
            m_start = dt.date(year, month, 1)
            if month == 12:
                m_end = dt.date(year, 12, 31)
            else:
                m_end = dt.date(year, month + 1, 1) - dt.timedelta(days=1)

            # Terapkan filter rentang dashboard bila ada
            eff_start = max(m_start, start) if start else m_start
            eff_end = min(m_end, end) if end else m_end

            if eff_start > eff_end:
                result.append({
                    "year": year, "month": month,
                    "income": 0, "expense": 0,
                })
                continue

            stmt = select(
                func.coalesce(
                    func.sum(case(
                        (Transaction.transaction_type == TX_INCOME,
                         Transaction.amount), else_=0)), 0),
                func.coalesce(
                    func.sum(case(
                        (Transaction.transaction_type == TX_EXPENSE,
                         Transaction.amount), else_=0)), 0),
            ).where(
                Transaction.status == TX_ACTIVE,
                Transaction.transaction_date >= eff_start,
                Transaction.transaction_date <= eff_end,
            )
            income, expense = db.execute(stmt).one()
            result.append({
                "year": year, "month": month,
                "income": int(income), "expense": int(expense),
            })
        return result


def _expense_by_category(
    start: dt.date | None, end: dt.date | None
) -> list[dict]:
    stmt = (
        select(
            Category.name,
            func.coalesce(func.sum(Transaction.amount), 0).label("total"),
            func.count(Transaction.id).label("cnt"),
        )
        .join(Category, Transaction.category_id == Category.id)
        .where(
            Transaction.status == TX_ACTIVE,
            Transaction.transaction_type == TX_EXPENSE,
        )
        .group_by(Category.id, Category.name)
        .order_by(func.sum(Transaction.amount).desc())
    )
    if start is not None:
        stmt = stmt.where(Transaction.transaction_date >= start)
    if end is not None:
        stmt = stmt.where(Transaction.transaction_date <= end)

    with session_scope() as db:
        return [
            {"name": name, "total": int(total), "count": int(cnt)}
            for name, total, cnt in db.execute(stmt).all()
        ]


def _recent_transactions(limit: int = 10) -> list[dict]:
    stmt = (
        select(Transaction)
        .options(joinedload(Transaction.category))
        .order_by(
            Transaction.transaction_date.desc(), Transaction.id.desc()
        )
        .limit(limit)
    )
    with session_scope() as db:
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
                "status": t.status,
                "source_or_recipient": t.source_or_recipient,
            }
            for t in rows
        ]
