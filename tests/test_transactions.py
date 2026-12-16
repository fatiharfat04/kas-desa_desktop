"""
Phase 7 — Pengujian CRUD transaksi, validasi, aturan saldo, audit.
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

    # Gerbang onboarding: data desa + saldo awal harus lengkap agar
    # fitur Pemasukan & Pengeluaran aktif (lihat services/settings_service).
    from services import settings_service

    settings_service.update_settings(
        admin, village_name="Desa Uji", starting_balance=1_000_000
    )
    yield {"admin": admin}

    clear_session()
    connection.dispose_engine()
    monkeypatch.delenv("KAS_DESA_DATA_DIR", raising=False)


def _cat_id(sess, name, tx_type):
    from services import category_service

    cats = category_service.list_categories(
        sess, transaction_type=tx_type, active_only=True
    )
    for c in cats:
        if c.name == name:
            return c.id
    raise AssertionError(f"kategori {name} tidak ada")


def _tx(tx_type="INCOME", **over):
    values = {
        "transaction_date": dt.date.today(),
        "category_id": None,  # diisi pemanggil
        "source_or_recipient": "Sumber Contoh",
        "amount": 100_000,
        "description": "Transaksi uji",
        "payment_method": "Tunai",
        "receipt_number": "BUKTI-001",
    }
    values.update(over)
    return values


# --------------------------------------------------------------------------- #
# Create
# --------------------------------------------------------------------------- #

def test_create_income_success(env):
    from database.connection import session_scope
    from database.models import Transaction
    from services import transaction_service

    sess = env["admin"]
    values = _tx()
    values["category_id"] = _cat_id(sess, "Dana Desa", "INCOME")

    tx = transaction_service.create_transaction(sess, values, "INCOME")
    assert tx.transaction_code.startswith("IN-")
    assert tx.status == "ACTIVE"

    with session_scope() as db:
        stored = db.get(Transaction, tx.id)
        assert stored.amount == 100_000
        assert stored.transaction_type == "INCOME"


def test_create_expense_success(env):
    from services import transaction_service

    sess = env["admin"]
    values = _tx(tx_type="EXPENSE", source_or_recipient="Toko ABC")
    values["category_id"] = _cat_id(sess, "Operasional Desa", "EXPENSE")

    tx = transaction_service.create_transaction(sess, values, "EXPENSE")
    assert tx.transaction_code.startswith("EXP-")


def test_transaction_code_unique_per_day(env):
    from services import transaction_service

    sess = env["admin"]
    v1 = _tx()
    v1["category_id"] = _cat_id(sess, "Dana Desa", "INCOME")
    v2 = _tx(amount=200_000)
    v2["category_id"] = _cat_id(sess, "Dana Desa", "INCOME")

    t1 = transaction_service.create_transaction(sess, v1, "INCOME")
    t2 = transaction_service.create_transaction(sess, v2, "INCOME")
    assert t1.transaction_code != t2.transaction_code


def test_create_from_bendahara_allowed(env):
    from services import auth_service, transaction_service

    bend = auth_service.login("bendahara1", "Password1!")
    v = _tx()
    v["category_id"] = _cat_id(bend, "Pendapatan Asli Desa", "INCOME")
    tx = transaction_service.create_transaction(bend, v, "INCOME")
    assert tx.id is not None


# --------------------------------------------------------------------------- #
# Validasi
# --------------------------------------------------------------------------- #

def test_amount_must_be_positive(env):
    from core.exceptions import ValidationError
    from services import transaction_service

    sess = env["admin"]
    v = _tx(amount=0)
    v["category_id"] = _cat_id(sess, "Dana Desa", "INCOME")
    with pytest.raises(ValidationError):
        transaction_service.create_transaction(sess, v, "INCOME")


def test_invalid_date_rejected(env):
    from core.exceptions import ValidationError
    from services import transaction_service

    sess = env["admin"]
    v = _tx(transaction_date="31/02/2026")
    v["category_id"] = _cat_id(sess, "Dana Desa", "INCOME")
    with pytest.raises(ValidationError):
        transaction_service.create_transaction(sess, v, "INCOME")


def test_future_date_rejected(env):
    from core.exceptions import ValidationError
    from services import transaction_service

    sess = env["admin"]
    v = _tx(transaction_date=dt.date.today() + dt.timedelta(days=3))
    v["category_id"] = _cat_id(sess, "Dana Desa", "INCOME")
    with pytest.raises(ValidationError):
        transaction_service.create_transaction(sess, v, "INCOME")


def test_wrong_category_type_rejected(env):
    from core.exceptions import ValidationError
    from services import transaction_service

    sess = env["admin"]
    v = _tx()
    # kategori EXPENSE dipakai untuk INCOME
    v["category_id"] = _cat_id(sess, "Operasional Desa", "EXPENSE")
    with pytest.raises(ValidationError):
        transaction_service.create_transaction(sess, v, "INCOME")


def test_inactive_category_rejected(env):
    from core.exceptions import ValidationError
    from services import category_service, transaction_service

    sess = env["admin"]
    cat_id = _cat_id(sess, "Pendapatan Lainnya", "INCOME")
    category_service.set_active_category(sess, cat_id, False)

    v = _tx()
    v["category_id"] = cat_id
    with pytest.raises(ValidationError):
        transaction_service.create_transaction(sess, v, "INCOME")


def test_missing_required_field_rejected(env):
    from core.exceptions import ValidationError
    from services import transaction_service

    sess = env["admin"]
    v = _tx(source_or_recipient="  ")
    v["category_id"] = _cat_id(sess, "Dana Desa", "INCOME")
    with pytest.raises(ValidationError):
        transaction_service.create_transaction(sess, v, "INCOME")


# --------------------------------------------------------------------------- #
# Aturan saldo negatif
# --------------------------------------------------------------------------- #

def test_expense_cannot_exceed_balance(env):
    from core.exceptions import InsufficientBalanceError
    from services import settings_service, transaction_service

    sess = env["admin"]
    settings_service.update_settings(sess, starting_balance=50_000)

    v = _tx(amount=60_000)
    v["category_id"] = _cat_id(sess, "Operasional Desa", "EXPENSE")
    with pytest.raises(InsufficientBalanceError):
        transaction_service.create_transaction(sess, v, "EXPENSE")


def test_expense_within_balance_ok(env):
    from services import settings_service, transaction_service

    sess = env["admin"]
    settings_service.update_settings(sess, starting_balance=50_000)

    v = _tx(amount=40_000)
    v["category_id"] = _cat_id(sess, "Operasional Desa", "EXPENSE")
    tx = transaction_service.create_transaction(sess, v, "EXPENSE")
    assert tx.id is not None


def test_income_is_available_for_expenses_beyond_starting_balance(env):
    from core.exceptions import InsufficientBalanceError
    from services import balance_service, settings_service, transaction_service

    sess = env["admin"]
    settings_service.update_settings(sess, starting_balance=50_000)

    income = _tx(amount=300_000)
    income["category_id"] = _cat_id(sess, "Dana Desa", "INCOME")
    transaction_service.create_transaction(sess, income, "INCOME")

    expense = _tx(tx_type="EXPENSE", amount=200_000)
    expense["category_id"] = _cat_id(sess, "Operasional Desa", "EXPENSE")
    transaction_service.create_transaction(sess, expense, "EXPENSE")

    assert balance_service.get_summary(sess).balance == 150_000

    expense["amount"] = 150_001
    with pytest.raises(InsufficientBalanceError):
        transaction_service.create_transaction(sess, expense, "EXPENSE")


def test_voided_expense_frees_balance(env):
    """VOID pengeluaran → saldo tersedia kembali."""
    from services import settings_service, transaction_service

    sess = env["admin"]
    settings_service.update_settings(sess, starting_balance=50_000)

    v = _tx(amount=45_000)
    v["category_id"] = _cat_id(sess, "Operasional Desa", "EXPENSE")
    tx = transaction_service.create_transaction(sess, v, "EXPENSE")

    transaction_service.void_transaction(sess, tx.id)

    # Pengeluaran lagi harusnya kini lolos (saldo 50rb kembali)
    v2 = _tx(amount=50_000)
    v2["category_id"] = _cat_id(sess, "Operasional Desa", "EXPENSE")
    tx2 = transaction_service.create_transaction(sess, v2, "EXPENSE")
    assert tx2.id is not None


# --------------------------------------------------------------------------- #
# Update & Void
# --------------------------------------------------------------------------- #

def test_update_transaction(env):
    from database.connection import session_scope
    from database.models import AuditLog, Transaction
    from services import transaction_service

    sess = env["admin"]
    v = _tx()
    v["category_id"] = _cat_id(sess, "Dana Desa", "INCOME")
    tx = transaction_service.create_transaction(sess, v, "INCOME")

    v2 = dict(v)
    v2["amount"] = 750_000
    v2["description"] = "Diubah"
    updated = transaction_service.update_transaction(sess, tx.id, v2)
    assert updated.amount == 750_000

    with session_scope() as db:
        stored = db.get(Transaction, tx.id)
        actions = [a.action for a in db.query(AuditLog).all()]
    assert stored.amount == 750_000
    assert "UPDATE_TRANSACTION" in actions


def test_void_transaction(env):
    from database.connection import session_scope
    from database.models import AuditLog, Transaction
    from services import transaction_service

    sess = env["admin"]
    v = _tx()
    v["category_id"] = _cat_id(sess, "Dana Desa", "INCOME")
    tx = transaction_service.create_transaction(sess, v, "INCOME")

    transaction_service.void_transaction(sess, tx.id, reason="salah input")

    with session_scope() as db:
        stored = db.get(Transaction, tx.id)
        actions = [a.action for a in db.query(AuditLog).all()]
    assert stored.status == "VOID"  # tetap ada (soft delete)
    assert "VOID_TRANSACTION" in actions


def test_double_void_rejected(env):
    from core.exceptions import BusinessRuleError
    from services import transaction_service

    sess = env["admin"]
    v = _tx()
    v["category_id"] = _cat_id(sess, "Dana Desa", "INCOME")
    tx = transaction_service.create_transaction(sess, v, "INCOME")
    transaction_service.void_transaction(sess, tx.id)
    with pytest.raises(BusinessRuleError):
        transaction_service.void_transaction(sess, tx.id)


def test_cannot_update_voided(env):
    from core.exceptions import BusinessRuleError
    from services import transaction_service

    sess = env["admin"]
    v = _tx()
    v["category_id"] = _cat_id(sess, "Dana Desa", "INCOME")
    tx = transaction_service.create_transaction(sess, v, "INCOME")
    transaction_service.void_transaction(sess, tx.id)
    with pytest.raises(BusinessRuleError):
        transaction_service.update_transaction(sess, tx.id, v)


def test_restore_voided(env):
    from services import transaction_service

    sess = env["admin"]
    v = _tx()
    v["category_id"] = _cat_id(sess, "Dana Desa", "INCOME")
    tx = transaction_service.create_transaction(sess, v, "INCOME")
    transaction_service.void_transaction(sess, tx.id)
    transaction_service.restore_transaction(sess, tx.id)

    rows, total = transaction_service.list_transactions(
        sess, "INCOME", status="ACTIVE"
    )
    assert any(r.id == tx.id for r in rows)


# --------------------------------------------------------------------------- #
# List / filter / search
# --------------------------------------------------------------------------- #

def test_list_filters_by_date_and_category(env):
    from services import transaction_service

    sess = env["admin"]
    cat = _cat_id(sess, "Dana Desa", "INCOME")

    for day, amount in ((1, 10_000), (15, 20_000), (28, 30_000)):
        v = _tx(transaction_date=dt.date(2026, 3, day), amount=amount)
        v["category_id"] = cat
        transaction_service.create_transaction(sess, v, "INCOME")

    rows, total = transaction_service.list_transactions(
        sess, "INCOME", start=dt.date(2026, 3, 10),
        end=dt.date(2026, 3, 31),
    )
    assert total == 2

    rows, total = transaction_service.list_transactions(
        sess, "INCOME", category_id=cat
    )
    assert total == 3


def test_list_search(env):
    from services import transaction_service

    sess = env["admin"]
    v = _tx(source_or_recipient="PT Maju Jaya")
    v["category_id"] = _cat_id(sess, "Dana Desa", "INCOME")
    transaction_service.create_transaction(sess, v, "INCOME")

    rows, total = transaction_service.list_transactions(
        sess, "INCOME", search="Maju"
    )
    assert total == 1
    assert rows[0].source_or_recipient == "PT Maju Jaya"


def test_list_pagination(env):
    from services import transaction_service

    sess = env["admin"]
    cat = _cat_id(sess, "Dana Desa", "INCOME")
    for i in range(30):
        v = _tx(amount=10_000 + i)
        v["category_id"] = cat
        transaction_service.create_transaction(sess, v, "INCOME")

    page1, total = transaction_service.list_transactions(
        sess, "INCOME", limit=25, offset=0
    )
    page2, _ = transaction_service.list_transactions(
        sess, "INCOME", limit=25, offset=25
    )
    assert total == 30
    assert len(page1) == 25
    assert len(page2) == 5


def test_income_and_expense_separated(env):
    from services import transaction_service

    sess = env["admin"]
    vi = _tx()
    vi["category_id"] = _cat_id(sess, "Dana Desa", "INCOME")
    transaction_service.create_transaction(sess, vi, "INCOME")

    ve = _tx(tx_type="EXPENSE")
    ve["category_id"] = _cat_id(sess, "Operasional Desa", "EXPENSE")
    transaction_service.create_transaction(sess, ve, "EXPENSE")

    inc, _ = transaction_service.list_transactions(sess, "INCOME")
    exp, _ = transaction_service.list_transactions(sess, "EXPENSE")
    assert len(inc) == 1
    assert len(exp) == 1


# --------------------------------------------------------------------------- #
# Audit
# --------------------------------------------------------------------------- #

def test_every_change_audited(env):
    from database.connection import session_scope
    from database.models import AuditLog
    from services import transaction_service

    sess = env["admin"]
    v = _tx()
    v["category_id"] = _cat_id(sess, "Dana Desa", "INCOME")
    tx = transaction_service.create_transaction(sess, v, "INCOME")
    transaction_service.update_transaction(sess, tx.id, {**v, "amount": 999})
    transaction_service.void_transaction(sess, tx.id)

    with session_scope() as db:
        actions = {a.action for a in db.query(AuditLog).all()}
    assert {"CREATE_TRANSACTION", "UPDATE_TRANSACTION",
            "VOID_TRANSACTION"} <= actions


def test_hard_delete_only_voided(env):
    from core.exceptions import BusinessRuleError
    from services import transaction_service

    sess = env["admin"]
    v = _tx()
    v["category_id"] = _cat_id(sess, "Dana Desa", "INCOME")
    tx = transaction_service.create_transaction(sess, v, "INCOME")

    # Belum void → ditolak
    with pytest.raises(BusinessRuleError):
        transaction_service.delete_transaction_permanently(sess, tx.id)

    transaction_service.void_transaction(sess, tx.id)
    transaction_service.delete_transaction_permanently(sess, tx.id)

    rows, total = transaction_service.list_transactions(
        sess, "INCOME", status="VOID"
    )
    assert all(r.id != tx.id for r in rows)
