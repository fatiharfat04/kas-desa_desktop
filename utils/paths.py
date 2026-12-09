"""
utils/paths.py — Penentuan lokasi folder data aplikasi.

Aturan (ADR-06): seluruh data runtime berada di direktori data pengguna
Windows (%LOCALAPPDATA%\\KasDesa), BUKAN di folder instalasi aplikasi
(folder instalasi bisa tidak memiliki izin tulis).

Struktur:
    %LOCALAPPDATA%\\KasDesa\\
    ├── kas_desa.db
    ├── logs\\
    ├── exports\\
    └── backups\\
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

APP_DIR_NAME = "KasDesa"


def get_base_dir() -> Path:
    """Kembalikan direktori dasar data aplikasi.

    Prioritas:
      1. Environment variable KAS_DESA_DATA_DIR (untuk testing).
      2. %LOCALAPPDATA%\\KasDesa (Windows).
      3. ~/.local/share/KasDesa (fallback non-Windows).
    """
    override = os.environ.get("KAS_DESA_DATA_DIR")
    if override:
        base = Path(override)
    elif sys.platform == "win32":
        local = os.environ.get("LOCALAPPDATA")
        base = Path(local) if local else Path.home() / "AppData" / "Local"
        base = base / APP_DIR_NAME
    else:
        base = Path.home() / ".local" / "share" / APP_DIR_NAME
    base.mkdir(parents=True, exist_ok=True)
    return base


def get_database_path() -> Path:
    """Path lengkap file database SQLite (dibuat folder induk bila perlu)."""
    path = get_base_dir() / _db_filename()
    return path


def _db_filename() -> str:
    try:
        import config

        return getattr(config, "DATABASE_FILENAME", "kas_desa.db")
    except Exception:
        return "kas_desa.db"


def get_log_dir() -> Path:
    path = get_base_dir() / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_export_dir() -> Path:
    path = get_base_dir() / "exports"
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_backup_dir() -> Path:
    path = get_base_dir() / "backups"
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_assets_dir() -> Path:
    """Folder aset aplikasi (ikut ter-packaging oleh PyInstaller).

    Menangani mode onefile PyInstaller (sys._MEIPASS) maupun mode
    pengembangan dari source.
    """
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "assets"
    return Path(__file__).resolve().parent.parent / "assets"
