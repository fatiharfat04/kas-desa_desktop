"""
services/report_service.py — Penyusunan laporan keuangan per periode.

Jenis laporan:
  income     — rincian pemasukan periode
  expense    — rincian pengeluaran periode
  cashflow   — arus kas (pemasukan & pengeluaran harian/bulanan)
  category   — rekap total per kategori
  monthly    — rekap bulanan (tahun berjalan / rentang)
  yearly     — rekap tahunan
  balance    — ringkasan saldo (saldo awal/akhir periode)

Semua angka dihitung dari database yang sama — hasil ekspor dijamin
sama dengan tampilan laporan.
"""

from __future__ import annotations

import datetime as dt
import logging
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import case, func, select
from sqlalchemy.orm import joinedload

from core import permissions as perms
from core.auth import Session as AuthSession
from core.auth import require_session
from core.exceptions import ValidationError
from core.validators import validate_date_range
from database.connection import session_scope
from database.models import (
    TX_ACTIVE,
    TX_EXPENSE,
    TX_INCOME,
    Category,
    Transaction,
)
from services.balance_service import get_period_balance

logger = logging.getLogger("kasdesa.report")

REPORT_TYPES = {
    "income": "Laporan Pemasukan",
    "expense": "Laporan Pengeluaran",
    "cashflow": "Laporan Arus Kas",
    "category": "Rekap per Kategori",
    "monthly": "Rekap Bulanan",
    "yearly": "Rekap Tahunan",
    "balance": "Ringkasan Saldo",
}


@dataclass
class ReportResult:
    report_type: str
    title: str
    start: dt.date
    end: dt.date
    generated_at: dt.datetime
    village: dict
    columns: list[dict]           # {key, title, align}
    rows: list[dict]
    totals: dict[str, Any] = field(default_factory=dict)
    period: dict = field(default_factory=dict)


def _require(sess: AuthSession | None) -> AuthSession:
    sess = sess or require_session()
    perms.require(sess, perms.PERM_REPORT_VIEW)
    return sess


def _village_info(db) -> dict:
    from database.models import VillageSettings

    row = db.get(VillageSettings, 1)
    if row is None:
        return {"village_name": "", "subdistrict": "", "regency": "",
                "province": "", "address": ""}
    return {
        "village_name": row.village_name or "",
        "subdistrict": row.subdistrict or "",
        "regency": row.regency or "",
        "province": row.province or "",
        "address": row.address or "",
    }


def build_report(
    sess: AuthSession | None,
    report_type: str,
    start: dt.date,
    end: dt.date,
    transaction_type: str | None = None,
    category_id: int | None = None,
) -> ReportResult:
    """Bangun laporan sesuai jenis + filter. Satu sumber kebenaran."""
    actor = _require(sess)
    if report_type not in REPORT_TYPES:
        raise ValidationError(f"Jenis laporan tidak dikenal: '{report_type}'.")
    start, end = validate_date_range(start, end)

    with session_scope() as db:
        village = _village_info(db)
        period = get_period_balance(actor, start, end)

        builder = {
            "income": _report_income,
            "expense": _report_expense,
            "cashflow": _report_cashflow,
            "category": _report_category,
            "monthly": _report_monthly,
            "yearly": _report_yearly,
            "balance": _report_balance,
        }[report_type]

        columns, rows, totals = builder(
            db, start, end, transaction_type, category_id, period
        )

        return ReportResult(
            report_type=report_type,
            title=REPORT_TYPES[report_type],
            start=start,
            end=end,
            generated_at=dt.datetime.now(),
            village=village,
            columns=columns,
            rows=rows,
            totals=totals,
            period=period,
        )


# --------------------------------------------------------------------------- #
# Query dasar rincian
# --------------------------------------------------------------------------- #

def _detail_rows(db, start, end, tx_type, category_id):
    stmt = (
        select(Transaction)
        .options(joinedload(Transaction.category))
        .where(
            Transaction.status == TX_ACTIVE,
            Transaction.transaction_date >= start,
            Transaction.transaction_date <= end,
        )
        .order_by(Transaction.transaction_date.asc(), Transaction.id.asc())
    )
    if tx_type:
        stmt = stmt.where(Transaction.transaction_type == tx_type)
    if category_id:
        stmt = stmt.where(Transaction.category_id == category_id)
    return list(db.execute(stmt).unique().scalars().all())


