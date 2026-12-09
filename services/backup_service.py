"""
services/backup_service.py — Backup & restore database SQLite (Admin).

Aturan (Phase 11):
- Backup memakai sqlite3 backup API → konsisten walau DB sedang dipakai.
- Nama file ber-timestamp: kas_desa_backup_YYYYMMDD_HHMMSS.db
- Restore: validasi file SQLite + skema + versi, konfirmasi, backup kondisi
  saat ini dulu, tutup koneksi, pulihkan, reconnect, audit log.
- Kegagalan restore TIDAK merusak database aktif (dipulihkan dari salinan).
"""

from __future__ import annotations

import logging
import shutil
import sqlite3
import datetime as dt
from pathlib import Path

from core import permissions as perms
from core.auth import Session as AuthSession
from core.auth import require_session
from core.exceptions import DatabaseError, NotFoundError, ValidationError
from utils.paths import get_backup_dir, get_database_path
from services import audit_service

logger = logging.getLogger("kasdesa.backup")

REQUIRED_TABLES = {
    "roles", "users", "categories", "transactions",
    "village_settings", "audit_logs",
}


def _require_manage(sess: AuthSession | None) -> AuthSession:
    sess = sess or require_session()
    perms.require(sess, perms.PERM_BACKUP_MANAGE)
    return sess


# --------------------------------------------------------------------------- #
# Backup
# --------------------------------------------------------------------------- #

def create_backup(
    sess: AuthSession | None, destination: Path | None = None
) -> Path:
    """Buat backup konsisten. Mengembalikan path file backup."""
    actor = _require_manage(sess)

    # Pakai DB aktif (sama dengan restore) — bukan hanya path default
    from database.connection import get_current_db_path

    db_path = get_current_db_path() or get_database_path()
    if not db_path.exists():
        raise NotFoundError("Database belum dibuat — tidak ada yang dibackup.")

    if destination is None:
        stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        destination = get_backup_dir() / f"kas_desa_backup_{stamp}.db"
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    try:
        # sqlite3 backup API → aman terhadap file yang sedang dibuka (WAL)
        src = sqlite3.connect(str(db_path))
        try:
            dst = sqlite3.connect(str(destination))
            try:
                with dst:
                    src.backup(dst)
            finally:
                dst.close()
        finally:
            src.close()
    except sqlite3.Error as exc:
        logger.error("Backup gagal: %s", exc)
        raise DatabaseError("Backup gagal dibuat. Periksa ruang disk.") from exc

    # Validasi hasil backup
    if not validate_sqlite_file(destination):
        destination.unlink(missing_ok=True)
        raise DatabaseError("Hasil backup tidak valid dan telah dihapus.")

    with sqlite3.connect(str(destination)) as conn:
        tables = {
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }
    if not REQUIRED_TABLES.issubset(tables):
        destination.unlink(missing_ok=True)
        raise DatabaseError("Backup tidak memuat skema lengkap aplikasi.")

    # Audit log (setelah backup valid)
    from database.connection import session_scope

    with session_scope() as db:
        audit_service.log_action(
            db,
            user_id=actor.user_id,
            action=audit_service.ACTION_BACKUP,
            description=f"Backup database → {destination.name}",
            entity_type="Backup",
            entity_id=None,
        )

    logger.info("Backup dibuat: %s oleh %s", destination, actor.username)
    return destination


def validate_sqlite_file(path: Path) -> bool:
    """True bila file adalah SQLite database yang bisa dibuka."""
    path = Path(path)
    if not path.exists() or path.stat().st_size < 100:
        return False
    try:
        with sqlite3.connect(f"file:{path}?mode=ro", uri=True) as conn:
            result = conn.execute("PRAGMA integrity_check").fetchone()
            return bool(result and result[0] == "ok")
    except sqlite3.Error:
        return False


def list_backups() -> list[Path]:
    """Daftar file backup (terbaru dulu)."""
    bdir = get_backup_dir()
    files = [p for p in bdir.glob("*.db") if p.is_file()]
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return files


# --------------------------------------------------------------------------- #
# Restore
# --------------------------------------------------------------------------- #

