"""Uji logo dengan data desa sementara dan dokumen yang dibaca kembali."""

import datetime as dt
import sqlite3
from io import BytesIO
from itertools import product
from types import SimpleNamespace

import pytest
from openpyxl import load_workbook
from PIL import Image
from pypdf import PdfReader
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from core.auth import clear_session
from core.exceptions import DatabaseError, PermissionDeniedError, ValidationError
from database.connection import dispose_engine, session_scope
from database.initialization import initialize_database
from database.migrations import current_version, run_migrations
from database.models import AuditLog, VillageSettings
from services import audit_service, auth_service, backup_service, export_service, report_service
from services import settings_service as settings
from utils.logo import BACKGROUNDS, FRAMES, MAX_BYTES, SAMPLES, Logo, choose_file, render_logo

SVG = b'<svg viewBox="0 0 20 10"><rect width="10" height="10" fill="red"/></svg>'


@pytest.fixture()
def users(tmp_path, monkeypatch):
    monkeypatch.setenv("KAS_DESA_DATA_DIR", str(tmp_path))
    initialize_database(tmp_path / "uji.db")
    auth_service.create_first_admin("admin", "Admin Uji", "Admin1234!")
    auth_service.create_user("bendahara", "Bendahara Uji", "Password1!", "Bendahara")
    bend = auth_service.login("bendahara", "Password1!")
    admin = auth_service.login("admin", "Admin1234!")
    settings.update_settings(admin, village_name="Desa Uji", starting_balance=123_456)
    yield admin, bend
    clear_session()
    dispose_engine()


@pytest.mark.parametrize("suffix", [".png", ".jpg", ".JPEG", ".webp", ".svg"])
def test_choose_file(tmp_path, suffix):
    path = tmp_path / ("Lambang é 山" + suffix)
    if suffix == ".svg":
        path.write_bytes(SVG)
    else:
        Image.new("RGB", (80, 40), "red").save(path)
    logo, img = choose_file(Logo(scale=120), path)
    path.unlink()
    assert img.mode == "RGBA" and img.width == 2 * img.height
    assert logo.scale == 120 and logo.image().tobytes() == img.tobytes()
    if suffix == ".svg":
        assert img.getpixel((900, 100))[-1] == 0


def test_validation(tmp_path):
    path = tmp_path / "uji.png"
    Image.new("RGBA", (5, 10), (4, 2, 3, 120)).save(path)
    data = path.read_bytes()
    path.write_bytes(data.ljust(MAX_BYTES, b"\0"))
    assert choose_file(Logo(), path)[1].getpixel((1, 1))[-1] == 120
    path.write_bytes(path.read_bytes() + b"!")
    with pytest.raises(ValidationError, match="2 MB"):
        choose_file(Logo(), path)
    for invalid in (data[:36], b"data rusak", SVG):
        path.write_bytes(invalid)
        with pytest.raises(ValidationError):
            choose_file(Logo(), path)
    Image.new("RGB", (8193, 2)).save(path)
    with pytest.raises(ValidationError, match="Dimensi"):
        choose_file(Logo(), path)
    Image.new("RGB", (3, 6)).save(path, format="JPEG")
    with pytest.raises(ValidationError):
        choose_file(Logo(), path)
    exif = Image.Exif()
    exif[274] = 6
    path = path.with_suffix(".jpg")
    Image.new("RGB", (3, 6)).save(path, exif=exif)
    assert choose_file(Logo(), path)[1].size == (6, 3)


@pytest.mark.parametrize("bad", [
    b'<!DOCTYPE svg [<!ENTITY ext SYSTEM "file:///test">]><svg>&ext;</svg>',
    b'<svg onload="f()"/>', b'<svg><script/></svg>',
    b'<svg><image href="file:///image.png"/></svg>',
    b'<svg><use href="https://example.invalid/a"/></svg>',
    b'<svg><style>path {fill:url(https://example.invalid/a)}</style></svg>',
    b'<svg viewBox="0 0 1 0"/>',
])
def test_unsafe_svg(bad):
    with pytest.raises(ValidationError):
        Logo(source=".svg", data=bad).image()


def test_composition():
    original = Image.new("RGBA", (200, 100), "red")
    for frame, background, scale in product(FRAMES, BACKGROUNDS, (50, 100, 150)):
        logo = Logo(frame=frame, background=background, scale=scale)
        img = render_logo(original, logo, 80)
        assert img.size == (80, 80) and img.mode == "RGBA"
        assert img.getpixel((40, 40)) == (255, 0, 0, 255)
        if frame != "none" or background == "clear":
            assert img.getpixel((0, 0))[-1] == 0
    img = render_logo(original, Logo(frame="none", background="clear"), 80)
    assert img.getbbox()[0::2] == (0, 80)
    assert img.getpixel((40, 15))[-1] == 0 and img.getpixel((40, 21))[-1] > 240


