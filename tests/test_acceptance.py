"""
Phase 12 — Acceptance testing (master prompt bagian 12.B).

Menjalankan 14 skenario penerimaan secara berurutan pada database
sementara (KAS_DESA_DATA_DIR → tmp), tanpa menyentuh data produksi.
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
    from services import auth_service

    # Tidak ada akun default permanen — Admin pertama dibuat seperti
    # layar setup (hanya saat tabel kosong).
    auth_service.create_first_admin("admin", "Administrator", "Admin1234!")

    yield {"tmp": tmp_path}

    clear_session()
    connection.dispose_engine()
    monkeypatch.delenv("KAS_DESA_DATA_DIR", raising=False)


def test_acceptance_scenarios_1_to_14(env):
    """Skenario penerimaan 1–14 dalam satu alur end-to-end."""
    from core.exceptions import PermissionDeniedError
    from services import (
        auth_service,
        backup_service,
        category_service,
        dashboard_service,
        export_service,
        report_service,
        settings_service,
        transaction_service,
        user_service,
    )

    tmp = env["tmp"]

    # --- 1. Admin login -------------------------------------------------- #
    admin = auth_service.login("admin", "Admin1234!")
    assert admin.role_name == "Admin"

    # --- 2. Admin membuat akun Bendahara --------------------------------- #
    user_service.create_user(
        admin, "bendahara1", "Bendahara Satu", "Password1!", "Bendahara"
    )

    # --- 3. Bendahara login ---------------------------------------------- #
    bend = auth_service.login("bendahara1", "Password1!")
    assert bend.role_name == "Bendahara"

    # Gerbang onboarding: data desa + saldo awal harus lengkap sebelum
    # Pemasukan & Pengeluaran dapat dipakai (lihat services/settings_service).
    assert settings_service.is_onboarding_complete() is False
    settings_service.update_settings(
        admin, village_name="Desa Uji", starting_balance=10_000_000
    )
    assert settings_service.is_onboarding_complete() is True

    # --- 4. Bendahara mencatat pemasukan --------------------------------- #
    income_cat = next(
        c for c in category_service.list_categories(
            bend, transaction_type="INCOME", active_only=True
        )
    )
    tx_in = transaction_service.create_transaction(
        bend,
        {
            "transaction_date": dt.date.today(),
            "category_id": income_cat.id,
            "source_or_recipient": "APBDes Transfer",
            "amount": 5_000_000,
            "description": "Dana desa masuk",
        },
        "INCOME",
    )
    assert tx_in.transaction_code.startswith("IN-")

    # --- 5. Bendahara mencatat pengeluaran ------------------------------- #
    expense_cat = next(
        c for c in category_service.list_categories(
            bend, transaction_type="EXPENSE", active_only=True
        )
    )
    tx_out = transaction_service.create_transaction(
        bend,
        {
            "transaction_date": dt.date.today(),
            "category_id": expense_cat.id,
            "source_or_recipient": "Toko Bangunan",
            "amount": 2_500_000,
            "description": "Belanja kegiatan",
        },
        "EXPENSE",
    )
    assert tx_out.transaction_code.startswith("EXP-")

    # --- 6. Dashboard memperbarui saldo & grafik -------------------------- #
    dash = dashboard_service.get_dashboard_data(bend)
    expected = 10_000_000 + 5_000_000 - 2_500_000
    assert dash["summary"].balance == expected
    assert any(m["income"] == 5_000_000 for m in dash["monthly"])
    assert any(m["expense"] == 2_500_000 for m in dash["monthly"])
    assert dash["expense_by_category"], "grafik kategori harus ada data"
    assert dash["recent"], "transaksi terbaru harus tampil"

    # --- 7. Filter transaksi berdasarkan periode -------------------------- #
    rows, total = transaction_service.list_transactions(
        bend, "INCOME",
        start=dt.date.today(), end=dt.date.today(),
    )
    assert total == 1 and rows[0].id == tx_in.id

    rows, total = transaction_service.list_transactions(
        bend, "INCOME", start=dt.date.today() + dt.timedelta(days=1),
        end=dt.date.today() + dt.timedelta(days=2),
    )
    assert total == 0  # periode kosong → empty state

    # --- 8 & 9. Laporan PDF dan Excel ------------------------------------ #
    start = dt.date.today().replace(day=1)
    end = dt.date.today()
    report = report_service.build_report(bend, "income", start, end)
    assert report.totals["amount"] == 5_000_000

    pdf = export_service.export_pdf(bend, report, tmp / "acc.pdf")
    with open(pdf, "rb") as f:
        assert f.read(5) == b"%PDF-"

    xlsx = export_service.export_excel(bend, report, tmp / "acc.xlsx")
    from openpyxl import load_workbook

    ws = load_workbook(xlsx).active
    assert any(
        "APBDes Transfer" in str(c.value)
        for row in ws.iter_rows()
        for c in row
    )

    # --- 10. Admin melihat audit log -------------------------------------- #
    from database.connection import session_scope
    from database.models import AuditLog

    with session_scope() as db:
        actions = {a.action for a in db.query(AuditLog).all()}
    assert {"LOGIN", "CREATE_TRANSACTION", "CREATE_USER",
            "EXPORT_PDF", "EXPORT_EXCEL"} <= actions

    # --- 11. Admin membuat backup ----------------------------------------- #
    backup_path = backup_service.create_backup(admin, tmp / "acc_backup.db")
    assert backup_service.validate_sqlite_file(backup_path)

    # --- 12. Restore dari backup uji -------------------------------------- #
    # Tambah data SETELAH backup → harus hilang setelah restore
    transaction_service.create_transaction(
        bend,
        {
            "transaction_date": dt.date.today(),
            "category_id": income_cat.id,
            "source_or_recipient": "Tambahan Pasca Backup",
            "amount": 777_000,
            "description": "tidak boleh selamat",
        },
        "INCOME",
    )
    backup_service.restore_backup(admin, backup_path)

    auth_service.logout()
    admin = auth_service.login("admin", "Admin1234!")
    bend = auth_service.login("bendahara1", "Password1!")
    rows, total = transaction_service.list_transactions(bend, "INCOME")
    assert all("Pasca Backup" not in (r.description or "") for r in rows)
    assert total == 1  # hanya transaksi yang ikut terbackup

    # --- 13. Bendahara ditolak dari fungsi khusus Admin ------------------- #
    forbidden = [
        lambda: user_service.create_user(
            bend, "hacker", "Hacker", "Password1!", "Admin"
        ),
        lambda: user_service.list_users(bend),
        lambda: backup_service.create_backup(bend, tmp / "no.db"),
        lambda: settings_service.update_settings(
            bend, starting_balance=0
        ),
        lambda: category_service.create_category(
            bend, "Kategori Ilegal", "INCOME"
        ),
    ]
    for call in forbidden:
        with pytest.raises(PermissionDeniedError):
            call()

    # Bendahara tetap boleh melihat audit? → tidak (hanya Admin)
    from services import audit_service

    with pytest.raises(PermissionDeniedError):
        with session_scope() as db:
            audit_service.list_logs_for(bend, db, limit=10)

    # --- 14. Tutup & buka aplikasi tanpa kehilangan data ------------------ #
    from database.connection import dispose_engine, get_current_db_path
    from database.initialization import initialize_database

    db_file = get_current_db_path()
    dispose_engine()                    # "tutup aplikasi"
    initialize_database(db_file)        # "buka kembali" (path aktif sama)

    admin = auth_service.login("admin", "Admin1234!")
    rows, total = transaction_service.list_transactions(admin, "INCOME")
    assert total == 1  # data tetap utuh setelah restart
    assert settings_service.get_settings(admin).starting_balance == 10_000_000


def test_gui_screens_build_for_each_role(env):
    """Skenario GUI: jendela utama & semua halaman terbangun untuk
    Admin maupun Bendahara (menu tersembunyi tidak merusak navigasi)."""
    from core.exceptions import ConflictError
    from services import auth_service, user_service

    import customtkinter as ctk

    from views.main_view import MainView

    # Siapkan Bendahara (dibuat Admin, seperti skenario penerimaan)
    admin = auth_service.login("admin", "Admin1234!")
    try:
        user_service.create_user(
            admin, "bendahara1", "Bendahara Satu", "Password1!", "Bendahara"
        )
    except ConflictError:
        pass
    auth_service.logout()

    for username, password in (
        ("admin", "Admin1234!"),
        ("bendahara1", "Password1!"),
    ):
        sess = auth_service.login(username, password)
        app = ctk.CTk()
        app.withdraw()
        view = MainView(app, sess, on_logout=lambda: None)
        app.update_idletasks()

        for key in ("dashboard", "income", "expense", "category",
                    "balance", "report", "user", "audit", "backup",
                    "settings"):
            view.navigate(key)
            assert view._current == key

        # Menu sidebar Bendahara tidak memuat halaman Admin
        if username == "bendahara1":
            assert "user" not in view.sidebar._buttons
            assert "backup" not in view.sidebar._buttons

        app.destroy()
        auth_service.logout()
