"""
views/balance_view.py — Halaman Saldo Kas.

Menampilkan: saldo awal, total pemasukan, total pengeluaran, saldo akhir,
rincian per periode, dan histori transaksi pembentuk saldo.
Pengubahan saldo awal khusus Admin (audit log).
"""

from __future__ import annotations

import datetime as dt
from typing import Callable

import customtkinter as ctk

from components.data_table import DataTable
from components.form_dialog import FormDialog
from components.notification import show_toast
from components.stat_card import StatCard
from core import permissions as perms
from core.auth import Session
from core.exceptions import AppError
from core.logging_config import get_logger
from services import balance_service, settings_service
from theme import COLORS
from utils.currency import format_rupiah
from utils.date_format import format_date, parse_date

logger = get_logger("balance_view")


class BalanceView(ctk.CTkFrame):
    def __init__(self, parent, session: Session, *,
                 on_settings_changed: Callable[[], None] | None = None,
                 **kwargs):
        super().__init__(parent, fg_color="#F8FAFC", **kwargs)
        self.session = session
        self.on_settings_changed = on_settings_changed
        self._range: tuple[dt.date | None, dt.date | None] = (None, None)
        self._build()

    def _notify_changed(self) -> None:
        """Beri tahu MainView agar gerbang onboarding dihitung ulang."""
        if self.on_settings_changed is None:
            return
        try:
            self.on_settings_changed()
        except Exception:
            logger.exception("Gagal memberi tahu perubahan saldo awal")

    def _build(self) -> None:
        # Header: judul + aksi (filter di panel sendiri)
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(20, 8))

        ctk.CTkLabel(
            header, text="Saldo Kas",
            font=ctk.CTkFont(size=16, weight="bold"), text_color="#1E293B",
        ).pack(side="left")

        if perms.has_permission(self.session, perms.PERM_BALANCE_EDIT):
            ctk.CTkButton(
                header, text="Ubah Saldo Awal", width=150, height=34,
                fg_color="#D4A017", hover_color="#B8860B",
                font=ctk.CTkFont(size=13, weight="bold"),
                command=self._edit_starting_balance,
            ).pack(side="right")

        # Panel filter periode
        filt = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=10,
                            border_width=1, border_color="#E2E8F0")
        filt.pack(fill="x", padx=24, pady=(0, 10))

        inner = ctk.CTkFrame(filt, fg_color="transparent")
        inner.pack(fill="x", padx=14, pady=10)

        ctk.CTkLabel(inner, text="Dari", font=ctk.CTkFont(size=12),
                     text_color="#64748B").pack(side="left", padx=(0, 4))
        self.entry_start = ctk.CTkEntry(inner, width=110, height=30,
                                        placeholder_text="dd/mm/yyyy")
        self.entry_start.pack(side="left", padx=(0, 8))
        ctk.CTkLabel(inner, text="Sampai", font=ctk.CTkFont(size=12),
                     text_color="#64748B").pack(side="left", padx=(0, 4))
        self.entry_end = ctk.CTkEntry(inner, width=110, height=30,
                                      placeholder_text="dd/mm/yyyy")
        self.entry_end.pack(side="left", padx=(0, 8))
        ctk.CTkButton(
            inner, text="Terapkan", width=90, height=30,
            fg_color="#14532D", hover_color="#166534",
            command=self._apply_filter,
        ).pack(side="left", padx=(0, 6))
        ctk.CTkButton(
            inner, text="Reset", width=70, height=30,
            fg_color="#E2E8F0", text_color="#1E293B", hover_color="#CBD5E1",
            command=self._reset_filter,
        ).pack(side="left")

        ctk.CTkLabel(
            inner, text="Saldo = Saldo Awal + Pemasukan − Pengeluaran",
            font=ctk.CTkFont(size=11), text_color="#94A3B8",
        ).pack(side="right")

        # Kartu ringkasan periode — WAJIB di-grid ke parent, kalau tidak
        # kartu tidak tampil dan frame induk jadi ruang kosong 250px.
        cards = ctk.CTkFrame(self, fg_color="transparent", height=0)
        cards.pack(fill="x", padx=24, pady=(0, 12))
        cards.grid_columnconfigure((0, 1, 2, 3, 4), weight=1, uniform="c")
        cards.grid_rowconfigure(0, minsize=84)

        self.card_starting = StatCard(
            cards, "Saldo Awal Desa",
            accent=COLORS["primary"], value_color=COLORS["primary"],
            icon="💰", icon_bg=COLORS["badge_primary"],
            icon_color=COLORS["primary"], height=84,
        )
        self.card_opening = StatCard(
            cards, "Saldo Awal Periode",
            accent=COLORS["text_faint"], value_color=COLORS["text"],
            icon="📅", icon_bg=COLORS["table_header"],
            icon_color=COLORS["text_muted"], height=84,
        )
        self.card_income = StatCard(
            cards, "Total Pemasukan",
            accent=COLORS["secondary"], value_color=COLORS["secondary"],
            icon="↗", icon_bg=COLORS["badge_secondary"],
            icon_color=COLORS["secondary"], height=84,
        )
        self.card_expense = StatCard(
            cards, "Total Pengeluaran",
            accent=COLORS["danger"], value_color=COLORS["danger"],
            icon="↘", icon_bg=COLORS["badge_danger"],
            icon_color=COLORS["danger"], height=84,
        )
        self.card_closing = StatCard(
            cards, "Saldo Akhir Periode",
            accent=COLORS["primary"], value_color=COLORS["primary"],
            icon="✓", icon_bg=COLORS["badge_primary"],
            icon_color=COLORS["primary"], height=84,
        )
        for i, card in enumerate((self.card_starting, self.card_opening,
                                  self.card_income, self.card_expense,
                                  self.card_closing)):
            card.grid(row=0, column=i, sticky="nsew",
                      padx=(0 if i == 0 else 6))

        # Tabel rincian
        ctk.CTkLabel(
            self, text="Histori Transaksi Pembentuk Saldo",
            font=ctk.CTkFont(size=14, weight="bold"), text_color="#1E293B",
        ).pack(anchor="w", padx=26, pady=(4, 6))

        table_frame = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=10,
                                   border_width=1, border_color="#E2E8F0")
        table_frame.pack(fill="both", expand=True, padx=24, pady=(0, 18))

        self.table = DataTable(
            table_frame,
            columns=[
                {"id": "code", "title": "Kode", "width": 155},
                {"id": "date", "title": "Tanggal", "width": 95,
                 "anchor": "center"},
                {"id": "type", "title": "Jenis", "width": 105,
                 "anchor": "center"},
                {"id": "category", "title": "Kategori", "width": 170},
                {"id": "source", "title": "Sumber / Penerima", "width": 190},
                {"id": "desc", "title": "Keterangan", "width": 210},
                {"id": "amount", "title": "Nominal", "width": 140,
                 "anchor": "e"},
            ],
            height=14,
            empty_text="Belum ada transaksi pada periode ini.",
        )
        self.table.pack(fill="both", expand=True, padx=10, pady=10)

    # ------------------------------------------------------------------ #

    def refresh(self) -> None:
        start, end = self._range
        try:
            summary = balance_service.get_summary(self.session, start, end)
            period = balance_service.get_period_balance(
                self.session,
                start or dt.date(2000, 1, 1),
                end or dt.date.today(),
            )
            rows = balance_service.list_balance_breakdown(
                self.session, start, end
            )
        except AppError as exc:
            show_toast(self, exc.user_message, "error")
            return
        except Exception:
            logger.exception("Gagal memuat saldo")
            show_toast(self, "Gagal memuat data saldo", "error")
            return

        self.card_starting.set(format_rupiah(summary.starting_balance))
        self.card_opening.set(format_rupiah(period["opening_balance"]))
        self.card_income.set(format_rupiah(period["total_income"]))
        self.card_expense.set(format_rupiah(period["total_expense"]))
        self.card_closing.set(format_rupiah(period["closing_balance"]))

        table_rows = []
        for r in rows:
            jenis = "Pemasukan" if r["type"] == "INCOME" else "Pengeluaran"
            table_rows.append((
                r["code"], format_date(r["date"]), jenis,
                r["category"], r["source_or_recipient"],
                r["description"] or "-",
                format_rupiah(r["amount"]),
            ))
        self.table.set_rows(table_rows, item_ids=[r["id"] for r in rows])

    def _apply_filter(self) -> None:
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
        self._range = (start, end)
        self.refresh()

    def _reset_filter(self) -> None:
        self.entry_start.delete(0, "end")
        self.entry_end.delete(0, "end")
        self._range = (None, None)
        self.refresh()

    def _edit_starting_balance(self) -> None:
        current = settings_service.get_settings(self.session)
        dlg = FormDialog(
            self.winfo_toplevel(),
            title="Ubah Saldo Awal Desa",
            fields=[
                {"key": "starting_balance", "label": "Saldo Awal (Rp)",
                 "type": "text", "required": True,
                 "default": format_rupiah(
                     current.starting_balance, with_symbol=False),
                 "placeholder": "contoh: 50.000.000"},
            ],
            submit_text="Simpan",
        )
        self.winfo_toplevel().wait_window(dlg)
        if not dlg.result:
            return

        from utils.currency import parse_rupiah

        amount = parse_rupiah(dlg.values["starting_balance"])
        if amount is None or amount < 0:
            show_toast(self, "Saldo awal tidak valid (angka ≥ 0)", "error")
            return

        try:
            settings_service.update_settings(
                self.session, starting_balance=amount
            )
            show_toast(self, "Saldo awal diperbarui dan tercatat di audit log",
                       "success")
            self.refresh()
            self._notify_changed()
        except AppError as exc:
            show_toast(self, exc.user_message, "error")
