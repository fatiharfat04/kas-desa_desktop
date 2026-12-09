"""
config.py — Konfigurasi pusat aplikasi Sistem Informasi Keuangan Kas Desa.

Semua path runtime (database, export, backup, log) dikelola oleh
utils.paths agar tidak bergantung pada direktori instalasi aplikasi.
"""

from __future__ import annotations

import os
from pathlib import Path

APP_NAME = "Kas Desa"
APP_FULL_NAME = "Sistem Informasi Keuangan Kas Desa"
APP_VERSION = "1.0.0"
APP_ENV = os.environ.get("APP_ENV", "production")

# --------------------------------------------------------------------------- #
# Utilitas pembaca .env sederhana (tanpa dependensi eksternal)
# --------------------------------------------------------------------------- #


def _load_dotenv(path: Path) -> None:
    """Muat baris KEY=VALUE dari .env ke environment (jika file ada).

    Hanya menambahkan key yang belum ada di environment agar override
    eksternal tetap berlaku. Tidak menimpa variabel yang sudah di-set.
    """
    if not path.exists():
        return
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key, value = key.strip(), value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value
    except OSError:
        # Kegagalan membaca .env tidak boleh menggagalkan aplikasi.
        pass


_load_dotenv(Path(__file__).resolve().parent / ".env")

# --------------------------------------------------------------------------- #
# Logging
# --------------------------------------------------------------------------- #

LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()

# --------------------------------------------------------------------------- #
# Database
# --------------------------------------------------------------------------- #

DATABASE_FILENAME = "kas_desa.db"
SQLALCHEMY_ECHO = os.environ.get("SQLALCHEMY_ECHO", "0") == "1"

# --------------------------------------------------------------------------- #
# Batas bisnis
# --------------------------------------------------------------------------- #

MAX_AMOUNT = 100_000_000_000  # batas atas nominal per transaksi (Rp100 miliar)
SALDO_NEGATIF_DIIZINKAN = False  # aturan default: saldo tidak boleh negatif

# Jumlah baris halaman tabel
PAGE_SIZE = 25

# Format tampilan tanggal Indonesia
DATE_DISPLAY_FORMAT = "%d/%m/%Y"
DATE_LOCALE_LABEL = "id-ID"
