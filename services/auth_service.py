"""
services/auth_service.py — Autentikasi & pengaturan password.

Aturan:
- Hash password: Argon2id (argon2-cffi). Tidak pernah menyimpan plaintext.
- Pesan kegagalan login selalu UMUM (tidak membedakan username vs password).
- Akun nonaktif ditolak.
- Pembuatan Admin pertama hanya bila BELUM ADA pengguna (tanpa default
  password permanen).
- Semua perubahan penting tercatat di audit log (tanpa password).
"""

from __future__ import annotations

import logging
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError, InvalidHashError
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession

from core import permissions as perms
from core.auth import Session as AuthSession
from core.auth import clear_session, create_session, get_session, require_session
from core.exceptions import AuthError, ConflictError, ValidationError
from core.validators import validate_full_name, validate_new_password, validate_username
from database.connection import session_scope
from database.models import Role, User
from services import audit_service

logger = logging.getLogger("kasdesa.auth")

# Argon2id dengan parameter moderat (keamanan vs kecepatan desktop).
_hasher = PasswordHasher(
    time_cost=2,
    memory_cost=64 * 1024,  # 64 MB
    parallelism=2,
)


# --- Hashing --------------------------------------------------------------- #


def hash_password(password: str) -> str:
    """Hash password dengan Argon2id."""
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    """Verifikasi password terhadap hash. False bila tidak cocok/rusak."""
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False
    except Exception:  # pragma: no cover — defensif
        logger.warning("Gagal memverifikasi hash password")
        return False


def needs_rehash(password_hash: str) -> bool:
    try:
        return _hasher.check_needs_rehash(password_hash)
    except Exception:
        return False


# --- Pembuatan pengguna ---------------------------------------------------- #


def create_user(
    username: str,
    full_name: str,
    password: str,
    role_name: str,
    actor: AuthSession | None = None,
) -> User:
    """Buat pengguna baru (oleh Admin — dicek permission di caller).

    Bila actor None → dianggap inisialisasi sistem (hanya saat tabel kosong).
    """
    username = validate_username(username)
    full_name = validate_full_name(full_name)
    password = validate_new_password(password, username=username)

    with session_scope() as db:
        # Username unik
        if db.execute(select(User.id).where(User.username == username)).first():
            raise ConflictError(f"Username '{username}' sudah digunakan.")

        role = db.execute(
            select(Role).where(Role.name == role_name)
        ).scalars().first()
        if role is None:
            raise ValidationError(f"Role '{role_name}' tidak ditemukan.")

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
            user_id=actor.user_id if actor else None,
            action=audit_service.ACTION_CREATE_USER,
            description=(
                f"Membuat pengguna '{username}' dengan peran {role_name}"
                + (" (setup awal)" if actor is None else f" oleh {actor.username}")
            ),
            entity_type="User",
            entity_id=user.id,
        )
        db.expunge(user)
        logger.info("Pengguna '%s' dibuat (role=%s)", username, role_name)
        return user


def create_first_admin(username: str, full_name: str, password: str) -> User:
    """Buat Admin pertama — hanya saat belum ada pengguna sama sekali.

    Tidak ada password default permanen: pengguna memilih kredensialnya
    sendiri pada layar setup.
    """
    from database.initialization import has_any_user

    if has_any_user():
        raise ConflictError(
            "Sistem sudah memiliki pengguna. Pembuatan Admin awal tidak diperlukan."
        )
    return create_user(username, full_name, password, "Admin", actor=None)


# --- Login / logout --------------------------------------------------------- #


