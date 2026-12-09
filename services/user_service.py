"""
services/user_service.py — Manajemen pengguna (hanya Admin).

Fitur: daftar, tambah, ubah, atur role, aktif/nonaktif, reset password.
Semua method memeriksa permission di service layer (bukan hanya UI).
Pengguna tidak dihapus fisik (dapat merusak histori) → dinonaktifkan.
"""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession

from core import permissions as perms
from core.auth import Session as AuthSession
from core.auth import require_session
from core.exceptions import (
    BusinessRuleError,
    ConflictError,
    NotFoundError,
    ValidationError,
)
from core.validators import validate_full_name, validate_new_password, validate_username
from database.connection import session_scope
from database.models import Role, User
from services import audit_service
from services.auth_service import generate_temp_password, hash_password

logger = logging.getLogger("kasdesa.user_service")

ROLE_NAMES = ("Admin", "Bendahara")


def _require_admin(sess: AuthSession | None) -> AuthSession:
    sess = sess or require_session()
    perms.require(sess, perms.PERM_USER_MANAGE)
    return sess


def _get_role(db: DBSession, role_name: str) -> Role:
    if role_name not in ROLE_NAMES:
        raise ValidationError(
            f"Role tidak dikenal: '{role_name}'. Pilihan: {', '.join(ROLE_NAMES)}",
            field="role",
        )
    role = db.execute(select(Role).where(Role.name == role_name)).scalar_one_or_none()
    if role is None:
        raise NotFoundError(f"Role '{role_name}' tidak ditemukan.")
    return role


def _get_user(db: DBSession, user_id: int) -> User:
    user = db.get(User, user_id)
    if user is None:
        raise NotFoundError("Pengguna tidak ditemukan.")
    return user


# --------------------------------------------------------------------------- #
# Operasi
# --------------------------------------------------------------------------- #

def list_users(sess: AuthSession | None = None) -> list[User]:
    """Daftar seluruh pengguna (Admin)."""
    _require_admin(sess)
    with session_scope() as db:
        users = list(
            db.execute(
                select(User).order_by(User.username)
            ).scalars().all()
        )
        for u in users:
            db.expunge(u)
        return users


def get_user(sess: AuthSession | None, user_id: int) -> User:
    _require_admin(sess)
    with session_scope() as db:
        user = _get_user(db, user_id)
        db.expunge(user)
        return user


def create_user(
    sess: AuthSession | None,
    username: str,
    full_name: str,
    password: str,
    role_name: str,
) -> User:
    """Buat pengguna baru (Admin). Password harus kuat; hash Argon2."""
    actor = _require_admin(sess)
    username = validate_username(username)
    full_name = validate_full_name(full_name)
    password = validate_new_password(password, username=username)

    with session_scope() as db:
        if db.execute(select(User.id).where(User.username == username)).first():
            raise ConflictError(f"Username '{username}' sudah digunakan.")
        role = _get_role(db, role_name)

        user = User(
            role_id=role.id,
            role=role,  # set relasi agar aman diakses setelah session tutup
            username=username,
            full_name=full_name,
            password_hash=hash_password(password),
            is_active=True,
            must_change_password=False,
        )
        db.add(user)
        db.flush()
        audit_service.log_action(
            db,
            user_id=actor.user_id,
            action=audit_service.ACTION_CREATE_USER,
            description=f"Membuat pengguna '{username}' (peran {role_name})",
            entity_type="User",
            entity_id=user.id,
        )
        db.expunge(user)
        logger.info("Pengguna '%s' dibuat oleh %s", username, actor.username)
        return user


def update_user(
    sess: AuthSession | None,
    user_id: int,
    *,
    full_name: str | None = None,
    role_name: str | None = None,
) -> User:
    """Ubah nama lengkap dan/atau role pengguna (Admin)."""
    actor = _require_admin(sess)

    with session_scope() as db:
        user = _get_user(db, user_id)
        changes: list[str] = []

        if full_name is not None:
            new_name = validate_full_name(full_name)
            if new_name != user.full_name:
                changes.append(f"nama '{user.full_name}' → '{new_name}'")
                user.full_name = new_name

        if role_name is not None:
            role = _get_role(db, role_name)
            if user.role_id != role.id:
                # Jangan biarkan Admin terakhir menurunkan dirinya sendiri
                if user.is_admin and role_name != "Admin":
                    _ensure_not_last_admin(db, user)
                changes.append(f"peran → {role_name}")
                user.role_id = role.id

        if not changes:
            return user  # tidak ada perubahan → tanpa audit

        audit_service.log_action(
            db,
            user_id=actor.user_id,
            action=audit_service.ACTION_UPDATE_USER,
            description=f"Mengubah pengguna '{user.username}': " + ", ".join(changes),
            entity_type="User",
            entity_id=user.id,
        )
        db.flush()  # simpan perubahan sebelum objek dilepas dari session
        db.expunge(user)
        logger.info("Pengguna %s diubah oleh %s", user.username, actor.username)
        return user


def set_active(
    sess: AuthSession | None, user_id: int, active: bool
) -> User:
    """Aktif/nonaktifkan pengguna (Admin).

    - Tidak boleh menonaktifkan diri sendiri.
    - Tidak boleh menonaktifkan Admin terakhir.
    """
    actor = _require_admin(sess)

    with session_scope() as db:
        user = _get_user(db, user_id)

        if not active and user.id == actor.user_id:
            raise BusinessRuleError("Anda tidak dapat menonaktifkan akun sendiri.")

        if not active and user.is_admin:
            _ensure_not_last_admin(db, user)

        if user.is_active == active:
            return user

        user.is_active = active
        audit_service.log_action(
            db,
            user_id=actor.user_id,
            action=audit_service.ACTION_UPDATE_USER,
            description=(
                f"{'Mengaktifkan' if active else 'Menonaktifkan'} "
                f"pengguna '{user.username}'"
            ),
            entity_type="User",
            entity_id=user.id,
        )
        db.flush()  # simpan perubahan sebelum objek dilepas dari session
        db.expunge(user)
        logger.info("User %s active=%s oleh %s", user.username, active, actor.username)
        return user


def reset_password(
    sess: AuthSession | None, user_id: int, new_password: str | None = None
) -> str:
    """Reset password pengguna oleh Admin.

    Mengembalikan password sementara bila tidak diberikan (dihasilkan
    acak). Password TIDAK PERNAH masuk audit log.
    """
    actor = _require_admin(sess)

    with session_scope() as db:
        user = _get_user(db, user_id)
        temp = new_password or generate_temp_password()
        validate_new_password(temp, username=user.username)

        user.password_hash = hash_password(temp)
        user.must_change_password = True
        audit_service.log_action(
            db,
            user_id=actor.user_id,
            action=audit_service.ACTION_RESET_PASSWORD,
            description=f"Reset password pengguna '{user.username}'",
            entity_type="User",
            entity_id=user.id,
        )
        logger.info("Password direset untuk user_id=%s oleh %s",
                    user_id, actor.username)
        return temp


def _ensure_not_last_admin(db: DBSession, user: User) -> None:
    """Tolak aksi yang menghapus Admin aktif terakhir."""
    from sqlalchemy import func

    admin_count = (
        db.execute(
            select(func.count(User.id))
            .join(Role)
            .where(Role.name == "Admin", User.is_active.is_(True))
        ).scalar()
        or 0
    )
    if admin_count <= 1:
        raise BusinessRuleError(
            "Tidak dapat mengubah Admin aktif terakhir dalam sistem."
        )
