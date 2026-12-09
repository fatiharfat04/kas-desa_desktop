"""
Phase 5 — Pengujian autentikasi: hashing, login, sesi, ganti password,
pembuatan Admin awal. Database sementara per tes.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture()
def tmp_db(tmp_path, monkeypatch):
    monkeypatch.setenv("KAS_DESA_DATA_DIR", str(tmp_path))

    from database import connection, initialization

    initialization.initialize_database(tmp_path / "test.db")
    yield tmp_path / "test.db"

    from core.auth import clear_session

    clear_session()
    connection.dispose_engine()
    monkeypatch.delenv("KAS_DESA_DATA_DIR", raising=False)


@pytest.fixture()
def admin_user(tmp_db):
    from services import auth_service

    return auth_service.create_first_admin("admin", "Administrator", "Admin1234!")


# --------------------------------------------------------------------------- #
# Hashing
# --------------------------------------------------------------------------- #

def test_password_not_plaintext(tmp_db):
    from services import auth_service

    h = auth_service.hash_password("Rahasia123")
    assert "Rahasia123" not in h
    assert h.startswith("$argon2")  # Argon2id
    assert auth_service.verify_password(h, "Rahasia123") is True
    assert auth_service.verify_password(h, "Rahasia124") is False


def test_hash_unique_per_password(tmp_db):
    from services import auth_service

    h1 = auth_service.hash_password("Sama1234!")
    h2 = auth_service.hash_password("Sama1234!")
    assert h1 != h2  # salt berbeda


# --------------------------------------------------------------------------- #
# Login
# --------------------------------------------------------------------------- #

def test_login_success(tmp_db, admin_user):
    from core.auth import get_session
    from services import auth_service

    sess = auth_service.login("admin", "Admin1234!")
    assert sess.username == "admin"
    assert sess.role_name == "Admin"
    assert sess.is_admin is True
    assert get_session() is not None


def test_login_username_case_insensitive(tmp_db, admin_user):
    from services import auth_service

    sess = auth_service.login("  ADMIN ", "Admin1234!")
    assert sess.username == "admin"


def test_login_wrong_password_generic_error(tmp_db, admin_user):
    from core.exceptions import AuthError
    from services import auth_service

    with pytest.raises(AuthError) as exc:
        auth_service.login("admin", "Salah1234!")
    assert "Username atau password salah" in str(exc.value)


def test_login_unknown_user_same_message(tmp_db, admin_user):
    """Pesan untuk user tidak ada = sama dengan password salah (tidak bocor)."""
    from core.exceptions import AuthError
    from services import auth_service

    with pytest.raises(AuthError) as exc:
        auth_service.login("tidakada", "Admin1234!")
    assert "Username atau password salah" in str(exc.value)


def test_login_inactive_account_rejected(tmp_db, admin_user):
    from core.exceptions import AuthError
    from database.connection import session_scope
    from database.models import User
    from services import auth_service

    with session_scope() as db:
        user = db.query(User).filter(User.username == "admin").one()
        user.is_active = False

    with pytest.raises(AuthError) as exc:
        auth_service.login("admin", "Admin1234!")
    assert "nonaktif" in str(exc.value).lower()


def test_login_empty_input_rejected(tmp_db, admin_user):
    from core.exceptions import AuthError
    from services import auth_service

    with pytest.raises(AuthError):
        auth_service.login("", "")
    with pytest.raises(AuthError):
        auth_service.login("admin", "")


def test_login_creates_audit_log(tmp_db, admin_user):
    from database.connection import session_scope
    from database.models import AuditLog
    from services import auth_service

    auth_service.login("admin", "Admin1234!")
    with session_scope() as db:
        actions = [a.action for a in db.query(AuditLog).all()]
    assert "LOGIN" in actions


def test_failed_login_audited(tmp_db, admin_user):
    from database.connection import session_scope
    from database.models import AuditLog
    from services import auth_service

    try:
        auth_service.login("admin", "salah!")
    except Exception:
        pass
    with session_scope() as db:
        actions = [a.action for a in db.query(AuditLog).all()]
    assert "LOGIN_FAILED" in actions


# --------------------------------------------------------------------------- #
# Sesi & logout
# --------------------------------------------------------------------------- #

def test_logout_clears_session_and_audits(tmp_db, admin_user):
    from core.auth import get_session
    from database.connection import session_scope
    from database.models import AuditLog
    from services import auth_service

    auth_service.login("admin", "Admin1234!")
    auth_service.logout()
    assert get_session() is None
    with session_scope() as db:
        actions = [a.action for a in db.query(AuditLog).all()]
    assert "LOGOUT" in actions


def test_logout_without_session_no_error(tmp_db):
    from services import auth_service

    auth_service.logout()  # tidak boleh exception


# --------------------------------------------------------------------------- #
# Admin awal
# --------------------------------------------------------------------------- #

def test_first_admin_created_securely(tmp_db, admin_user):
    from sqlalchemy import select

    from database.connection import session_scope
    from database.models import User
    from services import auth_service

    assert admin_user.username == "admin"
    assert admin_user.role.name == "Admin"
    assert "Admin1234!" not in admin_user.password_hash

    # Tidak bisa buat admin kedua lewat jalur setup
    from core.exceptions import ConflictError

    with pytest.raises(ConflictError):
        auth_service.create_first_admin("admin2", "Admin 2", "Admin1234!")


def test_no_default_admin_in_db(tmp_db):
    """Sebelum setup: benar-benar belum ada pengguna."""
    from database.initialization import has_any_user

    assert has_any_user() is False


# --------------------------------------------------------------------------- #
# Ganti password
# --------------------------------------------------------------------------- #

def test_change_own_password(tmp_db, admin_user):
    from database.connection import session_scope
    from database.models import AuditLog, User
    from services import auth_service

    auth_service.login("admin", "Admin1234!")
    auth_service.change_own_password("Admin1234!", "Baru1234!")

    # Login lama gagal, login baru berhasil
    from core.exceptions import AuthError

    with pytest.raises(AuthError):
        auth_service.login("admin", "Admin1234!")
    sess = auth_service.login("admin", "Baru1234!")
    assert sess.username == "admin"

    with session_scope() as db:
        actions = [a.action for a in db.query(AuditLog).all()]
        pwd = db.query(User).filter(User.username == "admin").one().password_hash
    assert "CHANGE_PASSWORD" in actions
    assert "Baru1234!" not in pwd


def test_change_password_requires_old(tmp_db, admin_user):
    from core.exceptions import ValidationError
    from services import auth_service

    auth_service.login("admin", "Admin1234!")
    with pytest.raises(ValidationError):
        auth_service.change_own_password("", "Baru1234!")
    with pytest.raises(ValidationError):
        auth_service.change_own_password("Salah1234!", "Baru1234!")


def test_change_password_validation(tmp_db, admin_user):
    from core.exceptions import ValidationError
    from services import auth_service

    auth_service.login("admin", "Admin1234!")
    # terlalu pendek
    with pytest.raises(ValidationError):
        auth_service.change_own_password("Admin1234!", "abc")
    # hanya angka
    with pytest.raises(ValidationError):
        auth_service.change_own_password("Admin1234!", "12345678")
    # sama dengan username (aturan validate_new_password)
    from core.validators import validate_new_password

    with pytest.raises(ValidationError):
        validate_new_password("bendahara", username="bendahara")


# --------------------------------------------------------------------------- #
# Validasi pembuatan user
# --------------------------------------------------------------------------- #

def test_create_user_validation(tmp_db, admin_user):
    from core.exceptions import ValidationError
    from services import auth_service

    with pytest.raises(ValidationError):
        auth_service.create_user("AB", "Nama", "Password1!", "Bendahara")
    with pytest.raises(ValidationError):
        auth_service.create_user("bendahara1", "", "Password1!", "Bendahara")
    with pytest.raises(ValidationError):
        auth_service.create_user("bendahara1", "Bendahara", "pendek", "Bendahara")
    with pytest.raises(ValidationError):
        auth_service.create_user("bendahara1", "Bendahara", "Password1!", "Kepala")


def test_create_duplicate_username(tmp_db, admin_user):
    from core.exceptions import ConflictError
    from services import auth_service

    auth_service.create_user("bendahara1", "Bendahara Satu", "Password1!", "Bendahara")
    with pytest.raises(ConflictError):
        auth_service.create_user("bendahara1", "Lain", "Password1!", "Bendahara")


def test_create_bendahara_and_login(tmp_db, admin_user):
    from services import auth_service

    auth_service.create_user("bendahara1", "Bendahara Satu", "Password1!", "Bendahara")
    sess = auth_service.login("bendahara1", "Password1!")
    assert sess.role_name == "Bendahara"
    assert sess.is_admin is False


def test_temp_password_complexity():
    from services import auth_service

    for _ in range(20):
        pwd = auth_service.generate_temp_password()
        assert len(pwd) >= 8
        assert any(c.islower() for c in pwd)
        assert any(c.isupper() for c in pwd)
        assert any(c.isdigit() for c in pwd)
