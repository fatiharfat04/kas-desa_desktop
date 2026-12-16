"""
Phase 8 & 9 — Pengujian saldo kas, laporan keuangan, ekspor PDF/Excel.
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("KAS_DESA_DATA_DIR", str(tmp_path))

    from database import connection, initialization

    initialization.initialize_database(tmp_path / "test.db")

    from core.auth import clear_session
    from services import auth_service, settings_service

    auth_service.create_first_admin("admin", "Administrator", "Admin1234!")
    auth_service.create_user(
        "bendahara1", "Bendahara Satu", "Password1!", "Bendahara"
    )
    admin = auth_service.login("admin", "Admin1234!")
    # Lengkapi data desa + saldo awal agar gerbang onboarding terbuka
    settings_service.update_settings(
        admin, village_name="Desa Uji", starting_balance=1_000_000
    )
    bend = auth_service.login("bendahara1", "Password1!")
    yield {"admin": admin, "bendahara": bend, "tmp": tmp_path}

    clear_session()
    connection.dispose_engine()
    monkeypatch.delenv("KAS_DESA_DATA_DIR", raising=False)


def _cat_id(sess, name, tx_type):
    from services import category_service

    for c in category_service.list_categories(
        sess, transaction_type=tx_type, active_only=True
    ):
        if c.name == name:
            return c.id
    raise AssertionError(f"kategori {name} tidak ada")


def _add_income(sess, amount, date=None, name="Dana Desa"):
    from services import transaction_service

    return transaction_service.create_transaction(
        sess,
        {
            "transaction_date": date or dt.date.today(),
            "category_id": _cat_id(sess, name, "INCOME"),
            "source_or_recipient": "Sumber Uji",
            "amount": amount,
            "description": "Masuk uji",
        },
        "INCOME",
    )


def _add_expense(sess, amount, date=None, name="Operasional Desa"):
    from services import transaction_service

    return transaction_service.create_transaction(
        sess,
        {
            "transaction_date": date or dt.date.today(),
            "category_id": _cat_id(sess, name, "EXPENSE"),
            "source_or_recipient": "Toko Uji",
            "amount": amount,
            "description": "Keluar uji",
        },
        "EXPENSE",
    )


# --------------------------------------------------------------------------- #
# Phase 8 — Saldo
# --------------------------------------------------------------------------- #

def test_balance_formula(env):
    from services import balance_service

    sess = env["admin"]
    _add_income(sess, 500_000)
    _add_expense(sess, 200_000)

    s = balance_service.get_summary(sess)
    assert s.starting_balance == 1_000_000
    assert s.total_income == 500_000
    assert s.total_expense == 200_000
    assert s.balance == 1_000_000 + 500_000 - 200_000
    assert s.transaction_count == 2


def test_balance_ignores_voided(env):
    from services import balance_service, transaction_service

    sess = env["admin"]
    tx = _add_income(sess, 300_000)
    _add_expense(sess, 100_000)

    transaction_service.void_transaction(sess, tx.id)

    s = balance_service.get_summary(sess)
    assert s.total_income == 0
    assert s.balance == 1_000_000 - 100_000


def test_balance_never_negative(env):
    """Saldo akhir tidak boleh negatif — pengeluaran ditolak lebih dulu."""
    from core.exceptions import InsufficientBalanceError
    from services import balance_service, transaction_service

    sess = env["admin"]
    with pytest.raises(InsufficientBalanceError):
        _add_expense(sess, 2_000_000)

    s = balance_service.get_summary(sess)
    assert s.balance >= 0


def test_period_opening_closing_consistent(env):
    from services import balance_service

    sess = env["admin"]
    _add_income(sess, 100_000, date=dt.date(2026, 1, 10))
    _add_income(sess, 200_000, date=dt.date(2026, 2, 10))
    _add_expense(sess, 50_000, date=dt.date(2026, 2, 20))

    # Periode Februari: saldo awal = saldo sampai 31 Januari
    p = balance_service.get_period_balance(
        sess, dt.date(2026, 2, 1), dt.date(2026, 2, 28)
    )
    assert p["opening_balance"] == 1_000_000 + 100_000
    assert p["total_income"] == 200_000
    assert p["total_expense"] == 50_000
    assert p["closing_balance"] == (
        p["opening_balance"] + p["total_income"] - p["total_expense"]
    )


def test_invalid_date_range_rejected(env):
    from core.exceptions import ValidationError
    from services import balance_service

    with pytest.raises(ValidationError):
        balance_service.get_period_balance(
            env["admin"], dt.date(2026, 3, 1), dt.date(2026, 2, 1)
        )


def test_breakdown_only_active(env):
    from services import balance_service, transaction_service

    sess = env["admin"]
    tx = _add_income(sess, 123_000)
    transaction_service.void_transaction(sess, tx.id)

    rows = balance_service.list_balance_breakdown(sess)
    assert all(r["id"] != tx.id for r in rows)


def test_bendahara_can_view_but_not_edit_balance(env):
    from core.exceptions import PermissionDeniedError
    from services import balance_service, settings_service

    bend = env["bendahara"]
    s = balance_service.get_summary(bend)
    assert s.balance == 1_000_000

    with pytest.raises(PermissionDeniedError):
        settings_service.update_settings(bend, starting_balance=0)


# --------------------------------------------------------------------------- #
# Phase 9 — Laporan
# --------------------------------------------------------------------------- #

def test_all_report_types_build(env):
    from services import report_service

    sess = env["admin"]
    _add_income(sess, 400_000, date=dt.date(2026, 3, 5))
    _add_expense(sess, 150_000, date=dt.date(2026, 3, 8))

    start, end = dt.date(2026, 3, 1), dt.date(2026, 3, 31)
    for key in report_service.REPORT_TYPES:
        r = report_service.build_report(sess, key, start, end)
        assert r.report_type == key
        assert r.title == report_service.REPORT_TYPES[key]
        assert isinstance(r.rows, list)
        assert r.columns, f"{key} tanpa kolom"


def test_income_report_totals_match_transactions(env):
    from services import report_service, transaction_service

    sess = env["admin"]
    _add_income(sess, 400_000, date=dt.date(2026, 3, 5))
    _add_income(sess, 600_000, date=dt.date(2026, 3, 6))
    _add_income(sess, 999_999, date=dt.date(2026, 4, 1))  # di luar periode

    start, end = dt.date(2026, 3, 1), dt.date(2026, 3, 31)
    r = report_service.build_report(sess, "income", start, end)
    assert len(r.rows) == 2
    assert r.totals["amount"] == 1_000_000

    # Konsisten dengan data mentah
    rows, _ = transaction_service.list_transactions(
        sess, "INCOME", start=start, end=end
    )
    assert sum(x.amount for x in rows) == r.totals["amount"]


def test_balance_report_matches_period_balance(env):
    from services import balance_service, report_service

    sess = env["admin"]
    _add_income(sess, 700_000, date=dt.date(2026, 2, 10))
    _add_expense(sess, 250_000, date=dt.date(2026, 2, 15))

    start, end = dt.date(2026, 2, 1), dt.date(2026, 2, 28)
    r = report_service.build_report(sess, "balance", start, end)
    p = balance_service.get_period_balance(sess, start, end)
    assert r.totals["closing"] == p["closing_balance"]
    assert r.totals["income"] == p["total_income"]
    assert r.totals["expense"] == p["total_expense"]


def test_cashflow_running_balance_correct(env):
    from services import report_service

    sess = env["admin"]
    _add_income(sess, 500_000, date=dt.date(2026, 1, 5))
    _add_expense(sess, 200_000, date=dt.date(2026, 1, 10))
    _add_expense(sess, 100_000, date=dt.date(2026, 1, 20))

    r = report_service.build_report(
        sess, "cashflow", dt.date(2026, 1, 1), dt.date(2026, 1, 31)
    )
    # Saldo berjalan: 1.000.000 → +500rb → −200rb → −100rb
    assert r.rows[0]["running"] == 1_500_000
    assert r.rows[1]["running"] == 1_300_000
    assert r.rows[2]["running"] == 1_200_000
    assert r.totals["running"] == 1_200_000


def test_report_requires_permission(env):
    from core.exceptions import AuthError, PermissionDeniedError
    from services import auth_service, report_service

    from core.auth import clear_session

    # Pengguna tanpa sesi → ditolak
    clear_session()
    with pytest.raises((AuthError, PermissionDeniedError)):
        report_service.build_report(
            None, "income", dt.date(2026, 1, 1), dt.date(2026, 12, 31)
        )

    # Kembalikan sesi admin untuk tes berikutnya
    env["admin"] = auth_service.login("admin", "Admin1234!")


def test_invalid_report_type_rejected(env):
    from core.exceptions import ValidationError
    from services import report_service

    with pytest.raises(ValidationError):
        report_service.build_report(
            env["admin"], "tidak-ada", dt.date(2026, 1, 1),
            dt.date(2026, 1, 31),
        )


# --------------------------------------------------------------------------- #
# Ekspor PDF & Excel
# --------------------------------------------------------------------------- #

def test_export_pdf_creates_valid_file(env):
    from services import export_service, report_service

    sess = env["admin"]
    _add_income(sess, 300_000, date=dt.date(2026, 3, 5))

    report = report_service.build_report(
        sess, "income", dt.date(2026, 3, 1), dt.date(2026, 3, 31)
    )
    out = env["tmp"] / "laporan.pdf"
    path = export_service.export_pdf(sess, report, out)

    assert path.exists()
    assert path.stat().st_size > 500
    with open(path, "rb") as f:
        assert f.read(5) == b"%PDF-"


def test_export_excel_creates_readable_file(env):
    from openpyxl import load_workbook

    from services import export_service, report_service

    sess = env["admin"]
    _add_income(sess, 300_000, date=dt.date(2026, 3, 5))
    _add_expense(sess, 100_000, date=dt.date(2026, 3, 6))

    report = report_service.build_report(
        sess, "expense", dt.date(2026, 3, 1), dt.date(2026, 3, 31)
    )
    out = env["tmp"] / "laporan.xlsx"
    path = export_service.export_excel(sess, report, out)

    assert path.exists()
    wb = load_workbook(path)
    ws = wb.active
    # Identitas + judul + header kolom + data
    assert "Laporan Pengeluaran" in str(ws["A3"].value)
    values = [str(c.value) for row in ws.iter_rows() for c in row]
    assert any("Toko Uji" in v for v in values)


def test_long_report_text_wraps_in_pdf_and_excel(env):
    from openpyxl import load_workbook
    from pypdf import PdfReader

    from services import export_service, report_service, transaction_service

    sess = env["admin"]
    description = (
        "Pengadaan material kegiatan pembangunan jalan desa dari pemasok lokal "
        "dengan pemeriksaan dan persetujuan bendahara"
    )
    transaction_service.create_transaction(
        sess,
        {
            "transaction_date": dt.date.today(),
            "category_id": _cat_id(sess, "Dana Desa", "INCOME"),
            "source_or_recipient": "Pemerintah Desa",
            "amount": 100_000,
            "description": description,
            "receipt_number": "BUKTI-PANJANG-001",
        },
        "INCOME",
    )
    today = dt.date.today()
    report = report_service.build_report(sess, "income", today, today)

    pdf_path = export_service.export_pdf(
        sess, report, env["tmp"] / "laporan-panjang.pdf"
    )
    extracted = " ".join(
        PdfReader(pdf_path).pages[0].extract_text().split()
    )
    assert description in extracted
    assert "BUKTI-PANJANG-001" in extracted

    excel_path = export_service.export_excel(
        sess, report, env["tmp"] / "laporan-panjang.xlsx"
    )
    worksheet = load_workbook(excel_path).active
    assert worksheet["E8"].value == description
    assert worksheet["E8"].alignment.wrap_text is True


def test_export_audited(env):
    from database.connection import session_scope
    from database.models import AuditLog
    from services import export_service, report_service

    sess = env["admin"]
    report = report_service.build_report(
        sess, "income", dt.date(2026, 3, 1), dt.date(2026, 3, 31)
    )
    export_service.export_pdf(sess, report, env["tmp"] / "a.pdf")
    export_service.export_excel(sess, report, env["tmp"] / "a.xlsx")

    with session_scope() as db:
        actions = {a.action for a in db.query(AuditLog).all()}
    assert {"EXPORT_PDF", "EXPORT_EXCEL"} <= actions


def test_bendahara_can_export(env):
    from services import export_service, report_service

    bend = env["bendahara"]
    report = report_service.build_report(
        bend, "income", dt.date(2026, 3, 1), dt.date(2026, 3, 31)
    )
    path = export_service.export_pdf(bend, report, env["tmp"] / "bend.pdf")
    assert path.exists()


def test_dashboard_expense_categories_stay_in_sync(env):
    from services import dashboard_service, transaction_service

    sess = env["admin"]
    today = dt.date.today()
    first = _add_expense(sess, 120_000, date=today)
    second = _add_expense(
        sess, 80_000, date=today, name="Belanja Modal"
    )

    data = dashboard_service.get_dashboard_data(sess, today, today)
    categories = {
        row["name"]: (row["total"], row["count"])
        for row in data["expense_by_category"]
    }
    assert categories["Operasional Desa"] == (120_000, 1)
    assert categories["Belanja Modal"] == (80_000, 1)

    transaction_service.void_transaction(sess, first.id)
    refreshed = dashboard_service.get_dashboard_data(sess, today, today)
    assert refreshed["expense_by_category"] == [
        {"name": "Belanja Modal", "total": 80_000, "count": 1}
    ]


def test_dashboard_category_chart_replaces_stale_empty_state(env):
    import customtkinter as ctk

    from services import transaction_service
    from views.dashboard_view import DashboardView

    app = ctk.CTk()
    try:
        app.geometry("1366x768")
        dashboard = DashboardView(app, env["admin"])
        dashboard.pack(fill="both", expand=True)
        app.update()
        dashboard.refresh()

        assert any(
            isinstance(widget, ctk.CTkLabel)
            and widget.cget("text") == "Belum ada data pengeluaran."
            for widget in dashboard.frame_chart_category.winfo_children()
        )

        expense = _add_expense(env["admin"], 75_000)
        dashboard.refresh()
        assert dashboard._expense_cats == [
            {"name": "Operasional Desa", "total": 75_000, "count": 1}
        ]
        assert not any(
            isinstance(widget, ctk.CTkLabel)
            and widget.cget("text") == "Belum ada data pengeluaran."
            for widget in dashboard.frame_chart_category.winfo_children()
        )

        transaction_service.void_transaction(env["admin"], expense.id)
        dashboard.refresh()
        empty_labels = [
            widget
            for widget in dashboard.frame_chart_category.winfo_children()
            if isinstance(widget, ctk.CTkLabel)
            and widget.cget("text") == "Belum ada data pengeluaran."
        ]
        assert len(empty_labels) == 1
    finally:
        app.destroy()
