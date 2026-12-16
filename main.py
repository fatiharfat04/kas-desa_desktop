"""
main.py — Entry point aplikasi Sistem Informasi Keuangan Kas Desa.

Alur:
  bootstrap() → inisialisasi database → LoginWindow → MainView (Phase 6).
"""

from __future__ import annotations

import sys
from pathlib import Path

# Pastikan root proyek ada di sys.path saat dijalankan langsung.
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import config
from core.logging_config import get_logger, setup_logging
from utils.paths import get_base_dir, get_database_path, get_log_dir

logger = get_logger("main")


def bootstrap() -> None:
    """Siapkan lingkungan aplikasi: logging, direktori data, database."""
    setup_logging(get_log_dir(), level=config.LOG_LEVEL)
    logger.info("Memulai %s v%s", config.APP_FULL_NAME, config.APP_VERSION)
    logger.info("Folder data aplikasi: %s", get_base_dir())
    logger.info("Database: %s", get_database_path())

    from database.initialization import initialize_database

    initialize_database()


def _smoke_test() -> int:
    """Mode QA tanpa GUI: inisialisasi + impor seluruh modul, lalu keluar.

    Dipakai untuk menguji build PyInstaller:
        KasDesa.exe --smoke-test
    Mengembalikan 0 bila seluruh komponen dimuat tanpa error.
    """
    import traceback

    try:
        bootstrap()  # logging, folder data, database (idempoten)

        modules = [
            "config", "theme", "core.auth", "core.permissions",
            "core.validators",
            "core.exceptions",
            "database.connection", "database.models",
            "database.initialization", "database.seeders",
            "services.auth_service", "services.audit_service",
            "services.user_service", "services.category_service",
            "services.transaction_service", "services.balance_service",
            "services.dashboard_service", "services.report_service",
            "services.export_service", "services.settings_service",
            "services.backup_service",
            "components.sidebar", "components.topbar",
            "components.data_table", "components.form_dialog",
            "components.notification", "components.confirm_dialog",
            "components.stat_card",
            "views.login_view", "views.main_view", "views.dashboard_view",
            "views.transaction_view", "views.category_view",
            "views.balance_view", "views.report_view", "views.user_view",
            "views.audit_view", "views.backup_view", "views.settings_view",
        ]
        import importlib

        for name in modules:
            importlib.import_module(name)

        # Pastikan library eksternal ikut terkemas
        import argon2  # noqa: F401
        import matplotlib  # noqa: F401
        import openpyxl  # noqa: F401
        import reportlab  # noqa: F401
        import sqlalchemy  # noqa: F401
        from tkinterdnd2 import TkinterDnD  # noqa: F401
        from utils.logo import SAMPLES, Logo, render_logo

        for key in SAMPLES:
            logo = Logo(source=key)
            if not render_logo(logo.image(), logo, 64).getbbox():
                raise RuntimeError(f"Lambang {key} kosong")

        logger.info(
            "SMOKE TEST OK — %d modul dimuat, v%s",
            len(modules), config.APP_VERSION,
        )
        print(f"SMOKE TEST OK ({len(modules)} modul, v{config.APP_VERSION})")
        return 0
    except Exception:
        logger.exception("SMOKE TEST GAGAL")
        traceback.print_exc()
        return 2


def run() -> int:
    if "--smoke-test" in sys.argv:
        return _smoke_test()

    bootstrap()

    # Impor customtkinter setelah logging siap agar error tercatat.
    try:
        import customtkinter as ctk
    except ImportError:
        print(
            "Dependensi 'customtkinter' belum terpasang.\n"
            "Jalankan: pip install -r requirements.txt",
            file=sys.stderr,
        )
        return 1

    # Tampilan selalu terang — jangan ikuti tema gelap Windows agar
    # entry/combo konsisten dengan panel putih.
    ctk.set_appearance_mode("light")

    from core.auth import Session
    from theme import LAYOUT
    from views.login_view import LoginWindow

    login_size = f"{LAYOUT['login_width']}x{LAYOUT['login_height']}"
    app = ctk.CTk()
    app.geometry(login_size)

    # Set the Windows window/taskbar icon in both source and PyInstaller builds.
    # PyInstaller extracts bundled root-level data under sys._MEIPASS.
    icon_path = Path(getattr(sys, "_MEIPASS", ROOT)) / "favicon.ico"
    if icon_path.is_file():
        try:
            app.iconbitmap(str(icon_path))
        except Exception:
            logger.exception("Gagal menerapkan ikon aplikasi: %s", icon_path)

    def on_login_success(session: Session) -> None:
        """Panggil MainView setelah login (Phase 6)."""
        logger.info("Membuka MainView untuk %s", session.username)
        from views.main_view import MainView

        # Hapus sisa widget login, tampilkan main window
        for w in app.winfo_children():
            w.destroy()
        MainView(app, session, on_logout=show_login)

    def show_login() -> None:
        """Kembali ke layar login (setelah logout)."""
        for w in app.winfo_children():
            w.destroy()
        app.geometry(login_size)
        LoginWindow(app, on_success=on_login_success)

    try:
        LoginWindow(app, on_success=on_login_success)
        app.mainloop()
    except Exception:
        logger.exception("Terjadi kesalahan fatal pada aplikasi")
        raise
    finally:
        logger.info("Aplikasi ditutup")

    return 0


if __name__ == "__main__":
    raise SystemExit(run())
