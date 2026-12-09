"""
core/logging_config.py — Konfigurasi logging aplikasi.

- Log ditulis ke folder %LOCALAPPDATA%\\KasDesa\\logs.
- Filter sensitif: pesan tidak boleh memuat password/hash password.
- Format: timestamp | level | logger | pesan.
"""

from __future__ import annotations

import logging
import re
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_FORMAT = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# Pola yang tidak boleh muncul di log (password/hash/token)
_SENSITIVE_PATTERNS = [
    re.compile(r"(password|passwd|pwd)\s*[=:]\s*\S+", re.IGNORECASE),
    re.compile(r"(hash|secret|token)\s*[=:]\s*\S+", re.IGNORECASE),
    re.compile(r"argon2\$|\$argon2|\$2[aby]\$", re.IGNORECASE),
]

_configured = False


class SensitiveDataFilter(logging.Filter):
    """Menyensor kata kunci sensitif dari setiap record log."""

    def filter(self, record: logging.LogRecord) -> bool:  # noqa: A003
        try:
            message = record.getMessage()
        except Exception:
            return True
        for pattern in _SENSITIVE_PATTERNS:
            if pattern.search(message):
                record.msg = "[REDACTED: data sensitif disensor dari log]"
                record.args = ()
                break
        return True


def setup_logging(log_dir: Path | None = None, level: str = "INFO") -> logging.Logger:
    """Inisialisasi logging global aplikasi (idempoten)."""
    global _configured

    root = logging.getLogger("kasdesa")
    if _configured:
        return root

    try:
        numeric_level = getattr(logging, level.upper(), logging.INFO)
    except Exception:
        numeric_level = logging.INFO

    root.setLevel(numeric_level)
    root.addFilter(SensitiveDataFilter())

    formatter = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)

    # Console handler
    console = logging.StreamHandler()
    console.setFormatter(formatter)
    console.addFilter(SensitiveDataFilter())
    root.addHandler(console)

    # File handler (rotating, 5 MB, 5 cadangan)
    if log_dir is not None:
        try:
            log_dir.mkdir(parents=True, exist_ok=True)
            file_handler = RotatingFileHandler(
                log_dir / "kas_desa.log",
                maxBytes=5 * 1024 * 1024,
                backupCount=5,
                encoding="utf-8",
            )
            file_handler.setFormatter(formatter)
            file_handler.addFilter(SensitiveDataFilter())
            root.addHandler(file_handler)
        except OSError:
            # Folder log tidak bisa ditulis → tetap lanjut dengan console.
            root.warning("Tidak dapat membuat file log di %s", log_dir)

    _configured = True
    return root


def get_logger(name: str) -> logging.Logger:
    """Ambil logger anak dari root 'kasdesa'."""
    return logging.getLogger(f"kasdesa.{name}")