def inspect_backup(path: Path) -> dict:
    """Validasi & baca info file backup sebelum restore.

    Mengembalikan: {"valid", "schema_version", "tables", "message"}.
    """
    path = Path(path)
    if not path.exists():
        return {"valid": False, "message": "File tidak ditemukan."}
    if not validate_sqlite_file(path):
        return {"valid": False, "message": "File bukan database SQLite valid."}

    try:
        with sqlite3.connect(f"file:{path}?mode=ro", uri=True) as conn:
            tables = {
                r[0]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                )
            }
            missing = REQUIRED_TABLES - tables
            if missing:
                return {
                    "valid": False,
                    "tables": sorted(tables),
                    "message": "File tidak memiliki skema aplikasi "
                               f"(kurang: {', '.join(sorted(missing))}).",
                }
            version = None
            if "app_meta" in tables:
                row = conn.execute(
                    "SELECT value FROM app_meta WHERE key='schema_version'"
                ).fetchone()
                version = row[0] if row else None
    except sqlite3.Error as exc:
        return {"valid": False, "message": f"Gagal membaca file: {exc}"}

    return {
        "valid": True,
        "schema_version": version,
        "tables": sorted(tables),
        "message": "File backup valid.",
    }


def restore_backup(sess: AuthSession | None, path: Path) -> None:
    """Pulihkan database dari file backup (Admin).

    Langkah keamanan:
    1. Validasi file backup.
    2. Backup kondisi saat ini (rollback safety net).
    3. Tutup engine (tidak ada koneksi aktif mengunci file).
    4. Ganti file DB.
    5. Reconnect + verifikasi.
    6. Audit log. Bila gagal → pulihkan kondisi sebelumnya.
    """
    actor = _require_manage(sess)
    path = Path(path)

    info = inspect_backup(path)
    if not info["valid"]:
        raise ValidationError(info["message"])

    from database.connection import dispose_engine, get_current_db_path
    from database.initialization import initialize_database

    db_path = get_current_db_path() or get_database_path()
    safety = db_path.with_suffix(".pre_restore.db")

    # 1. Safety net: backup kondisi saat ini
    if db_path.exists():
        try:
            src = sqlite3.connect(str(db_path))
            try:
                dst = sqlite3.connect(str(safety))
                try:
                    with dst:
                        src.backup(dst)
                finally:
                    dst.close()
            finally:
                src.close()
        except sqlite3.Error as exc:
            raise DatabaseError(
                "Gagal membuat salinan database saat ini — restore dibatalkan."
            ) from exc

    # 2. Tutup semua koneksi
    dispose_engine()

    # 3. Ganti file
    try:
        # Buang file WAL/journal lama agar tidak bercampur
        for suffix in ("-wal", "-shm", "-journal"):
            Path(str(db_path) + suffix).unlink(missing_ok=True)
        shutil.copy2(path, db_path)
    except OSError as exc:
        # Gagal menyalin → pulihkan dari safety
        if safety.exists():
            shutil.copy2(safety, db_path)
        initialize_database(db_path)
        raise DatabaseError(
            "Gagal menyalin file backup — database dipulihkan ke kondisi sebelumnya."
        ) from exc

    # 4. Reconnect + verifikasi skema
    try:
        initialize_database(db_path)
        with sqlite3.connect(str(db_path)) as conn:
            ok = conn.execute("PRAGMA integrity_check").fetchone()
            if not ok or ok[0] != "ok":
                raise DatabaseError("Integrity check gagal setelah restore.")
    except Exception as exc:
        logger.error("Restore gagal verifikasi: %s", exc)
        if safety.exists():
            shutil.copy2(safety, db_path)
        initialize_database(db_path)
        raise DatabaseError(
            "Restore gagal — database dikembalikan ke kondisi sebelumnya."
        ) from exc

    # 5. Audit log — dicatat SETELAH restore (mekanisme tetap jalan)
    try:
        with sqlite3.connect(str(db_path)) as conn:
            conn.execute(
                "INSERT INTO audit_logs (user_id, action, entity_type, "
                "entity_id, description, created_at) VALUES (?,?,?,?,?,?)",
                (
                    actor.user_id,
                    audit_service.ACTION_RESTORE,
                    "Backup",
                    None,
                    f"Restore database dari {path.name} oleh {actor.username}",
                    dt.datetime.now().isoformat(sep=" ", timespec="seconds"),
                ),
            )
            conn.commit()
    except sqlite3.Error:
        logger.warning("Gagal menulis audit log restore")

    safety.unlink(missing_ok=True)
    logger.info("Restore selesai: %s oleh %s", path.name, actor.username)
