"""Smoke test Phase 3: import modul dan inisialisasi jendela GUI."""

import datetime
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def test_imports():
    import config
    from core import logging_config
    from utils import currency, date_format, paths

    assert config.APP_NAME == "Kas Desa"
    assert logging_config.setup_logging(paths.get_log_dir(), "INFO") is not None


def test_utils():
    from utils import currency, date_format

    assert currency.format_rupiah(1234567) == "Rp 1.234.567"
    assert currency.parse_rupiah("Rp 1.234.567") == 1234567
    assert currency.parse_rupiah("abc") is None
    assert currency.is_valid_amount(100) is True
    assert currency.is_valid_amount(0) is False
    assert date_format.format_date(datetime.date(2026, 12, 7)) == "07/12/2026"
    assert date_format.format_date_id(datetime.date(2026, 12, 7)) == "7 Desember 2026"
    assert date_format.parse_date("07/12/2026") == datetime.date(2026, 12, 7)
    assert date_format.parse_date("31/02/2026") is None


def test_paths():
    from utils import paths

    base = paths.get_base_dir()
    assert base.exists()
    assert paths.get_log_dir().is_dir()
    assert paths.get_export_dir().is_dir()
    assert paths.get_backup_dir().is_dir()
    assert paths.get_database_path().name.endswith(".db")


def test_gui_window_opens():
    """Jendela harus dapat dibuat lalu ditutup (tanpa mainloop panjang)."""
    import customtkinter as ctk

    app = ctk.CTk()
    app.title("Kas Desa")
    app.update_idletasks()
    assert app.title() == "Kas Desa"
    app.destroy()
