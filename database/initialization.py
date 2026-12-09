"""
database/initialization.py — Pembuatan skema database otomatis.

- create_all seluruh tabel (Base.metadata).
- Mengaktifkan PRAGMA foreign_keys per koneksi (via connection.py).
- Menyimpan schema_version di app_meta (dasar migrasi).
- TIDAK membuat akun default permanen: bila belum ada pengguna sama sekali,
  aplikasi akan memandu pembuatan Admin pertama saat login (lihat Phase 5).
"""

from __future__ import annotations

import logging
from pathlib import Path

from sqlalchemy import select

from database.connection import get_session_factory, init_engine, session_scope
from database.models import SCHEMA_VERSION, AppMeta, Base, VillageSettings

logger = logging.getLogger("kasdesa.database.init")


def create_schema(db_path: Path | None = None) -> None:
    """Buat seluruh tabel bila belum ada (idempoten)."""
    engine = init_engine(db_path)
    Base.metadata.create_all(engine)
    logger.info("Skema database siap")


def get_meta(key: str, default: str | None = None) -> str | None:
    with session_scope() as session:
        row = session.get(AppMeta, key)
        return row.value if row else default


def set_meta(key: str, value: str) -> None:
    with session_scope() as session:
        row = session.get(AppMeta, key)
        if row is None:
            session.add(AppMeta(key=key, value=value))
        else:
            row.value = value


def ensure_schema_version() -> str:
    """Tulis/baca versi skema saat ini."""
    version = get_meta("schema_version")
    if version is None:
        set_meta("schema_version", SCHEMA_VERSION)
        return SCHEMA_VERSION
    return version


def ensure_village_settings() -> None:
    """Pastikan baris village_settings (id=1) selalu ada."""
    with session_scope() as session:
        row = session.get(VillageSettings, 1)
        if row is None:
            session.add(VillageSettings(id=1, village_name="", starting_balance=0))
            logger.info("Baris village_settings dibuat")


def has_any_user() -> bool:
    """True bila sudah ada minimal satu pengguna di database."""
    from database.models import User

    with session_scope() as session:
        return session.execute(select(User.id).limit(1)).first() is not None


def initialize_database(db_path: Path | None = None) -> None:
    """Inisialisasi lengkap: skema + meta + settings + seeder.

    Aman dijalankan berulang (idempoten).
    """
    from database.seeders import seed_roles_and_categories

    create_schema(db_path)
    ensure_schema_version()
    ensure_village_settings()
    seed_roles_and_categories()
    logger.info("Inisialisasi database selesai")


# Dipakai test: pastikan factory sudah siap.
def ready() -> bool:
    try:
        get_session_factory()
        return True
    except Exception:
        return False
