"""Smoke test: seluruh modul view/service harus bisa diimpor."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

MODULES = [
    "config",
    "theme",
    "main",
    "core.auth",
    "core.permissions",
    "core.validators",
    "core.exceptions",
    "core.logging_config",
    "database.connection",
    "database.models",
    "database.initialization",
    "database.seeders",
    "database.migrations",
    "services.auth_service",
    "services.audit_service",
    "services.user_service",
    "services.category_service",
    "services.transaction_service",
    "services.balance_service",
    "services.dashboard_service",
    "services.report_service",
    "services.export_service",
    "services.settings_service",
    "services.backup_service",
    "components.sidebar",
    "components.topbar",
    "components.stat_card",
    "components.data_table",
    "components.form_dialog",
    "components.confirm_dialog",
    "components.notification",
    "utils.currency",
    "utils.date_format",
    "utils.paths",
    "views.login_view",
    "views.main_view",
    "views.dashboard_view",
    "views.transaction_view",
    "views.category_view",
    "views.balance_view",
    "views.report_view",
    "views.user_view",
    "views.audit_view",
    "views.backup_view",
    "views.settings_view",
]


def test_all_modules_import():
    import importlib

    failed = []
    for mod in MODULES:
        try:
            importlib.import_module(mod)
        except Exception as exc:  # noqa: BLE001
            failed.append(f"{mod}: {type(exc).__name__}: {exc}")
    assert not failed, "Gagal import:\n" + "\n".join(failed)


def test_main_window_builds():
    """Bangun MainView sungguhan (tanpa mainloop) dengan DB sementara."""
    import os
    import tempfile

    os.environ["KAS_DESA_DATA_DIR"] = tempfile.mkdtemp(prefix="kasdesa_gui_")
    try:
        from database.initialization import initialize_database

        initialize_database()

        from services import auth_service

        admin = auth_service.create_first_admin("admin", "Admin", "Admin1234!")
        sess = auth_service.login("admin", "Admin1234!")

        import customtkinter as ctk

        from theme import LAYOUT
        from views.main_view import MainView

        app = ctk.CTk()
        app.withdraw()
        view = MainView(app, sess, on_logout=lambda: None)
        app.update_idletasks()
        assert app.resizable() == (True, True)
        assert (app._min_width, app._min_height) == (
            LAYOUT["window_min_width"], LAYOUT["window_min_height"]
        )

        # Navigasi ke semua halaman harus berhasil memuat
        for key in ("dashboard", "income", "expense", "category",
                    "balance", "report", "user", "audit", "backup",
                    "settings"):
            view.navigate(key)
            assert view._current == key, f"navigate({key}) gagal"

        app.destroy()
        auth_service.logout()
    finally:
        from database.connection import dispose_engine

        dispose_engine()
        os.environ.pop("KAS_DESA_DATA_DIR", None)


def test_login_window_builds():
    """Bangun LoginWindow: mode setup (DB kosong) dan mode login.

    Regresi: pack() pernah menerima 'pady' dua kali (TypeError) dan
    lolos dari tes karena tidak ada tes yang membangun jendela login.
    """
    import os
    import tempfile

    os.environ["KAS_DESA_DATA_DIR"] = tempfile.mkdtemp(prefix="kasdesa_login_")
    try:
        from database.initialization import initialize_database

        initialize_database()

        import customtkinter as ctk

        from views.login_view import LoginWindow
        from theme import LAYOUT

        # 1) Mode setup — belum ada pengguna sama sekali
        app = ctk.CTk()
        app.withdraw()
        win = LoginWindow(app, on_success=lambda _s: None)
        app.update_idletasks()
        assert app.resizable() == (False, False)
        assert (app._min_width, app._min_height) == (
            LAYOUT["login_width"], LAYOUT["login_height"]
        )
        assert win.setup_mode is True
        assert win.entry_username.winfo_exists()
        app.destroy()

        # 2) Mode login — Admin pertama sudah dibuat
        from services import auth_service

        auth_service.create_first_admin("admin", "Admin", "Admin1234!")
        auth_service.logout()

        app = ctk.CTk()
        app.withdraw()
        win = LoginWindow(app, on_success=lambda _s: None)
        app.update_idletasks()
        assert win.setup_mode is False
        assert win.entry_username.winfo_exists()
        assert win.entry_password.winfo_exists()
        app.destroy()
    finally:
        from database.connection import dispose_engine

        dispose_engine()
        os.environ.pop("KAS_DESA_DATA_DIR", None)
