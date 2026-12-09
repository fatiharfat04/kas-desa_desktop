"""
core/auth.py — Manajemen sesi pengguna aktif (in-memory, single window).

Sesi dibuat saat login sukses dan dihapus saat logout. Seluruh service
membaca sesi ini untuk menentukan siapa yang melakukan aksi.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from core.exceptions import AuthError


@dataclass(frozen=True)
class Session:
    """Representasi pengguna yang sedang login."""

    user_id: int
    username: str
    full_name: str
    role_name: str

    @property
    def is_admin(self) -> bool:
        return self.role_name == "Admin"


_current: Optional[Session] = None


def create_session(
    user_id: int, username: str, full_name: str, role_name: str
) -> Session:
    """Aktifkan sesi baru (menimpa sesi lama bila ada)."""
    global _current
    _current = Session(
        user_id=user_id,
        username=username,
        full_name=full_name,
        role_name=role_name,
    )
    return _current


def get_session() -> Optional[Session]:
    """Kembalikan sesi aktif atau None."""
    return _current


def require_session() -> Session:
    """Ambil sesi aktif; lempar AuthError bila belum login."""
    if _current is None:
        raise AuthError("Sesi berakhir. Silakan login kembali.")
    return _current


def clear_session() -> None:
    """Hapus sesi (logout)."""
    global _current
    _current = None


def is_logged_in() -> bool:
    return _current is not None
