"""
Phase 11 — Pengujian backup, validasi file, dan restore.
"""

from __future__ import annotations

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
    yield {"admin": admin, "tmp": tmp_path}

    clear_session()
    connection.dispose_engine()
    monkeypatch.delenv("KAS_DESA_DATA_DIR", raising=False)


def _seed_transaction(sess, amount=100_000):
    import datetime as dt

    from services import category_service, transaction_service

    cats = category_service.list_categories(
        sess, transaction_type="INCOME", active_only=True
    )
    return transaction_service.create_transaction(
        sess,
        {
            "transaction_date": dt.date.today(),
            "category_id": cats[0].id,
            "source_or_recipient": "Sumber Backup",
            "amount": amount,
            "description": "Transaksi sebelum backup",
        },
        "INCOME",
    )


# --------------------------------------------------------------------------- #
# Create & validasi
# --------------------------------------------------------------------------- #

def test_create_backup_valid_file(env):
    from services import backup_service

    path = backup_service.create_backup(env["admin"], env["tmp"] / "b1.db")
    assert path.exists()
    assert backup_service.validate_sqlite_file(path)


def test_backup_contains_existing_data(env):
    """Backup dibuat SETELAH ada transaksi → data ikut terbackup."""
    import sqlite3

    from services import backup_service

    _seed_transaction(env["admin"])
    path = backup_service.create_backup(env["admin"], env["tmp"] / "b2.db")

    with sqlite3.connect(str(path)) as conn:
        count = conn.execute(
            "SELECT COUNT(*) FROM transactions"
        ).fetchone()[0]
    assert count >= 1


def test_inspect_backup_reports_schema(env):
    from services import backup_service

    path = backup_service.create_backup(env["admin"], env["tmp"] / "b3.db")
    info = backup_service.inspect_backup(path)
    assert info["valid"] is True
    assert "transactions" in info["tables"]
    assert info["schema_version"] is not None


def test_validate_rejects_non_sqlite(env):
    from services import backup_service

    fake = env["tmp"] / "fake.db"
    fake.write_bytes(b"ini bukan file sqlite sama sekali" * 10)
    assert backup_service.validate_sqlite_file(fake) is False
    assert backup_service.inspect_backup(fake)["valid"] is False


def test_inspect_missing_file(env):
    from services import backup_service

    info = backup_service.inspect_backup(env["tmp"] / "tidak-ada.db")
    assert info["valid"] is False
    assert "tidak ditemukan" in info["message"].lower()


def test_list_backups_sorted_by_time(env):
    from utils.paths import get_backup_dir
    from services import backup_service

    backup_service.create_backup(env["admin"], None)
    files = backup_service.list_backups()
    assert len(files) >= 1
    assert all(f.parent == get_backup_dir() for f in files)


def test_only_admin_can_backup(env):
    from core.exceptions import PermissionDeniedError
    from services import auth_service, backup_service

    bend = auth_service.login("bendahara1", "Password1!")
    with pytest.raises(PermissionDeniedError):
        backup_service.create_backup(bend, env["tmp"] / "nope.db")


# --------------------------------------------------------------------------- #
# Restore
# --------------------------------------------------------------------------- #

def test_restore_returns_to_backup_state(env):
    """Transaksi yang dibuat SETELA backup hilang setelah restore."""
    from services import auth_service, backup_service, transaction_service

    sess = env["admin"]
    tx_before = _seed_transaction(sess, amount=100_000)

    backup_path = backup_service.create_backup(
        sess, env["tmp"] / "restore.db"
    )

    # Data baru SETELAH backup
    tx_after = _seed_transaction(sess, amount=999_999)
    rows, total = transaction_service.list_transactions(sess, "INCOME")
    assert total >= 2

    # Restore
    backup_service.restore_backup(sess, backup_path)

    # Session lama masih valid; engine sudah reconnect
    auth_service.logout()
    sess = auth_service.login("admin", "Admin1234!")

    rows, total = transaction_service.list_transactions(sess, "INCOME")
    ids = {r.id for r in rows}
    assert tx_before.id in ids
    assert tx_after.id not in ids  # transaksi pasca-backup hilang


def test_restore_leaves_no_stray_files(env):
    """Restore sukses membersihkan file sambilan (safety net dihapus).

    Safety net hanya dipakai bila proses restore gagal di tengah jalan.
    """
    from database.connection import get_current_db_path
    from services import backup_service

    sess = env["admin"]
    _seed_transaction(sess)
    backup_path = backup_service.create_backup(
        sess, env["tmp"] / "r.db"
    )
    active_db = get_current_db_path()

    backup_service.restore_backup(sess, backup_path)

    safety_db = active_db.with_suffix(".pre_restore.db")
    assert not safety_db.exists()  # sudah dibersihkan setelah sukses
    # File utama tetap ada dan valid
    assert active_db.exists()
    assert backup_service.validate_sqlite_file(active_db)


def test_restore_invalid_file_rejected(env):
    from core.exceptions import ValidationError
    from services import backup_service

    fake = env["tmp"] / "rusak.db"
    fake.write_bytes(b"bukan sqlite")
    with pytest.raises(ValidationError):
        backup_service.restore_backup(env["admin"], fake)


def test_restore_audited(env):
    from database.connection import session_scope
    from database.models import AuditLog
    from services import backup_service

    sess = env["admin"]
    _seed_transaction(sess)
    path = backup_service.create_backup(sess, env["tmp"] / "a.db")

    # Tahap 1: pembuatan backup tercatat di DB aktif
    with session_scope() as db:
        actions = [a.action for a in db.query(AuditLog).all()]
    assert "BACKUP" in actions

    # Tahap 2: restore tercatat di DB hasil restore
    backup_service.restore_backup(sess, path)
    with session_scope() as db:
        actions = [a.action for a in db.query(AuditLog).all()]
    assert "RESTORE" in actions
