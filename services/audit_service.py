"""
services/audit_service.py — Pencatatan audit log (append-only).

Aturan:
- Mencatat aktivitas penting: login/logout, transaksi, kategori, pengguna,
  saldo awal, backup/restore, pengaturan.
- TIDAK PERNAH menyimpan password/hash/secret.
- Tidak menyediakan fungsi update/delete (append-only dari aplikasi).
"""

from __future__ import annotations

import logging
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession

from core.auth import Session
from core.exceptions import ValidationError

logger = logging.getLogger("kasdesa.audit")

# --- Konstanta action ------------------------------------------------------- #

ACTION_LOGIN = "LOGIN"
ACTION_LOGOUT = "LOGOUT"
ACTION_LOGIN_FAILED = "LOGIN_FAILED"
ACTION_CREATE_TRANSACTION = "CREATE_TRANSACTION"
ACTION_UPDATE_TRANSACTION = "UPDATE_TRANSACTION"
ACTION_VOID_TRANSACTION = "VOID_TRANSACTION"
ACTION_CREATE_CATEGORY = "CREATE_CATEGORY"
ACTION_UPDATE_CATEGORY = "UPDATE_CATEGORY"
ACTION_CREATE_USER = "CREATE_USER"
ACTION_UPDATE_USER = "UPDATE_USER"
ACTION_CHANGE_PASSWORD = "CHANGE_PASSWORD"
ACTION_RESET_PASSWORD = "RESET_PASSWORD"
ACTION_UPDATE_STARTING_BALANCE = "UPDATE_STARTING_BALANCE"
ACTION_UPDATE_SETTINGS = "UPDATE_SETTINGS"
ACTION_UPDATE_LOGO = "UPDATE_LOGO"
ACTION_RESET_LOGO = "RESET_LOGO"
ACTION_BACKUP = "BACKUP"
ACTION_RESTORE = "RESTORE"

MAX_DESC = 255


def log_action(
    session: DBSession,
    *,
    user_id: Optional[int],
    action: str,
    description: str,
    entity_type: Optional[str] = None,
    entity_id: Optional[int] = None,
) -> None:
    """Tulis satu baris audit log ke session DB yang sedang berjalan.

    Dipanggil DALAM transaksi operasi utama agar audit ikut ter-commit /
    ter-rollback bersama data yang diubah.
    """
    from database.models import AuditLog

    if not action:
        raise ValidationError("Audit log wajib memiliki action.")

    desc = (description or "").strip()
    if not desc:
        desc = action
    if len(desc) > MAX_DESC:
        desc = desc[: MAX_DESC - 1] + "…"

    session.add(
        AuditLog(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            description=desc,
        )
    )


def log_login_success(session: DBSession, user) -> None:
    log_action(
        session,
        user_id=user.id,
        action=ACTION_LOGIN,
        description=f"Login berhasil: {user.username}",
        entity_type="User",
        entity_id=user.id,
    )


def log_login_failed(session: DBSession, username: str) -> None:
    """Catat percobaan gagal (user_id None — pengguna tidak dikenal)."""
    safe_name = (username or "").strip()[:50] or "(kosong)"
    log_action(
        session,
        user_id=None,
        action=ACTION_LOGIN_FAILED,
        description=f"Login gagal: {safe_name}",
        entity_type="User",
        entity_id=None,
    )


def log_logout(session: DBSession, sess: Session) -> None:
    log_action(
        session,
        user_id=sess.user_id,
        action=ACTION_LOGOUT,
        description=f"Logout: {sess.username}",
        entity_type="User",
        entity_id=sess.user_id,
    )


# --- Pembacaan (hanya Admin — dicek di user/audit view) --------------------- #


def list_logs_for(sess, db: DBSession, limit: int = 200,
                  action: str | None = None) -> list:
    """Baca audit log dengan pemeriksaan permission (Admin only).

    `db` adalah session DB aktif milik pemanggil.
    """
    from core import permissions as perms
    from core.auth import Session as AuthSession
    from core.auth import require_session

    sess = sess or require_session()
    perms.require(sess, perms.PERM_AUDIT_VIEW)
    return list_logs(db, limit=limit, action=action)


def list_logs(
    db: DBSession,
    limit: int = 200,
    action: Optional[str] = None,
) -> list:
    """Ambil daftar audit log terbaru (tanpa field sensitif)."""
    from database.models import AuditLog

    stmt = select(AuditLog).order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
    if action:
        stmt = stmt.where(AuditLog.action == action)
    stmt = stmt.limit(limit)
    return list(db.execute(stmt).scalars().all())
