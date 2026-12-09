"""
Phase 5 — Pengujian otorisasi: hak akses per role pada service layer.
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
def users(tmp_db):
    from services import auth_service

    admin = auth_service.create_first_admin("admin", "Administrator", "Admin1234!")
    bend = auth_service.create_user(
        "bendahara1", "Bendahara Satu", "Password1!", "Bendahara"
    )
    return {"admin": admin, "bendahara": bend}


def _session_for(user):
    from core.auth import create_session

    return create_session(
        user_id=user.id,
        username=user.username,
        full_name=user.full_name,
        role_name=user.role.name,
    )


# --------------------------------------------------------------------------- #
# Permission map
# --------------------------------------------------------------------------- #

def test_admin_has_all_permissions():
    from core import permissions as perms
    from core.auth import Session

    admin = Session(1, "admin", "Admin", "Admin")
    for p in perms.ALL_PERMISSIONS:
        assert perms.has_permission(admin, p), f"Admin harus punya {p}"


def test_bendahara_cannot_access_admin_features():
    from core import permissions as perms
    from core.auth import Session

    bend = Session(2, "b", "B", "Bendahara")
    admin_only = [
        perms.PERM_USER_MANAGE,
        perms.PERM_AUDIT_VIEW,
        perms.PERM_BACKUP_MANAGE,
        perms.PERM_SETTINGS_MANAGE,
        perms.PERM_CATEGORY_MANAGE,
        perms.PERM_BALANCE_EDIT,
    ]
    for p in admin_only:
        assert not perms.has_permission(bend, p), f"Bendahara tak boleh punya {p}"


def test_bendahara_has_operational_permissions():
    from core import permissions as perms
    from core.auth import Session

    bend = Session(2, "b", "B", "Bendahara")
    for p in [
        perms.PERM_DASHBOARD_VIEW,
        perms.PERM_TRANSACTION_CREATE,
        perms.PERM_TRANSACTION_EDIT,
        perms.PERM_TRANSACTION_DELETE,
        perms.PERM_REPORT_VIEW,
        perms.PERM_REPORT_EXPORT,
        perms.PERM_BALANCE_VIEW,
        perms.PERM_CATEGORY_VIEW,
    ]:
        assert perms.has_permission(bend, p)


def test_require_raises_permission_denied():
    from core import permissions as perms
    from core.auth import Session
    from core.exceptions import PermissionDeniedError

    bend = Session(2, "b", "B", "Bendahara")
    with pytest.raises(PermissionDeniedError):
        perms.require(bend, perms.PERM_USER_MANAGE)


def test_require_none_session():
    from core import permissions as perms
    from core.exceptions import PermissionDeniedError

    with pytest.raises(PermissionDeniedError):
        perms.require(None, perms.PERM_DASHBOARD_VIEW)


def test_require_silent_when_authorized():
    from core import permissions as perms
    from core.auth import Session

    admin = Session(1, "a", "A", "Admin")
    perms.require(admin, perms.PERM_USER_MANAGE)  # tidak exception


# --------------------------------------------------------------------------- #
# Service layer enforcement (bukan hanya UI)
# --------------------------------------------------------------------------- #

def test_user_service_denies_bendahara(users):
    """user_service harus menolak Bendahara meski dipanggil langsung."""
    from core import permissions as perms
    from core.exceptions import PermissionDeniedError
    from services import user_service

    bend_sess = _session_for(users["bendahara"])
    with pytest.raises(PermissionDeniedError):
        user_service.list_users(bend_sess)
    with pytest.raises(PermissionDeniedError):
        user_service.create_user(
            bend_sess, "baru", "Baru", "Password1!", "Bendahara"
        )


def test_user_service_allows_admin(users):
    from services import user_service

    admin_sess = _session_for(users["admin"])
    result = user_service.list_users(admin_sess)
    assert len(result) >= 2
    usernames = {u.username for u in result}
    assert {"admin", "bendahara1"} <= usernames


def test_category_service_manage_denied_for_bendahara(users):
    from core.exceptions import PermissionDeniedError
    from services import category_service

    bend_sess = _session_for(users["bendahara"])
    # Melihat kategori: boleh
    cats = category_service.list_categories(bend_sess)
    assert len(cats) > 0
    # Mengelola: ditolak
    with pytest.raises(PermissionDeniedError):
        category_service.create_category(bend_sess, "Kategori Baru", "INCOME")


def test_audit_service_denied_for_bendahara(users):
    from core.exceptions import PermissionDeniedError
    from services import audit_service, auth_service

    bend_sess = _session_for(users["bendahara"])
    from database.connection import session_scope

    with session_scope() as db:
        with pytest.raises(PermissionDeniedError):
            audit_service.list_logs_for(bend_sess, db)


def test_backup_settings_balance_denied_for_bendahara(users):
    from core.exceptions import PermissionDeniedError
    from services import backup_service, settings_service

    bend_sess = _session_for(users["bendahara"])
    with pytest.raises(PermissionDeniedError):
        backup_service.create_backup(bend_sess, destination=None)
    with pytest.raises(PermissionDeniedError):
        settings_service.update_settings(bend_sess, village_name="X")