def _report_income(db, start, end, tx_type, category_id, period):
    rows_tx = _detail_rows(db, start, end, tx_type or TX_INCOME, category_id)
    columns = [
        {"key": "code", "title": "Kode", "align": "left"},
        {"key": "date", "title": "Tanggal", "align": "center"},
        {"key": "category", "title": "Kategori", "align": "left"},
        {"key": "source", "title": "Sumber", "align": "left"},
        {"key": "description", "title": "Keterangan", "align": "left"},
        {"key": "receipt", "title": "No. Bukti", "align": "left"},
        {"key": "amount", "title": "Nominal", "align": "right"},
    ]
    rows = [
        {
            "code": t.transaction_code,
            "date": t.transaction_date,
            "category": t.category.name if t.category else "-",
            "source": t.source_or_recipient,
            "description": t.description or "-",
            "receipt": t.receipt_number or "-",
            "amount": t.amount,
        }
        for t in rows_tx
    ]
    totals = {"amount": sum(r["amount"] for r in rows)}
    return columns, rows, totals


def _report_expense(db, start, end, tx_type, category_id, period):
    columns, rows, totals = _report_income(
        db, start, end, TX_EXPENSE, category_id, period
    )
    columns[3]["title"] = "Penerima"
    return columns, rows, totals


def _report_cashflow(db, start, end, tx_type, category_id, period):
    """Arus kas harian: pemasukan, pengeluaran, net, saldo berjalan."""
    stmt = (
        select(
            Transaction.transaction_date.label("d"),
            func.coalesce(
                func.sum(case(
                    (Transaction.transaction_type == TX_INCOME,
                     Transaction.amount), else_=0)), 0),
            func.coalesce(
                func.sum(case(
                    (Transaction.transaction_type == TX_EXPENSE,
                     Transaction.amount), else_=0)), 0),
        )
        .where(
            Transaction.status == TX_ACTIVE,
            Transaction.transaction_date >= start,
            Transaction.transaction_date <= end,
        )
        .group_by(Transaction.transaction_date)
        .order_by(Transaction.transaction_date.asc())
    )
    if tx_type:
        stmt = stmt.where(Transaction.transaction_type == tx_type)
    if category_id:
        stmt = stmt.where(Transaction.category_id == category_id)

    columns = [
        {"key": "date", "title": "Tanggal", "align": "center"},
        {"key": "income", "title": "Pemasukan", "align": "right"},
        {"key": "expense", "title": "Pengeluaran", "align": "right"},
        {"key": "net", "title": "Net (In − Out)", "align": "right"},
        {"key": "running", "title": "Saldo Berjalan", "align": "right"},
    ]

    running = period["opening_balance"]
    rows = []
    for d, inc, exp in db.execute(stmt).all():
        inc, exp = int(inc), int(exp)
        running += inc - exp
        rows.append({
            "date": d, "income": inc, "expense": exp,
            "net": inc - exp, "running": running,
        })

    totals = {
        "income": sum(r["income"] for r in rows),
        "expense": sum(r["expense"] for r in rows),
        "net": sum(r["net"] for r in rows),
        "running": running,
    }
    return columns, rows, totals


def _report_category(db, start, end, tx_type, category_id, period):
    tt = tx_type or TX_EXPENSE  # default rekap pengeluaran
    stmt = (
        select(
            Category.name,
            Transaction.transaction_type,
            func.count(Transaction.id),
            func.coalesce(func.sum(Transaction.amount), 0),
        )
        .join(Category, Transaction.category_id == Category.id)
        .where(
            Transaction.status == TX_ACTIVE,
            Transaction.transaction_date >= start,
            Transaction.transaction_date <= end,
            Transaction.transaction_type == tt,
        )
        .group_by(Category.id, Category.name, Transaction.transaction_type)
        .order_by(func.sum(Transaction.amount).desc())
    )
    if category_id:
        stmt = stmt.where(Transaction.category_id == category_id)

    columns = [
        {"key": "category", "title": "Kategori", "align": "left"},
        {"key": "count", "title": "Jumlah Transaksi", "align": "center"},
        {"key": "amount", "title": "Total Nominal", "align": "right"},
    ]
    rows = [
        {"category": name, "count": int(cnt), "amount": int(total)}
        for name, _t, cnt, total in db.execute(stmt).all()
    ]
    totals = {
        "count": sum(r["count"] for r in rows),
        "amount": sum(r["amount"] for r in rows),
    }
    return columns, rows, totals