def test_persistence_restore_and_audit(users, tmp_path):
    admin, bend = users
    path = tmp_path / "logo.svg"
    path.write_bytes(SVG)
    custom, _ = choose_file(Logo(frame="circle", scale=65, sidebar=False), path)
    settings.save_logo(admin, custom)
    path.unlink()
    dispose_engine()
    initialize_database(tmp_path / "uji.db")
    assert settings.get_logo(bend)[0] == custom
    copy = backup_service.create_backup(admin, tmp_path / "logo.db")
    assert settings.save_logo(admin, None) == Logo(sidebar=False)
    with session_scope() as db:
        assert db.get(VillageSettings, 1).logo_image is None
        logs = db.scalars(select(AuditLog).where(AuditLog.action.like("%LOGO"))).all()
        assert [row.action for row in logs] == ["UPDATE_LOGO", "RESET_LOGO"]
        for row in logs:
            assert row.user_id == admin.user_id and row.created_at and row.entity_id == 1
            assert "Desa Uji" in row.description and "<svg" not in row.description
    backup_service.restore_backup(admin, copy)
    assert settings.get_logo(admin)[0] == custom
    with session_scope() as db:
        db.get(VillageSettings, 1).logo_image = None
    logo, _, warning = settings.get_logo(admin)
    assert warning and logo == custom.reset()
    settings.save_logo(admin, None)
    assert not settings.get_logo(admin)[2]
    assert settings.get_settings(admin).starting_balance == 123_456


def test_old_backup(users, tmp_path):
    admin, _ = users
    old = backup_service.create_backup(admin, tmp_path / "lama.db")
    with sqlite3.connect(old) as db:
        db.execute("ALTER TABLE village_settings DROP COLUMN logo_options")
        db.execute("ALTER TABLE village_settings DROP COLUMN logo_image")
        db.execute("UPDATE app_meta SET value = '1' WHERE key = 'schema_version'")
    db.close()
    settings.save_logo(admin, Logo(source="pendopo"))
    backup_service.restore_backup(admin, old)
    assert current_version() == 2 and run_migrations() == []
    assert settings.get_logo(admin)[0] == Logo()
    assert settings.get_settings(admin).starting_balance == 123_456


def test_permissions_and_rollback(users, monkeypatch):
    admin, bend = users
    for value in (None, Logo(scale=120)):
        with pytest.raises(PermissionDeniedError):
            settings.save_logo(bend, value)
    for invalid in (Logo(scale=51), Logo(report=1), Logo(source=".svg", data=b"bad")):
        with pytest.raises(ValidationError):
            settings.save_logo(admin, invalid)
    saved = settings.save_logo(admin, Logo(source="padi"))

    def fail(db, **kwargs):
        db.flush()
        raise SQLAlchemyError("simulasi kegagalan")

    monkeypatch.setattr(audit_service, "log_action", fail)
    with pytest.raises(DatabaseError):
        settings.save_logo(admin, None)
    assert settings.get_logo(admin)[0] == saved


def test_exports_and_locations(users, tmp_path):
    admin, bend = users
    date = dt.date.today()
    for kind in report_service.REPORT_TYPES:
        report = report_service.build_report(bend, kind, date, date)
        for side, paper in product((False, True), repeat=2):
            logo = Logo(source=".svg", data=SVG, sidebar=side, report=paper, background="clear")
            settings.save_logo(admin, logo)
            pdf = export_service.export_pdf(bend, report, tmp_path / "r.pdf")
            page = PdfReader(BytesIO(pdf.read_bytes())).pages[0]
            assert bool(page.images) == paper
            assert report.title in page.extract_text()
            file = export_service.export_excel(bend, report, tmp_path / "r.xlsx")
            book = load_workbook(file)
            ws = book.active
            assert len(ws._images) == int(paper)
            assert ws["A3"].value == report.title
            assert ws["B1" if paper else "A1"].value == "Desa Uji"
            if paper:
                assert ws._images[0].width == 320
                assert page.images[0].image.size == (320, 320)
            assert ws.freeze_panes == "A8"
            if kind == "balance":
                assert ws["B8"].value == 123_456 and "Rp" in ws["B8"].number_format
            book.close()


