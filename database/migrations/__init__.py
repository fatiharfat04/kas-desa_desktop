"""
database/migrations/__init__.py — Strategi migrasi skema bertingkat.

Cara kerja:
- Versi skema disimpan di tabel app_meta ('schema_version').
- Saat aplikasi start, jalankan run_migrations(): migrasi berurutan dari
  versi saat ini ke SCHEMA_VERSION.
- Tiap migrasi = satu fungsi MIGRATIONS[n] yang idempoten dan aman
  (hanya menambah tabel/kolom, tidak menghapus data).

Menambah migrasi baru:
    MIGRATIONS[2] = migrate_add_v2_columns   # ← versi 1 → 2

Lalu naikkan SCHEMA_VERSION di database/models.py.
"""

from __future__ import annotations

import logging

from sqlalchemy import text

from database.connection import session_scope
from database.initialization import get_meta, set_meta
from database.models import SCHEMA_VERSION

logger = logging.getLogger("kasdesa.database.migrations")


def _column_exists(table: str, column: str) -> bool:
    with session_scope() as session:
        rows = session.execute(text(f"PRAGMA table_info({table})")).fetchall()
        return any(r[1] == column for r in rows)


def migrate_to_v1() -> None:
    """Versi 1 = skema awal (sudah dibuat create_all). No-op."""
    return None


def migrate_logo() -> None:
    for name, kind in (("logo_options", "VARCHAR(255)"), ("logo_image", "BLOB")):
        if not _column_exists("village_settings", name):
            with session_scope() as db:
                db.execute(text(f"ALTER TABLE village_settings ADD COLUMN {name} {kind}"))


# Registry: nomor versi TARGET → fungsi migrasi dari versi sebelumnya.
MIGRATIONS: dict[int, callable] = {
    1: migrate_to_v1,
    2: migrate_logo,
}


def current_version() -> int:
    raw = get_meta("schema_version")
    try:
        return int(raw) if raw else 0
    except (TypeError, ValueError):
        return 0


def run_migrations() -> list[int]:
    """Jalankan migrasi berurutan hingga SCHEMA_VERSION. Idempoten.

    Mengembalikan daftar versi yang dieksekusi (kosong bila sudah latest).
    """
    target = int(SCHEMA_VERSION)
    applied: list[int] = []
    version = current_version()

    while version < target:
        next_version = version + 1
        migration = MIGRATIONS.get(next_version)
        if migration is None:
            raise RuntimeError(
                f"Migrasi ke versi {next_version} tidak terdaftar di MIGRATIONS"
            )
        logger.info("Menjalankan migrasi skema → v%d", next_version)
        migration()
        set_meta("schema_version", str(next_version))
        applied.append(next_version)
        version = next_version

    if not applied:
        logger.debug("Skema sudah versi terbaru (v%s)", target)
    return applied
