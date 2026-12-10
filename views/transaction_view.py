"""
views/transaction_view.py — Halaman Pemasukan & Pengeluaran.

Fitur: daftar + pencarian + filter tanggal/kategori/status, tambah/ubah,
batalkan (void), restore, hapus fisik (Admin, hanya VOID), pagination.
"""

from __future__ import annotations

import datetime as dt
from typing import Callable

import customtkinter as ctk

import config
from components.confirm_dialog import ask_confirm
from components.data_table import DataTable
from components.form_dialog import FormDialog
from components.notification import show_toast
from core.auth import Session
from core.exceptions import AppError
from core.logging_config import get_logger
from services import category_service, settings_service, transaction_service
from utils.currency import format_rupiah, parse_rupiah
from utils.date_format import format_date, parse_date

logger = get_logger("transaction_view")

PAGE_SIZE = config.PAGE_SIZE

TYPE_LABEL = {"INCOME": "Pemasukan", "EXPENSE": "Pengeluaran"}
SOURCE_LABEL = {
    "INCOME": "Sumber Pemasukan",
    "EXPENSE": "Penerima Pengeluaran",
}


class TransactionPage(ctk.CTkFrame):
    def __init__(self, parent, session: Session, transaction_type: str,
                 on_navigate: Callable[[str], None] | None = None,
                 **kwargs):
        super().__init__(parent, fg_color="#F8FAFC", **kwargs)
        self.session = session
        self.tx_type = transaction_type
        self.label = TYPE_LABEL[transaction_type]
        self.on_navigate = on_navigate
        self._gated = False

        self._filters = {
            "search": "", "start": None, "end": None,
            "category_id": None, "status": None,
        }
        self._page = 0
        self._selected_id: int | None = None

        self._build()

    # ------------------------------------------------------------------ #
    # UI
    # ------------------------------------------------------------------ #

    def _build(self) -> None:
        # Header
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(20, 8))

        ctk.CTkLabel(
            header, text=f"Data {self.label}",
            font=ctk.CTkFont(size=16, weight="bold"), text_color="#1E293B",
        ).pack(side="left")

        self.btn_add = ctk.CTkButton(
            header,
            text=f"+ Tambah {self.label}",
            width=170, height=36,
            fg_color="#16A34A" if self.tx_type == "INCOME" else "#DC2626",
            hover_color="#15803D" if self.tx_type == "INCOME" else "#B91C1C",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._on_add,
        )
        self.btn_add.pack(side="right")

        # Gerbang onboarding — peringatan bila data desa/saldo awal belum
        # lengkap (fitur dinonaktifkan; tombol terkunci).
        self.gate_banner = ctk.CTkFrame(
            self, fg_color="#FFFBEB", corner_radius=10,
            border_width=1, border_color="#D4A017",
        )
        gate_row = ctk.CTkFrame(self.gate_banner, fg_color="transparent")
        gate_row.pack(fill="x", padx=14, pady=(10, 10))
        ctk.CTkLabel(
            gate_row, text="⚠",
            font=ctk.CTkFont(size=20), text_color="#B8860B",
        ).pack(side="left", padx=(0, 10))
        gate_text = ctk.CTkFrame(gate_row, fg_color="transparent")
        gate_text.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            gate_text,
            text=f"Fitur {self.label} belum aktif",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#92400E", anchor="w",
        ).pack(fill="x")
        self.gate_detail = ctk.CTkLabel(
            gate_text, text="",
            font=ctk.CTkFont(size=12), text_color="#B45309",
            anchor="w", justify="left", wraplength=700,
        )
        self.gate_detail.pack(fill="x", pady=(2, 0))
        if self.on_navigate is not None:
            ctk.CTkButton(
                gate_row, text="Buka Pengaturan Desa", width=175, height=34,
                fg_color="#D4A017", hover_color="#B8860B",
                font=ctk.CTkFont(size=13, weight="bold"),
                command=lambda: self.on_navigate("settings"),
            ).pack(side="right")

        # Filter bar — grid 2 baris agar tidak tumpah saat jendela sempit
        self.filter_panel = ctk.CTkFrame(
            self, fg_color="#FFFFFF", corner_radius=10,
            border_width=1, border_color="#E2E8F0")
        self.filter_panel.pack(fill="x", padx=24, pady=(0, 10))

        inner = ctk.CTkFrame(self.filter_panel, fg_color="transparent")
        inner.pack(fill="x", padx=14, pady=10)
        inner.grid_columnconfigure(0, weight=1)  # kolom "Cari" melebar
        inner.grid_columnconfigure(1, weight=1)  # kolom "Kategori" melebar

        # Baris 0 — pencarian & rentang tanggal
        ctk.CTkLabel(inner, text="Cari", font=ctk.CTkFont(size=12),
                     text_color="#64748B").grid(
            row=0, column=0, sticky="w", padx=(0, 6))
        self.entry_search = ctk.CTkEntry(
            inner, height=30, placeholder_text="Kode / keterangan…")
        self.entry_search.grid(row=1, column=0, sticky="ew",
                               padx=(0, 12), pady=(3, 0))
        self.entry_search.bind("<Return>", lambda _e: self._apply_filter())

        ctk.CTkLabel(inner, text="Dari", font=ctk.CTkFont(size=12),
                     text_color="#64748B").grid(
            row=0, column=1, sticky="w", padx=(0, 6))
        self.entry_start = ctk.CTkEntry(inner, width=110, height=30,
                                        placeholder_text="dd/mm/yyyy")
        self.entry_start.grid(row=1, column=1, sticky="w",
                              padx=(0, 8), pady=(3, 0))

        ctk.CTkLabel(inner, text="Sampai", font=ctk.CTkFont(size=12),
                     text_color="#64748B").grid(
            row=0, column=2, sticky="w", padx=(0, 6))
        self.entry_end = ctk.CTkEntry(inner, width=110, height=30,
                                      placeholder_text="dd/mm/yyyy")
        self.entry_end.grid(row=1, column=2, sticky="w",
                            padx=(0, 4), pady=(3, 0))

        # Baris 1 — kategori, status, aksi
        ctk.CTkLabel(inner, text="Kategori", font=ctk.CTkFont(size=12),
                     text_color="#64748B").grid(
            row=0, column=3, sticky="w", padx=(12, 6))
        self.combo_category = ctk.CTkOptionMenu(
            inner, height=30,
            values=["Semua Kategori"],
            fg_color="#FFFFFF", text_color="#1E293B",
            button_color="#14532D", corner_radius=6,
            command=lambda _v: self._apply_filter(),
        )
        self.combo_category.grid(row=1, column=3, sticky="ew",
                                 padx=(12, 8), pady=(3, 0))
        self._category_map: dict[str, int | None] = {"Semua Kategori": None}

        ctk.CTkLabel(inner, text="Status", font=ctk.CTkFont(size=12),
                     text_color="#64748B").grid(
            row=0, column=4, sticky="w", padx=(0, 6))
        self.combo_status = ctk.CTkOptionMenu(
            inner, width=140, height=30,
            values=["Semua Status", "Aktif", "Dibatalkan"],
            fg_color="#FFFFFF", text_color="#1E293B",
            button_color="#14532D", corner_radius=6,
            command=lambda _v: self._apply_filter(),
        )
        self.combo_status.grid(row=1, column=4, sticky="w",
                               padx=(0, 12), pady=(3, 0))

        ctk.CTkButton(
            inner, text="Terapkan", width=90, height=30,
            fg_color="#14532D", hover_color="#166534",
            command=self._apply_filter,
        ).grid(row=1, column=5, sticky="e", padx=(0, 6), pady=(3, 0))
        ctk.CTkButton(
            inner, text="Reset", width=70, height=30,
            fg_color="#E2E8F0", text_color="#1E293B", hover_color="#CBD5E1",
            command=self._reset_filter,
        ).grid(row=1, column=6, sticky="e", pady=(3, 0))

        # Ringkasan
        self.label_summary = ctk.CTkLabel(
            self, text="", font=ctk.CTkFont(size=12),
            text_color="#64748B", anchor="w",
        )
        self.label_summary.pack(fill="x", padx=26, pady=(0, 6))

        # Tabel
        table_frame = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=10,
                                   border_width=1, border_color="#E2E8F0")
        table_frame.pack(fill="both", expand=True, padx=24, pady=(0, 6))

        self.table = DataTable(
            table_frame,
            columns=[
                {"id": "code", "title": "Kode", "width": 155},
                {"id": "date", "title": "Tanggal", "width": 95,
                 "anchor": "center"},
                {"id": "category", "title": "Kategori", "width": 165},
                {"id": "source", "title": SOURCE_LABEL[self.tx_type],
                 "width": 180},
                {"id": "desc", "title": "Keterangan", "width": 220},
                {"id": "method", "title": "Metode", "width": 90,
                 "anchor": "center"},
                {"id": "amount", "title": "Nominal", "width": 140,
                 "anchor": "e"},
                {"id": "status", "title": "Status", "width": 95,
                 "anchor": "center"},
            ],
            height=14,
            empty_text=f"Belum ada data {self.label.lower()}.",
            on_select=self._on_select,
            on_double_click=lambda _id: self._on_edit(),
        )
        self.table.pack(fill="both", expand=True, padx=10, pady=10)

        # Aksi + pagination
        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.pack(fill="x", padx=24, pady=(0, 18))

        actions = ctk.CTkFrame(bottom, fg_color="transparent")
        actions.pack(side="left")

        self.btn_edit = ctk.CTkButton(
            actions, text="Ubah", width=80, height=32,
            fg_color="#14532D", hover_color="#166534",
            state="disabled", command=self._on_edit,
        )
        self.btn_edit.pack(side="left", padx=(0, 6))

        self.btn_void = ctk.CTkButton(
            actions, text="Batalkan", width=95, height=32,
            fg_color="#D4A017", hover_color="#B8860B",
            state="disabled", command=self._on_void,
        )
        self.btn_void.pack(side="left", padx=(0, 6))

        self.btn_restore = ctk.CTkButton(
            actions, text="Aktifkan", width=90, height=32,
            fg_color="#16A34A", hover_color="#15803D",
            state="disabled", command=self._on_restore,
        )
        self.btn_restore.pack(side="left", padx=(0, 6))

        self.btn_delete = ctk.CTkButton(
            actions, text="Hapus Fisik", width=100, height=32,
            fg_color="#DC2626", hover_color="#B91C1C",
            state="disabled", command=self._on_delete,
        )
        self.btn_delete.pack(side="left")

        # Pagination
        pag = ctk.CTkFrame(bottom, fg_color="transparent")
        pag.pack(side="right")

        self.btn_prev = ctk.CTkButton(
            pag, text="‹ Sebelumnya", width=110, height=32,
            fg_color="#E2E8F0", text_color="#1E293B", hover_color="#CBD5E1",
            state="disabled", command=self._prev_page,
        )
        self.btn_prev.pack(side="left", padx=(0, 6))
        self.label_page = ctk.CTkLabel(pag, text="Hal 1 / 1",
                                       font=ctk.CTkFont(size=12),
                                       text_color="#1E293B", width=90)
        self.label_page.pack(side="left")
        self.btn_next = ctk.CTkButton(
            pag, text="Berikutnya ›", width=110, height=32,
            fg_color="#E2E8F0", text_color="#1E293B", hover_color="#CBD5E1",
            state="disabled", command=self._next_page,
        )
        self.btn_next.pack(side="left")

        self._rows_cache: list = []
        self._refresh_gate_state()

    # ------------------------------------------------------------------ #
    # Gerbang onboarding
    # ------------------------------------------------------------------ #

    def _refresh_gate_state(self) -> None:
        """Tampilkan/sembunyikan peringatan & kunci aksi sesuai gerbang."""
        missing = settings_service.missing_setup_items()
        self._gated = bool(missing)

        if self._gated:
            detail = settings_service.ONBOARDING_HINT
            if missing:
                detail += f"  (belum diisi: {', '.join(missing)})"
            self.gate_detail.configure(text=detail)
            # `before=` menjaga posisi tepat di bawah header
            self.gate_banner.pack(
                fill="x", padx=24, pady=(0, 10),
                before=self.filter_panel,
            )
            self.btn_add.configure(
                state="disabled",
                fg_color="#94A3B8", hover_color="#94A3B8",
                text_color="#F1F5F9",
            )
        else:
            self.gate_banner.pack_forget()
            self.btn_add.configure(
                state="normal",
                fg_color=("#16A34A" if self.tx_type == "INCOME" else "#DC2626"),
                hover_color=("#15803D" if self.tx_type == "INCOME"
                             else "#B91C1C"),
                text_color="#FFFFFF",
            )

        self._update_action_buttons()

    # ------------------------------------------------------------------ #
    # Data
    # ------------------------------------------------------------------ #

    def refresh(self) -> None:
        self._refresh_gate_state()
        self._load_categories()
        self._load_table()

    def _load_categories(self) -> None:
        try:
            cats = category_service.list_categories(
                self.session, transaction_type=self.tx_type, active_only=True
            )
        except AppError as exc:
            show_toast(self, exc.user_message, "error")
            return

        names = ["Semua Kategori"] + [c.name for c in cats]
        self._category_map = {"Semua Kategori": None}
        for c in cats:
            self._category_map[c.name] = c.id
        self.combo_category.configure(values=names)
        current = self.combo_category.get()
        if current not in names:
            self.combo_category.set("Semua Kategori")

    def _load_table(self) -> None:
        status_map = {"Aktif": "ACTIVE", "Dibatalkan": "VOID"}
        self._filters["status"] = status_map.get(self.combo_status.get())
        self._filters["category_id"] = self._category_map.get(
            self.combo_category.get()
        )

        try:
            rows, total = transaction_service.list_transactions(
                self.session,
                self.tx_type,
                start=self._filters["start"],
                end=self._filters["end"],
                category_id=self._filters["category_id"],
                search=self._filters["search"] or None,
                status=self._filters["status"],
                limit=PAGE_SIZE,
                offset=self._page * PAGE_SIZE,
            )
        except AppError as exc:
            show_toast(self, exc.user_message, "error")
            return

        self._rows_cache = rows
        table_rows = []
        for t in rows:
            status = "Aktif" if t.status == "ACTIVE" else "Dibatalkan"
            table_rows.append((
                t.transaction_code,
                format_date(t.transaction_date),
                t.category.name if t.category else "-",
                t.source_or_recipient,
                t.description or "-",
                t.payment_method or "-",
                format_rupiah(t.amount),
                status,
            ))
        self.table.set_rows(table_rows, item_ids=[t.id for t in rows])

        # Ringkasan total (seluruh hasil filter, bukan hanya halaman ini)
        try:
            all_rows, _ = transaction_service.list_transactions(
                self.session, self.tx_type,
                start=self._filters["start"], end=self._filters["end"],
                category_id=self._filters["category_id"],
                search=self._filters["search"] or None,
                status=self._filters["status"],
            )
            total_amount = sum(r.amount for r in all_rows)
        except AppError:
            total_amount = 0
            all_rows = []

        sign = "+" if self.tx_type == "INCOME" else "−"
        self.label_summary.configure(
            text=f"{len(all_rows)} transaksi · Total {self.label.lower()}: "
                 f"{sign} {format_rupiah(total_amount)}"
        )

        pages = max((total + PAGE_SIZE - 1) // PAGE_SIZE, 1)
        self.label_page.configure(text=f"Hal {self._page + 1} / {pages}")
        self.btn_prev.configure(
            state="normal" if self._page > 0 else "disabled"
        )
        self.btn_next.configure(
            state="normal" if self._page + 1 < pages else "disabled"
        )
        self._selected_id = None
        self._update_action_buttons()

    def _apply_filter(self) -> None:
        search = self.entry_search.get().strip()
        start = parse_date(self.entry_start.get()) if self.entry_start.get().strip() else None
        end = parse_date(self.entry_end.get()) if self.entry_end.get().strip() else None

        if self.entry_start.get().strip() and start is None:
            show_toast(self, "Tanggal awal tidak valid (dd/mm/yyyy)", "error")
            return
        if self.entry_end.get().strip() and end is None:
            show_toast(self, "Tanggal akhir tidak valid (dd/mm/yyyy)", "error")
            return
        if start and end and start > end:
            show_toast(self, "Tanggal awal melebihi tanggal akhir", "error")
            return

        self._filters.update(search=search, start=start, end=end)
        self._page = 0
        self._load_table()

    def _reset_filter(self) -> None:
        self.entry_search.delete(0, "end")
        self.entry_start.delete(0, "end")
        self.entry_end.delete(0, "end")
        self.combo_category.set("Semua Kategori")
        self.combo_status.set("Semua Status")
        self._filters = {
            "search": "", "start": None, "end": None,
            "category_id": None, "status": None,
        }
        self._page = 0
        self._load_table()

    def _prev_page(self) -> None:
        if self._page > 0:
            self._page -= 1
            self._load_table()

    def _next_page(self) -> None:
        self._page += 1
        self._load_table()

    # ------------------------------------------------------------------ #
    # Seleksi & aksi
    # ------------------------------------------------------------------ #

    def _selected_tx(self):
        if self._selected_id is None:
            return None
        for t in self._rows_cache:
            if t.id == self._selected_id:
                return t
        return None

    def _on_select(self, item_id) -> None:
        self._selected_id = item_id
        self._update_action_buttons()

    def _update_action_buttons(self) -> None:
        tx = self._selected_tx()
        if tx is None or self._gated:
            for b in (self.btn_edit, self.btn_void,
                      self.btn_restore, self.btn_delete):
                b.configure(state="disabled")
            return

        is_active = tx.status == "ACTIVE"
        self.btn_edit.configure(state="normal" if is_active else "disabled")
        self.btn_void.configure(state="normal" if is_active else "disabled")
        self.btn_restore.configure(state="disabled" if is_active else "normal")
        # Hapus fisik: hanya Admin + hanya VOID
        can_delete = (not is_active) and self.session.is_admin
        self.btn_delete.configure(
            state="normal" if can_delete else "disabled"
        )

    # ------------------------------------------------------------------ #
    # Form tambah/ubah
    # ------------------------------------------------------------------ #

    def _form_fields(self, tx=None) -> list[dict]:
        cats = category_service.list_categories(
            self.session, transaction_type=self.tx_type, active_only=True
        )
        cat_names = [c.name for c in cats]
        cat_by_name = {c.name: c.id for c in cats}

        default_cat = ""
        if tx is not None and tx.category:
            default_cat = tx.category.name
        elif cat_names:
            default_cat = cat_names[0]

        self._cat_by_name = cat_by_name

        return [
            {"key": "transaction_date", "label": "Tanggal Transaksi",
             "type": "text", "required": True,
             "placeholder": "dd/mm/yyyy",
             "default": format_date(tx.transaction_date)
             if tx else format_date(dt.date.today())},
            {"key": "category", "label": "Kategori", "type": "combo",
             "values": cat_names, "default": default_cat, "required": True},
            {"key": "source_or_recipient",
             "label": SOURCE_LABEL[self.tx_type],
             "type": "text", "required": True, "max_len": 120,
             "default": tx.source_or_recipient if tx else ""},
            {"key": "amount", "label": "Nominal (Rp)", "type": "text",
             "required": True, "placeholder": "contoh: 1.500.000",
             "default": format_rupiah(tx.amount, with_symbol=False)
             if tx else ""},
            {"key": "description", "label": "Keterangan", "type": "text",
             "default": (tx.description or "") if tx else ""},
            {"key": "payment_method", "label": "Metode Pembayaran",
             "type": "combo",
             "values": list(transaction_service.PAYMENT_METHODS),
             "default": tx.payment_method or "Tunai" if tx else "Tunai"},
            {"key": "receipt_number", "label": "Nomor Bukti", "type": "text",
             "default": (tx.receipt_number or "") if tx else ""},
        ]

    def _on_add(self) -> None:
        if self._gated:
            show_toast(self, settings_service.ONBOARDING_HINT, "warning")
            return
        dlg = FormDialog(
            self.winfo_toplevel(),
            title=f"Tambah {self.label}",
            fields=self._form_fields(),
            submit_text="Simpan",
        )
        self.winfo_toplevel().wait_window(dlg)
        if not dlg.result:
            return

        values = self._to_service_values(dlg.values)
        try:
            tx = transaction_service.create_transaction(
                self.session, values, self.tx_type
            )
            show_toast(
                self,
                f"{self.label} {tx.transaction_code} berhasil disimpan",
                "success",
            )
            self.refresh()
        except AppError as exc:
            show_toast(self, exc.user_message, "error")
        except Exception:
            logger.exception("Gagal menyimpan transaksi")
            show_toast(self, "Terjadi kesalahan saat menyimpan", "error")

    def _on_edit(self) -> None:
        tx = self._selected_tx()
        if tx is None or tx.status != "ACTIVE":
            return

        dlg = FormDialog(
            self.winfo_toplevel(),
            title=f"Ubah {self.label} — {tx.transaction_code}",
            fields=self._form_fields(tx),
            submit_text="Simpan Perubahan",
        )
        self.winfo_toplevel().wait_window(dlg)
        if not dlg.result:
            return

        values = self._to_service_values(dlg.values)
        try:
            transaction_service.update_transaction(
                self.session, tx.id, values
            )
            show_toast(self, "Transaksi berhasil diperbarui", "success")
            self.refresh()
        except AppError as exc:
            show_toast(self, exc.user_message, "error")
        except Exception:
            logger.exception("Gagal mengubah transaksi")
            show_toast(self, "Terjadi kesalahan saat mengubah", "error")

    def _to_service_values(self, form: dict) -> dict:
        cat_name = form.get("category", "")
        category_id = self._cat_by_name.get(cat_name)
        return {
            "transaction_date": form.get("transaction_date"),
            "category_id": category_id,
            "source_or_recipient": form.get("source_or_recipient"),
            "amount": form.get("amount"),
            "description": form.get("description"),
            "payment_method": form.get("payment_method"),
            "receipt_number": form.get("receipt_number"),
        }

    def _on_void(self) -> None:
        tx = self._selected_tx()
        if tx is None:
            return
        ok = ask_confirm(
            self.winfo_toplevel(),
            f"Batalakan {self.label}",
            f"Batalkan transaksi {tx.transaction_code} "
            f"senilai {format_rupiah(tx.amount)}?\n"
            "Transaksi tidak dihitung pada saldo dan tetap tercatat di "
            "riwayat.",
            confirm_text="Batalkan", danger=True,
        )
        if not ok:
            return
        try:
            transaction_service.void_transaction(self.session, tx.id)
            show_toast(self, f"Transaksi {tx.transaction_code} dibatalkan",
                       "success")
            self.refresh()
        except AppError as exc:
            show_toast(self, exc.user_message, "error")

    def _on_restore(self) -> None:
        tx = self._selected_tx()
        if tx is None:
            return
        try:
            transaction_service.restore_transaction(self.session, tx.id)
            show_toast(self, f"Transaksi {tx.transaction_code} diaktifkan",
                       "success")
            self.refresh()
        except AppError as exc:
            show_toast(self, exc.user_message, "error")

    def _on_delete(self) -> None:
        tx = self._selected_tx()
        if tx is None:
            return
        ok = ask_confirm(
            self.winfo_toplevel(),
            "Hapus Permanen",
            f"Hapus permanen transaksi {tx.transaction_code}?\n"
            "Tindakan ini tidak dapat dibatalkan.",
            confirm_text="Hapus", danger=True,
        )
        if not ok:
            return
        try:
            transaction_service.delete_transaction_permanently(
                self.session, tx.id
            )
            show_toast(self, "Transaksi dihapus permanen", "success")
            self.refresh()
        except AppError as exc:
            show_toast(self, exc.user_message, "error")