def test_editor_interactions(users, tmp_path, monkeypatch):
    import customtkinter as ctk
    from tkinter import filedialog, messagebox
    from views.main_view import MainView

    admin, bend = users
    app = ctk.CTk()
    errors = []
    app.report_callback_exception = lambda *args: errors.append(args)
    try:
        main = MainView(app, admin, lambda: None)
        main.navigate("settings")
        page = main._pages["settings"]
        editor = page.logo
        app.update()
        assert editor.save.cget("state") == editor.delete.cget("state") == "disabled"
        assert editor.card.winfo_width() == page.panel.winfo_width()
        app.state("zoomed")
        app.update()
        app.state("normal")
        app.update()
        page.canvas.yview_moveto(1)
        app.update()
        assert editor.save.winfo_rooty() + editor.save.winfo_height() <= (
            page.canvas.winfo_rooty() + page.canvas.winfo_height())
        for key in SAMPLES:
            editor.samples[key].invoke()
            assert editor.draft.source == key
        assert settings.get_logo(admin)[0] == Logo()
        file = tmp_path / "lambang é 山.svg"
        file.write_bytes(SVG)
        calls = []

        def pick(**kwargs):
            assert kwargs["parent"] is app
            calls.append(kwargs)
            return str(file) if len(calls) == 1 else ""

        monkeypatch.setattr(filedialog, "askopenfilename", pick)
        editor.upload.invoke()
        original = editor.draft
        assert original.data == SVG
        editor.drop.focus_force()
        app.update()
        for event in ("<Return>", "<space>", "<Button-1>"):
            editor.drop.event_generate(event)
            app.update()
        assert len(calls) == 4 and editor.draft == original
        path = "{" + file.as_posix() + "}"
        assert editor._drop(SimpleNamespace(data=path + " " + path)) == "refuse_drop"
        assert not editor._import(tmp_path / "missing.jpg")
        assert editor.draft == original
        editor._sample("padi")
        if editor.dnd and app.tk.call("tk", "windowingsystem") == "win32":
            # Jalankan alur event Tcl/TkDND Windows sampai ke callback Python.
            drop = editor.drop
            x, y = drop.winfo_rootx() + 10, drop.winfo_rooty() + 10
            drop.tk.call("tkdnd::olednd::HandleDragEnter", drop, "CF_HDROP",
                         "copy", "", x, y, "15")
            assert drop.tk.call("tkdnd::olednd::HandleDrop", drop, "", x, y,
                                "CF_HDROP", path) == "copy"
        else:
            assert editor._drop(SimpleNamespace(data=path)) == "copy"
        assert editor.draft == original
        file.unlink()
        for value in range(50, 151, 5):
            editor.scale.set(value)
            editor._changed()
        assert editor.pending
        for _ in range(3):
            main.navigate("balance")
            app.update()
            assert editor.pending is None
            main.navigate("settings")
            app.update()
            assert editor.draft.scale == 150
        assert editor.save.cget("state") == "normal"
        with monkeypatch.context() as patch:
            def fail(*_):
                raise DatabaseError()
            patch.setattr(settings, "save_logo", fail)
            editor.save.invoke()
            assert editor.draft.data == SVG and editor.saved == Logo()
            assert editor.save.cget("state") == "normal"
        for side, paper in product((False, True), repeat=2):
            editor.sidebar.set(side)
            editor.report.set(paper)
            editor._changed()
            assert bool(main.sidebar.emblem.winfo_manager()) == editor.saved.sidebar
            editor.save.invoke()
            app.update()
            assert bool(main.sidebar.emblem.winfo_manager()) == side
            assert bool(editor.side_image.winfo_manager()) == side
            assert bool(editor.paper_image.winfo_manager()) == paper
            assert editor.saved == settings.get_logo(admin)[0]
            if not side and not paper:
                assert editor.status.cget("text") == "Logo disimpan tanpa ditampilkan"
        editor._sample("pendopo")
        editor.sidebar.set(False)
        editor._changed()
        monkeypatch.setattr(messagebox, "askyesno", lambda *a, **kw: False)
        editor.delete.invoke()
        assert editor.draft.source == "pendopo" and editor.saved.data == SVG
        monkeypatch.setattr(messagebox, "askyesno", lambda *a, **kw: True)
        editor.delete.invoke()
        assert editor.draft == editor.saved == Logo()
        assert editor.delete.cget("state") == "disabled"
        assert settings.get_settings(admin).starting_balance == 123_456
        from views.settings_view import SettingsView
        readonly = SettingsView(main.content, bend)
        readonly.refresh()
        assert readonly.logo.upload.cget("state") == "disabled"
        assert not readonly.logo.dnd and not readonly.logo._import(file)
        readonly.destroy()
        assert not errors
    finally:
        app.destroy()
