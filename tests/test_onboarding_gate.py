"""
Ralat gerbang onboarding — user baru belum melengkapi data desa + saldo awal.

Aturan:
- `settings_service.is_onboarding_complete()` False → fitur Pemasukan &
  Pengeluaran dinonaktifkan (UI) dan `create_transaction` menolak (service).
- Setelah nama desa & saldo awal terisi → fitur aktif kembali.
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

    auth_service.create_first_admin("admin", "Administrator", "Admin1234!")
    auth_service.create_user(
        "bendahara1", "Bendahara Satu", "Password1!", "Bendahara"
    )
    admin = auth_service.login("admin", "Admin1234!")
    yield {"admin": admin, "tmp": tmp_path}

    clear_session()
    connection.dispose_engine()
    monkeypatch.delenv("KAS_DESA_DATA_DIR", raising=False)


def _income_values(sess) -> dict:
    from services import category_service

    cat = next(
        c for c in category_service.list_categories(
            sess, transaction_type="INCOME", active_only=True
        )
    )
    return {
        "transaction_date": dt.date.today(),
        "category_id": cat.id,
        "source_or_recipient": "Sumber Uji",
        "amount": 50_000,
        "description": "Uji gerbang onboarding",
    }


# --------------------------------------------------------------------------- #
# Service layer
# --------------------------------------------------------------------------- #

def test_fresh_database_is_gated(env):
    from services import settings_service

    assert settings_service.is_onboarding_complete() is False
    assert settings_service.missing_setup_items() == ["nama desa", "saldo awal"]


def test_partial_setup_reports_missing_item(env):
    from services import settings_service

    settings_service.update_settings(env["admin"], village_name="Desa Uji")
    assert settings_service.missing_setup_items() == ["saldo awal"]
    assert settings_service.is_onboarding_complete() is False

    settings_service.update_settings(env["admin"], starting_balance=1_000_000)
    assert settings_service.missing_setup_items() == []
    assert settings_service.is_onboarding_complete() is True


def test_create_transaction_blocked_until_onboarding_complete(env):
    from core.exceptions import BusinessRuleError
    from services import settings_service, transaction_service

    sess = env["admin"]
    values = _income_values(sess)

    # Belum ada data desa sama sekali
    with pytest.raises(BusinessRuleError) as exc:
        transaction_service.create_transaction(sess, values, "INCOME")
    assert settings_service.ONBOARDING_HINT in exc.value.user_message

    # Nama desa sudah ada, saldo awal belum
    settings_service.update_settings(sess, village_name="Desa Uji")
    with pytest.raises(BusinessRuleError):
        transaction_service.create_transaction(sess, values, "INCOME")

    # Keduanya lengkap → transaksi diterima
    settings_service.update_settings(sess, starting_balance=1_000_000)
    tx = transaction_service.create_transaction(sess, values, "INCOME")
    assert tx.transaction_code.startswith("IN-")


def test_gate_does_not_block_reading_data(env):
    """Daftar transaksi & pengaturan tetap terbaca selama gerbang aktif."""
    from services import settings_service, transaction_service

    rows, total = transaction_service.list_transactions(env["admin"], "INCOME")
    assert total == 0
    assert rows == []
    assert settings_service.get_settings(env["admin"]).village_name == ""


def test_existing_data_keeps_transactions_open(env):
    """Data lama (sudah lengkap) tidak dikunci oleh gerbang."""
    from services import settings_service, transaction_service

    sess = env["admin"]
    settings_service.update_settings(
        sess, village_name="Desa Lama", starting_balance=10_000_000
    )
    tx = transaction_service.create_transaction(sess, _income_values(sess), "INCOME")
    assert tx.status == "ACTIVE"


# --------------------------------------------------------------------------- #
# UI (sidebar + halaman transaksi)
# --------------------------------------------------------------------------- #

def test_sidebar_gate_and_navigation(env):
    import customtkinter as ctk

    from services import settings_service
    from views.main_view import MainView

    app = ctk.CTk()
    app.withdraw()
    view = MainView(app, env["admin"], on_logout=lambda: None)
    app.update_idletasks()
    try:
        # Saat onboarding belum lengkap, menu transaksi meredup & terkunci
        assert view.sidebar.gated is True

        view.navigate("transaction")
        page = view._pages["transaction"]
        assert page.gate_banner.winfo_manager() == "pack"
        assert str(page.btn_add.cget("state")) == "disabled"

        # Klik menu sidebar → notif peringatan + diarahkan ke Pengaturan
        view.sidebar._buttons["transaction"].invoke()
        assert view._current == "settings"

        # Lengkapi pengaturan → gerbang terbuka, halaman kembali normal
        settings_service.update_settings(
            env["admin"],
            village_name="Desa Uji",
            starting_balance=5_000_000,
        )
        view.refresh_gate()
        assert view.sidebar.gated is False

        view.navigate("transaction")
        page = view._pages["transaction"]
        assert page.gate_banner.winfo_manager() != "pack"
        assert str(page.btn_add.cget("state")) == "normal"
    finally:
        app.destroy()
