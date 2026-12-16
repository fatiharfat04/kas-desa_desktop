"""
views/report_view.py — Halaman Laporan: pilih jenis, filter periode,
preview, ekspor PDF & Excel.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from components.confirm_dialog import ask_confirm
from components.data_table import DataTable
from components.notification import show_toast
from core.auth import Session
from core.exceptions import AppError
from core.logging_config import get_logger
from services import category_service, export_service, report_service
from utils.currency import format_rupiah
from utils.date_format import format_date, format_date_id, parse_date
from utils.paths import reveal_in_explorer

logger = get_logger("report_view")


class ReportView(ctk.CTkFrame):
    def __init__(self, parent, session: Session, **kwargs):
        super().__init__(parent, fg_color="#F8FAFC", **kwargs)
        self.session = session
        self._report = None
        # Jenis laporan yang sedang dipilih — menentukan filter kategori.
        self._report_kind = "income"
        self._build()

    def _build(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(20, 8))

        ctk.CTkLabel(
            header, text="Laporan Keuangan",
            font=ctk.CTkFont(size=16, weight="bold"), text_color="#1E293B",
        ).pack(side="left")

        # Filter panel — grid 2 baris agar muat saat jendela sempit
        filt = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=10,
                            border_width=1, border_color="#E2E8F0")
        filt.pack(fill="x", padx=24, pady=(0, 10))

        inner = ctk.CTkFrame(filt, fg_color="transparent")
        inner.pack(fill="x", padx=14, pady=12)
        inner.grid_columnconfigure(0, weight=1)  # kolom pertama melebar
        inner.grid_columnconfigure(1, weight=1)
        inner.grid_columnconfigure(2, weight=1)

        # Baris 0 — jenis laporan & rentang tanggal
        ctk.CTkLabel(inner, text="Jenis Laporan",
                     font=ctk.CTkFont(size=12),
                     text_color="#64748B").grid(row=0, column=0,
                                                sticky="w", padx=(0, 8))
        self.combo_type = ctk.CTkOptionMenu(
            inner, height=32,
            values=[report_service.REPORT_TYPES[k]
                    for k in report_service.REPORT_TYPES],
            fg_color="#FFFFFF", text_color="#1E293B",
            button_color="#14532D", corner_radius=6,
            command=self._on_type_change,
        )
        self.combo_type.grid(row=1, column=0, sticky="w",
                             padx=(0, 12), pady=(3, 0))

        today = dt.date.today()
        ctk.CTkLabel(inner, text="Dari", font=ctk.CTkFont(size=12),
                     text_color="#64748B").grid(row=0, column=1,
                                                sticky="w", padx=(0, 8))
        self.entry_start = ctk.CTkEntry(inner, height=32,
                                        placeholder_text="dd/mm/yyyy")
        self.entry_start.insert(
            0, format_date(dt.date(today.year, today.month, 1)))
        self.entry_start.grid(row=1, column=1, sticky="ew",
                              padx=(0, 12), pady=(3, 0))

        ctk.CTkLabel(inner, text="Sampai", font=ctk.CTkFont(size=12),
                     text_color="#64748B").grid(row=0, column=2,
                                                sticky="w", padx=(0, 8))
        self.entry_end = ctk.CTkEntry(inner, height=32,
                                      placeholder_text="dd/mm/yyyy")
        self.entry_end.insert(0, format_date(today))
        self.entry_end.grid(row=1, column=2, sticky="ew",
                            padx=(0, 8), pady=(3, 0))

        # Baris 1 — kategori + tombol tampilkan
        ctk.CTkLabel(inner, text="Kategori",
                     font=ctk.CTkFont(size=12),
                     text_color="#64748B").grid(row=2, column=0,
                                                sticky="w",
                                                padx=(0, 8), pady=(10, 0))
        self.label_category = inner.winfo_children()[-1]
        self.combo_category = ctk.CTkOptionMenu(
            inner, height=32,
            values=["Semua Kategori"],
            fg_color="#FFFFFF", text_color="#1E293B",
            button_color="#14532D", corner_radius=6,
        )
        self.combo_category.grid(row=3, column=0, sticky="ew",
                                 padx=(0, 12), pady=(3, 0))
        self._cat_map: dict[str, int | None] = {"Semua Kategori": None}

        ctk.CTkButton(
            inner, text="Tampilkan Laporan", width=170, height=32,
            fg_color="#14532D", hover_color="#166534",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._generate,
        ).grid(row=3, column=1, columnspan=2, sticky="e",
               pady=(3, 0))

        # Aksi ekspor
        export_row = ctk.CTkFrame(self, fg_color="transparent")
        export_row.pack(fill="x", padx=24, pady=(0, 8))

        self.btn_pdf = ctk.CTkButton(
            export_row, text="⬇ Ekspor PDF", width=130, height=34,
            fg_color="#DC2626", hover_color="#B91C1C",
            state="disabled", command=self._export_pdf,
        )
        self.btn_pdf.pack(side="left", padx=(0, 8))

        self.btn_excel = ctk.CTkButton(
            export_row, text="⬇ Ekspor Excel", width=140, height=34,
            fg_color="#16A34A", hover_color="#15803D",
            state="disabled", command=self._export_excel,
        )
        self.btn_excel.pack(side="left")

        self.label_status = ctk.CTkLabel(
            export_row, text="Belum ada laporan ditampilkan.",
            font=ctk.CTkFont(size=12), text_color="#94A3B8",
        )
        self.label_status.pack(side="right")

        # Ringkasan — height=0 agar saat kosong tidak meminta tinggi
        # default CTkFrame (200px ruang mati); berisi anak → ikut anak.
        self.summary_frame = ctk.CTkFrame(self, fg_color="transparent",
                                          height=0)
        self.summary_frame.pack(fill="x", padx=24, pady=(0, 8))
        self._summary_labels: dict[str, ctk.CTkLabel] = {}
        self.summary_frame.grid_columnconfigure((0, 1, 2, 3), weight=1,
                                               uniform="s")

        # Preview tabel
        table_frame = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=10,
                                   border_width=1, border_color="#E2E8F0")
        table_frame.pack(fill="both", expand=True, padx=24, pady=(0, 18))
        self._table_master = table_frame

        self.table = DataTable(
            table_frame,
            columns=[{"id": "placeholder", "title": "Preview laporan",
                      "width": 400}],
            height=14,
            empty_text="Pilih jenis laporan dan periode, lalu klik "
                       "'Tampilkan Laporan'.",
        )
        self.table.pack(fill="both", expand=True, padx=10, pady=10)

    # ------------------------------------------------------------------ #

    def refresh(self) -> None:
        self._reload_categories()

    # ------------------------------------------------------------------ #
    # Filter jenis & kategori
    # ------------------------------------------------------------------ #

    def _selected_report_key(self) -> str:
        title = self.combo_type.get()
        for key, t in report_service.REPORT_TYPES.items():
            if t == title:
                return key
        return "income"

    def _on_type_change(self, title: str) -> None:
        """Ganti jenis laporan → isi ulang filter kategori yang relevan."""
        if self.combo_type.get() != title:
            self.combo_type.set(title)
        for key, t in report_service.REPORT_TYPES.items():
            if t == title:
                self._report_kind = key
                break
        else:
            self._report_kind = "income"
        self._reload_categories()

    def _reload_categories(self) -> None:
        """Isi combo kategori sesuai jenis laporan terpilih.

        Pemasukan hanya menawarkan kategori pemasukan, pengeluaran hanya
        kategori pengeluaran; 'Ringkasan Saldo' tak punya rincian per
        kategori sehingga filter dinonaktifkan.
        """
        kind = getattr(self, "_report_kind", "income")
        supports_category = kind != "balance"
        self.combo_category.configure(
            state="normal" if supports_category else "disabled"
        )
        if not supports_category:
            self.combo_category.set("Semua Kategori")
            self._cat_map = {"Semua Kategori": None}
            return

        tx_type = {"income": "INCOME", "expense": "EXPENSE"}.get(kind)
        try:
            cats = category_service.list_categories(
                self.session,
                transaction_type=tx_type,
                active_only=True,
            )
        except AppError:
            return

        names = ["Semua Kategori"] + [c.name for c in cats]
        self._cat_map = {"Semua Kategori": None}
        for c in cats:
            self._cat_map[c.name] = c.id
        self.combo_category.configure(values=names)
        if self.combo_category.get() not in names:
            self.combo_category.set("Semua Kategori")

    def _generate(self) -> None:
        start = parse_date(self.entry_start.get())
        end = parse_date(self.entry_end.get())
        if start is None or end is None:
            show_toast(self, "Tanggal tidak valid (dd/mm/yyyy)", "error")
            return
        if start > end:
            show_toast(self, "Tanggal awal melebihi tanggal akhir", "error")
            return

        report_key = self._selected_report_key()
        cat_id = self._cat_map.get(self.combo_category.get())

        try:
            report = report_service.build_report(
                self.session, report_key, start, end, category_id=cat_id
            )
        except AppError as exc:
            show_toast(self, exc.user_message, "error")
            return
        except Exception:
            logger.exception("Gagal membuat laporan")
            show_toast(self, "Gagal membuat laporan", "error")
            return

        self._report = report
        try:
            self._render(report)
        except Exception:
            # Render gagal → laporan tetap dianggap gagal (jangan biarkan
            # tombol ekspor menyala untuk laporan yang tak tampil).
            logger.exception("Gagal merender laporan")
            self._report = None
            show_toast(self, "Gagal menampilkan laporan", "error")
            return
        show_toast(self, f"{report.title} berhasil dibuat", "success")

    def _render(self, report) -> None:
        # Kolom dinamis — ganti tabel lama dengan tabel baru
        columns = [
            {"id": c["key"], "title": c["title"],
             "width": 150 if c.get("align") == "right" else 130,
             "anchor": "e" if c.get("align") == "right"
             else ("center" if c.get("align") == "center" else "w")}
            for c in report.columns
        ]
        old_table = getattr(self, "table", None)
        if old_table is not None:
            old_table.destroy()
        self.table = DataTable(
            self._table_master, columns=columns, height=14,
            auto_size_columns=True,
            empty_text="Tidak ada data pada periode ini.",
        )
        self.table.pack(fill="both", expand=True, padx=10, pady=10)

        money_keys = {"amount", "income", "expense", "net", "running"}
        rows = []
        for row in report.rows:
            values = []
            for c in report.columns:
                # `col_key` dipisah dari `key` — penugasan gabungan
                # `key, val = ...` membuat `key` jadi variabel lokal fungsi
                # sehingga pembacaannya jatuh ke UnboundLocalError.
                col_key = c["key"]
                val = row.get(col_key, "")
                if col_key in money_keys:
                    values.append(format_rupiah(int(val or 0)))
                elif col_key == "date" and isinstance(val, dt.date):
                    values.append(format_date(val))
                else:
                    values.append(str(val))
            rows.append(tuple(values))
        self.table.set_rows(rows)

        # Ringkasan
        for w in self.summary_frame.winfo_children():
            w.destroy()
        self._summary_labels = {}

        items = [
            ("Saldo Awal Periode",
             format_rupiah(report.period.get("opening_balance", 0))),
            ("Total Pemasukan",
             format_rupiah(report.totals.get("income",
                                             report.period.get("total_income", 0)))),
            ("Total Pengeluaran",
             format_rupiah(report.totals.get("expense",
                                             report.period.get("total_expense", 0)))),
            ("Saldo Akhir Periode",
             format_rupiah(report.period.get("closing_balance", 0))),
        ]
        for i, (label, value) in enumerate(items):
            frame = ctk.CTkFrame(self.summary_frame, fg_color="#FFFFFF",
                                 corner_radius=8, border_width=1,
                                 border_color="#E2E8F0")
            frame.grid(row=0, column=i, sticky="nsew",
                       padx=(0 if i == 0 else 8))
            ctk.CTkLabel(
                frame, text=label.upper(),
                font=ctk.CTkFont(size=10, weight="bold"),
                text_color="#64748B",
            ).pack(padx=12, pady=(8, 0), anchor="w")
            ctk.CTkLabel(
                frame, text=value,
                font=ctk.CTkFont(size=15, weight="bold"),
                text_color="#1E293B",
            ).pack(padx=12, pady=(2, 8), anchor="w")

        self.btn_pdf.configure(state="normal")
        self.btn_excel.configure(state="normal")
        self.label_status.configure(
            text=f"{report.title} · {report.start:%d/%m/%Y} – "
                 f"{report.end:%d/%m/%Y} · {len(report.rows)} baris"
        )

    # ------------------------------------------------------------------ #

    def _ask_save_path(self, ext: str) -> Path | None:
        """Dialog "Simpan sebagai ..." untuk hasil ekspor laporan.

        Default: folder exports (lihat utils.paths.get_export_dir) dengan
        nama bawaan laporan, sehingga pengguna bebas memilih lokasi
        penyimpanan. Mengembalikan None bila pengguna membatalkan.
        """
        default = export_service.default_export_path(self._report, ext)
        label = "PDF" if ext == "pdf" else "Excel"
        chosen = filedialog.asksaveasfilename(
            parent=self.winfo_toplevel(),
            title="Simpan laporan sebagai…",
            initialdir=str(default.parent),
            initialfile=default.name,
            defaultextension=f".{ext}",
            filetypes=[(f"Dokumen {label}", f"*.{ext}"),
                       ("Semua file", "*.*")],
        )
        return Path(chosen) if chosen else None

    def _export_pdf(self) -> None:
        if self._report is None:
            return
        try:
            target = self._ask_save_path("pdf")
            if target is None:
                show_toast(self, "Ekspor PDF dibatalkan", "info")
                return
            path = export_service.export_pdf(self.session, self._report,
                                             target)
            show_toast(self, f"PDF tersimpan: {path}", "success",
                       duration_ms=5000)
            reveal_in_explorer(path)
        except AppError as exc:
            show_toast(self, exc.user_message, "error")
        except Exception:
            logger.exception("Gagal ekspor PDF")
            show_toast(self, "Gagal ekspor PDF", "error")

    def _export_excel(self) -> None:
        if self._report is None:
            return
        try:
            target = self._ask_save_path("xlsx")
            if target is None:
                show_toast(self, "Ekspor Excel dibatalkan", "info")
                return
            path = export_service.export_excel(self.session, self._report,
                                               target)
            show_toast(self, f"Excel tersimpan: {path}", "success",
                       duration_ms=5000)
            reveal_in_explorer(path)
        except AppError as exc:
            show_toast(self, exc.user_message, "error")
        except Exception:
            logger.exception("Gagal ekspor Excel")
            show_toast(self, "Gagal ekspor Excel", "error")
