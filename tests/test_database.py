"""
Phase 4 — Pengujian database: inisialisasi, constraint, relasi, seeder.
Menggunakan database sementara (KAS_DESA_DATA_DIR) — tidak menyentuh DB produksi.
"""

from __future__ import annotations

import datetime as dt
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture()
def tmp_db(tmp_path, monkeypatch):
    """Database sementara per tes + engine bersih."""
    monkeypatch.setenv("KAS_DESA_DATA_DIR", str(tmp_path))

    from database import connection, initialization

    initialization.initialize_database(tmp_path / "test.db")
    yield tmp_path / "test.db"

    connection.dispose_engine()
    monkeypatch.delenv("KAS_DESA_DATA_DIR", raising=False)


def test_initialize_creates_tables(tmp_db):
    from sqlalchemy import inspect

    from database.connection import get_engine

    tables = set(inspect(get_engine()).get_table_names())
    expected = {
        "roles", "users", "categories", "transactions",
        "village_settings", "audit_logs", "app_meta",
    }
    assert expected.issubset(tables)


def test_seeder_idempotent(tmp_db):
    from sqlalchemy import func, select

    from database.connection import session_scope
    from database.initialization import initialize_database
    from database.models import Category, Role

    # Jalankan ulang 3x — tidak boleh duplikat
    initialize_database(tmp_db)
    initialize_database(tmp_db)

    with session_scope() as session:
        role_count = session.execute(select(func.count(Role.id))).scalar()
        cat_count = session.execute(select(func.count(Category.id))).scalar()

    assert role_count == 2  # Admin, Bendahara
    assert cat_count == 13  # 6 income + 7 expense


def test_village_settings_single_row(tmp_db):
    from sqlalchemy import func, select

    from database.connection import session_scope
    from database.models import VillageSettings

    with session_scope() as session:
        count = session.execute(select(func.count(VillageSettings.id))).scalar()
        row = session.get(VillageSettings, 1)
    assert count == 1
    assert row.starting_balance == 0


def test_no_default_admin_user(tmp_db):
    """Tidak boleh ada akun default permanen yang dibuat seeder."""
    from database.initialization import has_any_user

    assert has_any_user() is False


def test_foreign_key_enforced(tmp_db):
    """Insert transaksi dengan category_id tidak ada harus gagal."""
    from sqlalchemy.exc import IntegrityError

    from database.connection import session_scope
    from database.models import TX_ACTIVE, TX_INCOME, Transaction

    with pytest.raises(IntegrityError):
        with session_scope() as session:
            from database.models import Role, User

            # butuh user valid dulu untuk created_by, tapi category_id=999999
            role = session.execute(
                __import__("sqlalchemy").select(Role).limit(1)
            ).scalar_one()
            user = User(
                role_id=role.id,
                username="u_test",
                full_name="User Test",
                password_hash="x" * 60,
                is_active=True,
            )
            session.add(user)
            session.flush()
            session.add(
                Transaction(
                    transaction_code="IN-TEST-0001",
                    transaction_type=TX_INCOME,
                    category_id=999999,
                    transaction_date=dt.date.today(),
                    amount=1000,
                    source_or_recipient="Sumber",
                    status=TX_ACTIVE,
                    created_by=user.id,
                )
            )


def test_amount_must_be_positive(tmp_db):
    """CHECK (amount > 0) harus menolak nominal 0/negatif."""
    from sqlalchemy.exc import IntegrityError

    from database.connection import session_scope
    from database.models import (
        TX_ACTIVE,
        TX_INCOME,
        Category,
        Role,
        Transaction,
        User,
    )

    with pytest.raises(IntegrityError):
        with session_scope() as session:
            role = session.query(Role).first()
            user = User(
                role_id=role.id,
                username="u_amt",
                full_name="U",
                password_hash="x" * 60,
                is_active=True,
            )
            session.add(user)
            session.flush()
            cat = (
                session.query(Category)
                .filter(Category.transaction_type == TX_INCOME)
                .first()
            )
            session.add(
                Transaction(
                    transaction_code="IN-AMT-0001",
                    transaction_type=TX_INCOME,
                    category_id=cat.id,
                    transaction_date=dt.date.today(),
                    amount=0,  # melanggar check
                    source_or_recipient="S",
                    status=TX_ACTIVE,
                    created_by=user.id,
                )
            )