def _report_monthly(db, start, end, tx_type, category_id, period):
    stmt = (
        select(
            func.strftime("%Y-%m", Transaction.transaction_date).label("ym"),
            func.coalesce(
                func.sum(case(
                    (Transaction.transaction_type == TX_INCOME,
                     Transaction.amount), else_=0)), 0),
            func.coalesce(
                func.sum(case(
                    (Transaction.transaction_type == TX_EXPENSE,
                     Transaction.amount), else_=0)), 0),
            func.count(Transaction.id),
        )
        .where(
            Transaction.status == TX_ACTIVE,
            Transaction.transaction_date >= start,
            Transaction.transaction_date <= end,
        )
        .group_by("ym")
        .order_by("ym")
    )
    if tx_type:
        stmt = stmt.where(Transaction.transaction_type == tx_type)
    if category_id:
        stmt = stmt.where(Transaction.category_id == category_id)

    columns = [
        {"key": "month", "title": "Bulan", "align": "left"},
        {"key": "income", "title": "Pemasukan", "align": "right"},
        {"key": "expense", "title": "Pengeluaran", "align": "right"},
        {"key": "net", "title": "Net", "align": "right"},
    ]
    rows = []
    for ym, inc, exp, _cnt in db.execute(stmt).all():
        inc, exp = int(inc), int(exp)
        y, m = ym.split("-")
        from utils.date_format import format_month_id

        rows.append({
            "month": format_month_id(int(y), int(m)),
            "income": inc, "expense": exp, "net": inc - exp,
        })
    totals = {
        "income": sum(r["income"] for r in rows),
        "expense": sum(r["expense"] for r in rows),
        "net": sum(r["net"] for r in rows),
    }
    return columns, rows, totals


def _report_yearly(db, start, end, tx_type, category_id, period):
    stmt = (
        select(
            func.strftime("%Y", Transaction.transaction_date).label("y"),
            func.coalesce(
                func.sum(case(
                    (Transaction.transaction_type == TX_INCOME,
                     Transaction.amount), else_=0)), 0),
            func.coalesce(
                func.sum(case(
                    (Transaction.transaction_type == TX_EXPENSE,
                     Transaction.amount), else_=0)), 0),
            func.count(Transaction.id),
        )
        .where(
            Transaction.status == TX_ACTIVE,
            Transaction.transaction_date >= start,
            Transaction.transaction_date <= end,
        )
        .group_by("y")
        .order_by("y")
    )
    if tx_type:
        stmt = stmt.where(Transaction.transaction_type == tx_type)
    if category_id:
        stmt = stmt.where(Transaction.category_id == category_id)

    columns = [
        {"key": "year", "title": "Tahun", "align": "center"},
        {"key": "income", "title": "Pemasukan", "align": "right"},
        {"key": "expense", "title": "Pengeluaran", "align": "right"},
        {"key": "net", "title": "Net", "align": "right"},
    ]
    rows = []
    for y, inc, exp, _cnt in db.execute(stmt).all():
        inc, exp = int(inc), int(exp)
        rows.append({"year": y, "income": inc, "expense": exp,
                     "net": inc - exp})
    totals = {
        "income": sum(r["income"] for r in rows),
        "expense": sum(r["expense"] for r in rows),
        "net": sum(r["net"] for r in rows),
    }
    return columns, rows, totals


def _report_balance(db, start, end, tx_type, category_id, period):
    columns = [
        {"key": "item", "title": "Uraian", "align": "left"},
        {"key": "amount", "title": "Nominal", "align": "right"},
    ]
    rows = [
        {"item": "Saldo Awal Desa", "amount": period["starting_balance"]},
        {"item": f"Saldo Awal Periode ({start:%d/%m/%Y})",
         "amount": period["opening_balance"]},
        {"item": "Total Pemasukan Periode",
         "amount": period["total_income"]},
        {"item": "Total Pengeluaran Periode",
         "amount": period["total_expense"]},
        {"item": f"Saldo Akhir Periode ({end:%d/%m/%Y})",
         "amount": period["closing_balance"]},
    ]
    totals = {
        "income": period["total_income"],
        "expense": period["total_expense"],
        "closing": period["closing_balance"],
    }
    return columns, rows, totals
