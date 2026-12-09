"""
database/connection.py — Koneksi dan session management SQLite + SQLAlchemy.

Aturan:
- PRAGMA foreign_keys = ON di setiap koneksi.
- SQLite dipakai dengan check_same_thread=False + static pool (single-user).
- Session dibuat per operasi melalui session_scope() (commit/rollback otomatis).
"""

from __future__ import annotations

import logging
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

logger = logging.getLogger("kasdesa.database")

_engine: Engine | None = None
_SessionFactory: sessionmaker | None = None
_current_db_path: Path | None = None


def get_database_url(path: Path | None = None) -> str:
    if path is None:
        from utils.paths import get_database_path

        path = get_database_path()
    return f"sqlite:///{path}"


def _enable_sqlite_pragmas(dbapi_connection, _record) -> None:
    """Aktifkan foreign key & mode WAL pada tiap koneksi baru."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA busy_timeout=5000")
    cursor.close()


def init_engine(db_path: Path | None = None, echo: bool = False) -> Engine:
    """Buat (atau ganti) engine global. Mengembalikan engine."""
    global _engine, _SessionFactory, _current_db_path

    if db_path is None:
        from utils.paths import get_database_path

        db_path = get_database_path()

    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Tutup engine lama bila ada (untuk restore/switch database).
    dispose_engine()

    _engine = create_engine(
        get_database_url(db_path),
        echo=echo,
        future=True,
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(_engine, "connect")
    def _on_connect(dbapi_conn, _rec):  # pragma: no cover - hook SQLAlchemy
        _enable_sqlite_pragmas(dbapi_conn, _rec)

    _SessionFactory = sessionmaker(bind=_engine, expire_on_commit=False, future=True)
    _current_db_path = db_path
    logger.info("Engine database dibuat: %s", db_path)
    return _engine


def get_engine() -> Engine:
    if _engine is None:
        init_engine()
    assert _engine is not None
    return _engine


def get_session_factory() -> sessionmaker:
    if _SessionFactory is None:
        init_engine()
    assert _SessionFactory is not None
    return _SessionFactory


def get_current_db_path() -> Path | None:
    return _current_db_path


def dispose_engine() -> None:
    """Tutup engine & semua koneksi (dipakai sebelum restore)."""
    global _engine, _SessionFactory, _current_db_path
    if _engine is not None:
        _engine.dispose()
        logger.debug("Engine database di-dispose")
    _engine = None
    _SessionFactory = None
    _current_db_path = None


@contextmanager
def session_scope() -> Iterator[Session]:
    """Session tunggal dengan commit/rollback otomatis.

    Semua operasi penulisan wajib melewati context manager ini agar
    perubahan multi-data bersifat atomik.
    """
    session = get_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def check_foreign_keys(connection: sqlite3.Connection) -> bool:
    """Uji cepat: pastikan PRAGMA foreign_keys aktif pada koneksi."""
    row = connection.execute("PRAGMA foreign_keys").fetchone()
    return bool(row and row[0] == 1)
