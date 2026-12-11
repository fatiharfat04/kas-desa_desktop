"""
Gabungan Pemasukan + Pengeluaran dalam satu halaman/form transaksi,
serta perbaikan filter & ekspor pada halaman Laporan.

Yang diuji:
- Sidebar hanya punya satu menu "Transaksi" (bukan Pemasukan & Pengeluaran
  terpisah), dan halaman gabungan bisa menambah kedua tipe lewat satu form.
- Perpindahan tipe di form memperbarui daftar kategori & label sumber.
- Filter tipe menyaring tabel/daftar kategori.
- Filter "Jenis Laporan" menghasilkan laporan valid, tombol ekspor menyala,
  dan ekspor PDF/Excel benar-benar menulis berkas.

Catatan: ketiga pemeriksaan transaksi sengaja berbagi SATU jendela —
suite ini sudah membuat banyak root Tk, dan pembuatan root Tk berulang
di Windows bisa gagal membaca berkas Tcl (lingkungan, bukan aplikasi).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("KAS_DESA_DATA_DIR", str(tmp_path))

    from database import connection, initialization

    initialization.initialize_database(tmp_path / "test.db")

    from core.auth import clear_session
    from services import auth_service, settings_service

    auth_service.create_first_admin("admin", "Administrator", "Admin1234!")
    admin = auth_service.login("admin", "Admin1234!")
    settings_service.update_settings(
        admin, village_name="Desa Uji", starting_balance=10_000_000
    )
    yield {"admin": admin, "tmp": tmp_path}

    clear_session()
    connection.dispose_engine()
    monkeypatch.delenv("KAS_DESA_DATA_DIR", raising=False)


def _destroy(app) -> None:
    """Musnahkan jendela + beri waktu Tcl memproses sisa `after`.

    Callback `after` jendela lama yang masih diproses saat interpreter
    berikutnya dibuat bisa membuat inisialisasi Tcl gagal (lihat catatan
    di bagian atas file ini).
    """
    import time

    app.destroy()
    time.sleep(0.15)


def _add_transactions(sess, count=3):
    """Tulis beberapa pemasukan & pengeluaran untuk pengujian UI."""
    import datetime as dt

    from services import category_service, transaction_service

    cats_in = category_service.list_categories(
        sess, transaction_type="INCOME", active_only=True)
    cats_ex = category_service.list_categories(
        sess, transaction_type="EXPENSE", active_only=True)
    today = dt.date.today()
    for i in range(count):
        transaction_service.create_transaction(sess, {
            "transaction_date": today - dt.timedelta(days=i),
            "category_id": cats_in[i % len(cats_in)].id,
            "source_or_recipient": "Sumber Uji",
            "amount": 500_000 + i,
            "description": f"Masuk {i}",
        }, "INCOME")
        transaction_service.create_transaction(sess, {
            "transaction_date": today - dt.timedelta(days=i),
            "category_id": cats_ex[i % len(cats_ex)].id,
            "source_or_recipient": "Toko Uji",
            "amount": 200_000 + i,
            "description": f"Keluar {i}",
        }, "EXPENSE")


# --------------------------------------------------------------------------- #
# Halaman Transaksi gabungan (sidebar, satu form, filter tipe)
# --------------------------------------------------------------------------- #

def test_merged_transaction_page(env, monkeypatch):
    import datetime as dt

    import customtkinter as ctk

    from services import category_service, transaction_service
    from utils.date_format import format_date
    import views.transaction_view as tv
    from views.main_view import MainView

    app = ctk.CTk()
    app.withdraw()
    view = MainView(app, env["admin"], on_logout=lambda: None)
    app.update_idletasks()
    try:
        # --- (1) Sidebar hanya punya satu menu Transaksi --------------- #
        keys = view.sidebar._buttons
        assert "transaction" in keys
        # Menu Pemasukan/Pengeluaran terpisah tidak lagi memenuhi sidebar
        assert "income" not in keys
        assert "expense" not in keys

        view.navigate("transaction")
        page = view._pages["transaction"]
        assert page.merged is True
        assert page.label == "Transaksi"
        # Filter tipe tersedia hanya pada mode gabungan
        assert page.combo_type.get() == "Semua Tipe"
        assert view.topbar.title_label.cget("text") == "Transaksi"

        # --- (2) Satu form menulis Pemasukan & Pengeluaran ------------- #
        captured: dict = {"fields": None, "switch": None, "values": None}

        class _FakeDialog:
            def __init__(self, values):
                self.result = True
                self.values = values
                # Dukungan akses aman oleh _on_form_type_change
                self._combos: dict = {}
                self._vars: dict = {}
                self._labels: dict = {}

        def _fake_form(parent, title, fields, submit_text="Simpan", **kw):
            captured["fields"] = fields
            return _FakeDialog(dict(captured["values"]))

        def _fake_open(self, dlg):
            # Meniru pengguna yang membuka form lalu mengganti tipe
            self._form = dlg
            if captured["switch"]:
                self._on_form_type_change(captured["switch"])
            self._form = None

        monkeypatch.setattr(tv, "FormDialog", _fake_form)
        monkeypatch.setattr(tv.TransactionPage, "_open_form", _fake_open)

        cats_in = category_service.list_categories(
            env["admin"], transaction_type="INCOME", active_only=True)
        cats_ex = category_service.list_categories(
            env["admin"], transaction_type="EXPENSE", active_only=True)
        today = format_date(dt.date.today())

        captured["switch"] = None
        captured["values"] = {
            "tipe": "Pemasukan",
            "transaction_date": today,
            "category": cats_in[0].name,
            "source_or_recipient": "Kas Daerah",
            "amount": "1.000.000",
            "description": "Penerimaan gabungan",
            "payment_method": "Tunai",
            "receipt_number": "",
        }
        page._on_add()
        tipe_field = next(f for f in captured["fields"]
                          if f["key"] == "tipe")
        assert tipe_field["values"] == ["Pemasukan", "Pengeluaran"]

        # Buka form lagi, pengguna mengganti tipe → daftar kategori ikut
        # berpindah ke kategori pengeluaran
        captured["switch"] = "Pengeluaran"
        captured["values"] = {
            "tipe": "Pengeluaran",
            "transaction_date": today,
            "category": cats_ex[0].name,
            "source_or_recipient": "Toko Berkah",
            "amount": "250.000",
            "description": "Pembelian gabungan",
            "payment_method": "Tunai",
            "receipt_number": "BKT-1",
        }
        page._on_add()

        rows, total = transaction_service.list_transactions(
            env["admin"], "ALL")
        assert total == 2
        assert sorted(r.transaction_type for r in rows) == ["EXPENSE",
                                                            "INCOME"]
        # Kode transaksi tetap membedakan tipe
        assert sorted(r.transaction_code.split("-")[0]
                      for r in rows) == ["EXP", "IN"]
        # Tabel halaman menampilkan kedua baris + kolom Tipe
        assert len(page._rows_cache) == 2
        assert page.table.columns[0]["id"] == "type"

        # --- (3) Filter tipe ------------------------------------------- #
        _add_transactions(env["admin"], count=2)
        page.refresh()

        page._load_table()
        assert len(page._rows_cache) == 6
        assert "Pemasukan" in page.label_summary.cget("text")
        assert "Pengeluaran" in page.label_summary.cget("text")

        page.combo_type.set("Pemasukan")
        page._apply_filter()
        assert len(page._rows_cache) == 3
        assert all(r.transaction_type == "INCOME"
                   for r in page._rows_cache)
        # Kategori ikut menyusut ke kategori pemasukan saja
        assert page._filters["type"] == "INCOME"

        page.combo_type.set("Pengeluaran")
        page._apply_filter()
        assert len(page._rows_cache) == 3
        assert all(r.transaction_type == "EXPENSE"
                   for r in page._rows_cache)

        # Reset kembali ke seluruh tipe
        page._reset_filter()
        assert page.combo_type.get() == "Semua Tipe"
        assert len(page._rows_cache) == 6
    finally:
        _destroy(app)


# --------------------------------------------------------------------------- #
# Halaman Laporan: filter jenis + ekspor
# --------------------------------------------------------------------------- #

def test_report_filters_and_exports_work(env, monkeypatch):
    _add_transactions(env["admin"], count=3)

    import customtkinter as ctk

    import views.report_view as rv
    from services import report_service

    toasts: list[str] = []

    def _toast(parent, message, kind="info", duration_ms=3500):
        toasts.append(f"[{kind}] {message}")
        return None

    app = ctk.CTk()
    app.withdraw()
    monkeypatch.setattr(rv, "show_toast", _toast)
    try:
        view = rv.ReportView(app, env["admin"])
        view.pack(fill="both", expand=True)
        app.update()
        view.refresh()

        # Seluruh jenis laporan harus menghasilkan laporan valid
        for key, title in report_service.REPORT_TYPES.items():
            toasts.clear()
            view._on_type_change(title)      # filter tab jenis laporan
            assert view.combo_type.get() == title
            view._generate()
            assert view._report is not None, f"{key} gagal dibuat"
            assert view._report.report_type == key
            assert any("berhasil dibuat" in t for t in toasts), \
                f"{key}: toast sukses tidak muncul {toasts}"
            # Tabel terisi & tombol ekspor aktif
            assert len(view.table.winfo_children()) > 0
            assert str(view.btn_pdf.cget("state")) == "normal"
            assert str(view.btn_excel.cget("state")) == "normal"
            assert view.label_status.cget("text").startswith(title)

        # Filter kategori mengecilkan hasil
        view._on_type_change(report_service.REPORT_TYPES["income"])
        view._generate()
        all_income_rows = len(view._report.rows)
        names = [n for n in view._cat_map if n != "Semua Kategori"]
        if len(names) > 1:
            view.combo_category.set(names[1])
            view._generate()
            assert len(view._report.rows) <= all_income_rows

        # Tanggal tidak valid → laporan lama tidak ditimpa jadi rusak
        before = view._report
        toasts.clear()
        view.entry_start.delete(0, "end")
        view.entry_start.insert(0, "99/99/9999")
        view._generate()
        assert any("Tanggal tidak valid" in t for t in toasts)
        assert view._report is before
        view.entry_start.delete(0, "end")
        view.entry_start.insert(0, before.start.strftime("%d/%m/%Y"))
        view._generate()

        # Ekspor PDF & Excel menulis berkas nyata (dialog "Simpan sebagai"
        # & pembuka Explorer dipatching agar tes tidak membuka jendela)
        from utils.paths import get_export_dir
        from views import report_view as rv

        export_dir = get_export_dir()
        before_pdf = set(export_dir.glob("*.pdf"))
        before_xlsx = set(export_dir.glob("*.xlsx"))

        asked: list[str] = []
        revealed: list[Path] = []
        view._ask_save_path = lambda ext: (
            asked.append(ext) or (export_dir / f"tes_ui_laporan.{ext}")
        )
        rv.reveal_in_explorer = lambda p: revealed.append(p) or True

        toasts.clear()
        view._export_pdf()
        view._export_excel()

        new_pdf = set(export_dir.glob("*.pdf")) - before_pdf
        new_xlsx = set(export_dir.glob("*.xlsx")) - before_xlsx
        assert new_pdf, f"PDF tidak tertulis: {toasts}"
        assert new_xlsx, f"Excel tidak tertulis: {toasts}"
        assert all(p.stat().st_size > 0 for p in new_pdf | new_xlsx)
        assert asked == ["pdf", "xlsx"], f"Dialog tidak dipanggil: {asked}"
        assert len(revealed) == 2, f"Explorer tidak dibuka: {revealed}"
        assert any("PDF tersimpan" in t for t in toasts)
        assert any("Excel tersimpan" in t for t in toasts)

        # Membatalkan dialog → tidak ada file baru, tidak ada galat
        count_pdf = len(list(export_dir.glob("*.pdf")))
        view._ask_save_path = lambda ext: None
        toasts.clear()
        view._export_pdf()
        assert any("dibatalkan" in t for t in toasts), toasts
        assert len(list(export_dir.glob("*.pdf"))) == count_pdf
    finally:
        _destroy(app)
