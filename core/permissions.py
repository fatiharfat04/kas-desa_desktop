"""
core/permissions.py — Hak akses per role (service layer enforcement).

Aturan master prompt: permission DIPERIKSA DI SERVICE LAYER, bukan hanya
dengan menyembunyikan tombol di UI. UI boleh menyembunyikan menu untuk
kenyamanan, tetapi service tetap menolak bila tidak berhak.
"""

from __future__ import annotations

from core.auth import Session
from core.exceptions import PermissionDeniedError

# --- Izin (permission keys) ------------------------------------------------- #

PERM_DASHBOARD_VIEW = "dashboard.view"
PERM_TRANSACTION_VIEW = "transaction.view"
PERM_TRANSACTION_CREATE = "transaction.create"
PERM_TRANSACTION_EDIT = "transaction.edit"
PERM_TRANSACTION_DELETE = "transaction.delete"
PERM_CATEGORY_VIEW = "category.view"
PERM_CATEGORY_MANAGE = "category.manage"
PERM_BALANCE_VIEW = "balance.view"
PERM_BALANCE_EDIT = "balance.edit"
PERM_REPORT_VIEW = "report.view"
PERM_REPORT_EXPORT = "report.export"
PERM_USER_MANAGE = "user.manage"
PERM_AUDIT_VIEW = "audit.view"
PERM_BACKUP_MANAGE = "backup.manage"
PERM_SETTINGS_MANAGE = "settings.manage"
PERM_PASSWORD_CHANGE_SELF = "password.change_self"

ALL_PERMISSIONS = {
    PERM_DASHBOARD_VIEW,
    PERM_TRANSACTION_VIEW,
    PERM_TRANSACTION_CREATE,
    PERM_TRANSACTION_EDIT,
    PERM_TRANSACTION_DELETE,
    PERM_CATEGORY_VIEW,
    PERM_CATEGORY_MANAGE,
    PERM_BALANCE_VIEW,
    PERM_BALANCE_EDIT,
    PERM_REPORT_VIEW,
    PERM_REPORT_EXPORT,
    PERM_USER_MANAGE,
    PERM_AUDIT_VIEW,
    PERM_BACKUP_MANAGE,
    PERM_SETTINGS_MANAGE,
    PERM_PASSWORD_CHANGE_SELF,
}

#: Hak Bendahara — operasi harian, tanpa pengaturan sistem.
BENDAHARA_PERMISSIONS = {
    PERM_DASHBOARD_VIEW,
    PERM_TRANSACTION_VIEW,
    PERM_TRANSACTION_CREATE,
    PERM_TRANSACTION_EDIT,
    PERM_TRANSACTION_DELETE,
    PERM_CATEGORY_VIEW,
    PERM_BALANCE_VIEW,
    PERM_REPORT_VIEW,
    PERM_REPORT_EXPORT,
    PERM_PASSWORD_CHANGE_SELF,
}

ROLE_PERMISSIONS: dict[str, set[str]] = {
    "Admin": set(ALL_PERMISSIONS),
    "Bendahara": set(BENDAHARA_PERMISSIONS),
}


def permissions_for_role(role_name: str) -> set[str]:
    return set(ROLE_PERMISSIONS.get(role_name, set()))


def has_permission(session: Session | None, permission: str) -> bool:
    """True bila sesi (role-nya) memiliki izin tersebut."""
    if session is None:
        return False
    return permission in permissions_for_role(session.role_name)


def require(session: Session | None, permission: str) -> None:
    """Lempar PermissionDeniedError bila tidak berhak.

    Dipanggil di awal setiap method service yang terbatas.
    """
    if session is None:
        raise PermissionDeniedError("Anda belum login.")
    if permission not in permissions_for_role(session.role_name):
        raise PermissionDeniedError(
            f"Peran '{session.role_name}' tidak memiliki hak akses "
            f"untuk tindakan '{permission}'."
        )