def test_transaction_type_check(tmp_db):
    """Tipe selain INCOME/EXPENSE harus ditolak."""
    from sqlalchemy.exc import IntegrityError

    from database.connection import session_scope
    from database.models import (
        TX_ACTIVE,
        Category,
        Role,
        Transaction,
        User,
    )

    with pytest.raises(IntegrityError):
        with session_scope() as session:
            role = session.query(Role).first()
            user = User(
                role_id=role.id,
                username="u_type",
                full_name="U",
                password_hash="x" * 60,
                is_active=True,
            )
            session.add(user)
            session.flush()
            cat = session.query(Category).first()
            session.add(
                Transaction(
                    transaction_code="XX-TYPE-0001",
                    transaction_type="DONASI",  # invalid
                    category_id=cat.id,
                    transaction_date=dt.date.today(),
                    amount=1000,
                    source_or_recipient="S",
                    status=TX_ACTIVE,
                    created_by=user.id,
                )
            )


def test_category_unique_name_per_type(tmp_db):
    from sqlalchemy.exc import IntegrityError

    from database.connection import session_scope
    from database.models import Category, TX_INCOME

    with pytest.raises(IntegrityError):
        with session_scope() as session:
            session.add(Category(name="Dana Desa", transaction_type=TX_INCOME))


def test_category_cannot_be_deleted_when_referenced(tmp_db):
    """FK RESTRICT: kategori terpakai tidak bisa dihapus fisik."""
    import datetime as dt2

    from sqlalchemy.exc import IntegrityError

    from database.connection import session_scope
    from database.models import (
        TX_ACTIVE,
        TX_EXPENSE,
        Category,
        Role,
        Transaction,
        User,
    )

    with session_scope() as session:
        role = session.query(Role).first()
        user = User(
            role_id=role.id,
            username="u_del",
            full_name="U",
            password_hash="x" * 60,
            is_active=True,
        )
        session.add(user)
        session.flush()
        cat = (
            session.query(Category)
            .filter(Category.transaction_type == TX_EXPENSE)
            .first()
        )
        cat_id = cat.id
        session.add(
            Transaction(
                transaction_code="EXP-DEL-0001",
                transaction_type=TX_EXPENSE,
                category_id=cat_id,
                transaction_date=dt2.date.today(),
                amount=5000,
                source_or_recipient="Penerima",
                status=TX_ACTIVE,
                created_by=user.id,
            )
        )

    with pytest.raises(IntegrityError):
        with session_scope() as session:
            cat = session.get(Category, cat_id)
            session.delete(cat)


def test_user_username_unique(tmp_db):
    from sqlalchemy.exc import IntegrityError

    from database.connection import session_scope
    from database.models import Role, User

    with session_scope() as session:
        role = session.query(Role).first()
        session.add(
            User(
                role_id=role.id,
                username="dup",
                full_name="A",
                password_hash="x" * 60,
                is_active=True,
            )
        )

    with pytest.raises(IntegrityError):
        with session_scope() as session:
            role = session.query(Role).first()
            session.add(
                User(
                    role_id=role.id,
                    username="dup",
                    full_name="B",
                    password_hash="y" * 60,
                    is_active=True,
                )
            )


def test_transaction_code_unique(tmp_db):
    from sqlalchemy.exc import IntegrityError

    from database.connection import session_scope
    from database.models import (
        TX_ACTIVE,
        TX_INCOME,
        Category,
        Role,
        Transaction,
        User,
    )

    with session_scope() as session:
        role = session.query(Role).first()
        user = User(
            role_id=role.id,
            username="u_code",
            full_name="U",
            password_hash="x" * 60,
            is_active=True,
        )
        session.add(user)
        session.flush()
        cat = (
            session.query(Category)
            .filter(Category.transaction_type == TX_INCOME)
            .first()
        )
        session.add(
            Transaction(
                transaction_code="IN-SAME-1",
                transaction_type=TX_INCOME,
                category_id=cat.id,
                transaction_date=dt.date.today(),
                amount=1000,
                source_or_recipient="S",
                status=TX_ACTIVE,
                created_by=user.id,
            )
        )

    with pytest.raises(IntegrityError):
        with session_scope() as session:
            cat = (
                session.query(Category)
                .filter(Category.transaction_type == TX_INCOME)
                .first()
            )
            user = session.query(User).first()
            session.add(
                Transaction(
                    transaction_code="IN-SAME-1",  # duplikat
                    transaction_type=TX_INCOME,
                    category_id=cat.id,
                    transaction_date=dt.date.today(),
                    amount=2000,
                    source_or_recipient="S",
                    status=TX_ACTIVE,
                    created_by=user.id,
                )
            )
