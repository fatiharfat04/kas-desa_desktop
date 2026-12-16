from __future__ import annotations

import pytest


@pytest.fixture()
def admin_session(tmp_path, monkeypatch):
    monkeypatch.setenv("KAS_DESA_DATA_DIR", str(tmp_path))

    from database import connection, initialization
    from services import auth_service, settings_service

    initialization.initialize_database(tmp_path / "test.db")
    auth_service.create_first_admin("admin", "Administrator", "Admin1234!")
    session = auth_service.login("admin", "Admin1234!")
    settings_service.update_settings(
        session, village_name="Desa Uji", starting_balance=10_000_000
    )
    yield session

    from core.auth import clear_session

    clear_session()
    connection.dispose_engine()


def _wheel(widget, delta: int) -> None:
    widget.update_idletasks()
    x = max(1, widget.winfo_width() // 2)
    y = max(1, widget.winfo_height() // 2)
    widget.event_generate(
        "<MouseWheel>",
        x=x,
        y=y,
        rootx=widget.winfo_rootx() + x,
        rooty=widget.winfo_rooty() + y,
        delta=delta,
    )
    widget.update()


def test_settings_scroll_works_over_panel_content(admin_session):
    import customtkinter as ctk

    from views.main_view import MainView

    app = ctk.CTk()
    view = None
    try:
        view = MainView(app, admin_session, on_logout=lambda: None)
        app.deiconify()
        app.update()
        view.navigate("settings")
        app.update()

        settings = view._pages["settings"]
        canvas = settings.canvas
        assert canvas.yview()[1] < 1.0

        start = canvas.yview()[0]
        _wheel(settings._labels["village_name"], delta=-120)
        assert canvas.yview()[0] > start

        start = canvas.yview()[0]
        _wheel(view.topbar.title_label, delta=-120)
        assert canvas.yview()[0] > start

        after_panel_scroll = canvas.yview()
        _wheel(view.sidebar._account_trigger, delta=-120)
        assert canvas.yview() == after_panel_scroll
    finally:
        app.destroy()