def login(username: str, password: str) -> AuthSession:
    """Autentikasi pengguna dan aktifkan sesi.

    Pesan kegagalan SELALU sama untuk semua kasus keamanan.
    Catatan: audit kegagalan ditulis pada transaksi TERPISAH agar tidak
    ikut ter-rollback saat fungsi melempar exception.
    """
    generic_error = AuthError("Username atau password salah.")
    username_input = (username or "").strip().lower()

    if not username_input or not password:
        raise generic_error

    with session_scope() as db:
        user = db.execute(
            select(User).where(User.username == username_input)
        ).scalar_one_or_none()

        if user is None:
            user_id, is_active, pwd_hash = None, True, None
        else:
            user_id, is_active, pwd_hash = (
                user.id, user.is_active, user.password_hash
            )
            role_name = user.role.name if user.role else ""
            full_name, username_clean = user.full_name, user.username

    if user is None:
        _record_login_failure(username_input, None, "username tidak ditemukan")
        logger.warning("Login gagal: username tidak ditemukan")
        raise generic_error

    if not verify_password(pwd_hash, password):
        _record_login_failure(username_input, user_id, "password salah")
        logger.warning("Login gagal: password salah (user_id=%s)", user_id)
        raise generic_error

    if not is_active:
        _record_login_failure(username_input, user_id, "akun nonaktif")
        logger.warning("Login ditolak: akun nonaktif (user_id=%s)", user_id)
        raise AuthError("Akun Anda nonaktif. Hubungi administrator.")

    # Login sukses — hash lama di-upgrade (transaksi tersendiri)
    if needs_rehash(pwd_hash):
        with session_scope() as db:
            db_user = db.get(User, user_id)
            if db_user is not None:
                db_user.password_hash = hash_password(password)

    sess = create_session(
        user_id=user_id,
        username=username_clean,
        full_name=full_name,
        role_name=role_name,
    )

    with session_scope() as db:
        db_user = db.get(User, user_id)
        if db_user is not None:
            audit_service.log_login_success(db, db_user)

    logger.info("Login berhasil: %s (%s)", username_clean, role_name)
    return sess


def _record_login_failure(username: str, user_id: int | None, reason: str) -> None:
    """Tulis audit kegagalan login pada transaksi terpisah (selalu commit)."""
    try:
        with session_scope() as db:
            if user_id is None:
                audit_service.log_login_failed(db, username)
            else:
                audit_service.log_action(
                    db,
                    user_id=user_id,
                    action=audit_service.ACTION_LOGIN_FAILED,
                    description=f"Login gagal ({reason}): {username}",
                    entity_type="User",
                    entity_id=user_id,
                )
    except Exception:  # pragma: no cover — audit tak boleh menggagalkan login
        logger.warning("Gagal menulis audit log kegagalan login")


def logout() -> None:
    """Akhiri sesi dan catat logout."""
    sess = get_session()
    if sess is None:
        return
    try:
        with session_scope() as db:
            audit_service.log_logout(db, sess)
    except Exception:  # pragma: no cover — logout tetap harus jalan
        logger.warning("Gagal menulis audit log logout")
    clear_session()
    logger.info("Logout: %s", sess.username)


def change_own_password(old_password: str, new_password: str) -> None:
    """Ganti password pengguna yang sedang login (wajib password lama)."""
    sess = require_session()
    new_password = validate_new_password(
        new_password, username=sess.username
    )

    if not old_password:
        raise ValidationError("Password lama wajib diisi.", field="old_password")
    if old_password == new_password:
        raise ValidationError(
            "Password baru tidak boleh sama dengan password lama.",
            field="new_password",
        )

    with session_scope() as db:
        user = db.get(User, sess.user_id)
        if user is None:
            raise AuthError("Sesi berakhir. Silakan login kembali.")
        if not verify_password(user.password_hash, old_password):
            raise ValidationError(
                "Password lama salah.", field="old_password"
            )

        user.password_hash = hash_password(new_password)
        user.must_change_password = False
        audit_service.log_action(
            db,
            user_id=user.id,
            action=audit_service.ACTION_CHANGE_PASSWORD,
            description=f"Password diubah: {user.username}",
            entity_type="User",
            entity_id=user.id,
        )
        logger.info("Password diubah untuk user_id=%s", user.id)


def generate_temp_password(length: int = 12) -> str:
    """Password acak aman untuk fitur reset oleh Admin.

    Mengandung huruf besar, kecil, dan angka; bukan hanya angka.
    """
    alphabet = "abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    while True:
        pwd = "".join(secrets.choice(alphabet) for _ in range(length))
        if any(c.islower() for c in pwd) and any(c.isupper() for c in pwd) and any(c.isdigit() for c in pwd):
            return pwd


def is_authenticated() -> bool:
    return get_session() is not None


__all__ = [
    "login",
    "logout",
    "create_user",
    "create_first_admin",
    "change_own_password",
    "hash_password",
    "verify_password",
    "generate_temp_password",
    "is_authenticated",
]
