"""
views/dashboard_view.py — Dashboard mengikuti acuan
`contoh-aplikasi/python_app/ui/dashboard_view.py`:

    toolbar (judul + aksi) → panel filter → 4 kartu KPI berwarna →
    grafik → baris bawah: tabel transaksi terbaru (3/4) + kartu
    "Ringkasan Saldo Kas" (1/4).

Seluruh angka dari dashboard_service (SQLite).
"""

from __future__ import annotations

import datetime as dt

import customtkinter as ctk

from components.data_table import DataTable
from components.stat_card import StatCard
from core import permissions as perms
from core.auth import Session
from core.logging_config import get_logger
from services import dashboard_service
from theme import COLORS, FONTS, LAYOUT, panel
from utils.currency import format_rupiah
from utils.date_format import format_date, format_month_id

logger = get_logger("dashboard_view")

# Warna grafik konsisten dengan design tokens
C_INCOME = COLORS["secondary"]
C_EXPENSE = COLORS["danger"]
C_GRID = COLORS["border"]
C_TEXT = COLORS["text_muted"]

CHART_HEIGHT = 215


class DashboardView(ctk.CTkFrame):
    def __init__(self, parent, session: Session, on_navigate=None, **kwargs):
        super().__init__(parent, fg_color=COLORS["background"], **kwargs)
        self.session = session
        self.on_navigate = on_navigate
        self._range: tuple[dt.date | None, dt.date | None] = (None, None)
        self._summary = None
        self._build()

    # ------------------------------------------------------------------ #
    # UI
    # ------------------------------------------------------------------ #

    def _build(self) -> None:
        # Toolbar: judul di kiri, aksi di kanan (pola halaman lain)
        header = ctk.CTkFrame(self, fg_color="transparent", height=0)
        header.pack(fill="x", padx=LAYOUT["pad_outer"], pady=(18, 8))

        ctk.CTkLabel(
            header, text="Ringkasan Keuangan",
            font=FONTS["h2"], text_color=COLORS["text"],
        ).pack(side="left")

        if self.on_navigate is not None and perms.has_permission(
            self.session, perms.PERM_TRANSACTION_VIEW
        ):
            ctk.CTkButton(
                header,
                text="+ Tambah Transaksi",
                height=34,
                corner_radius=LAYOUT["control_radius"],
                fg_color=COLORS["primary"],
                hover_color=COLORS["primary_hover"],
                font=FONTS["body_bold"],
                command=lambda: self.on_navigate("transaction"),
            ).pack(side="right")

        # Panel filter periode
        filt = panel(self)
        filt.pack(fill="x", padx=LAYOUT["pad_outer"], pady=(0, 10))

        inner = ctk.CTkFrame(filt, fg_color="transparent", height=0)
        inner.pack(fill="x", padx=LAYOUT["pad_inner"], pady=10)

        ctk.CTkLabel(inner, text="Dari", font=FONTS["body"],
                     text_color=COLORS["text_muted"]).pack(
            side="left", padx=(0, 4))
        self.entry_start = ctk.CTkEntry(
            inner, width=110, height=30, placeholder_text="dd/mm/yyyy")
        self.entry_start.pack(side="left", padx=(0, 8))

        ctk.CTkLabel(inner, text="Sampai", font=FONTS["body"],
                     text_color=COLORS["text_muted"]).pack(
            side="left", padx=(0, 4))
        self.entry_end = ctk.CTkEntry(
            inner, width=110, height=30, placeholder_text="dd/mm/yyyy")
        self.entry_end.pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            inner, text="Terapkan", width=90, height=30,
            fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
            command=self._apply_filter,
        ).pack(side="left", padx=(0, 6))
        ctk.CTkButton(
            inner, text="Reset", width=70, height=30,
            fg_color=COLORS["border"], text_color=COLORS["text"],
            hover_color=COLORS["border_strong"],
            command=self._reset_filter,
        ).pack(side="left")

        ctk.CTkLabel(
            inner, text="Kosongkan untuk menampilkan seluruh data",
            font=FONTS["small"], text_color=COLORS["text_faint"],
        ).pack(side="right")

        # 4 kartu KPI — nilai berwarna seperti acuan
        cards = ctk.CTkFrame(self, fg_color="transparent", height=0)
        cards.pack(fill="x", padx=LAYOUT["pad_outer"], pady=(4, 12))
        cards.grid_columnconfigure((0, 1, 2, 3), weight=1, uniform="kpi")
        cards.grid_rowconfigure(0, minsize=96)

        self.card_balance = StatCard(
            cards, "Total Saldo Kas", "Rp 0",
            accent=COLORS["primary"], value_color=COLORS["primary"],
            icon="💰", icon_bg=COLORS["badge_primary"],
            icon_color=COLORS["primary"],
            subtitle="Saldo awal + selisih kas berjalan", height=96,
        )
        self.card_income = StatCard(
            cards, "Total Pemasukan", "Rp 0",
            accent=COLORS["secondary"], value_color=COLORS["secondary"],
            icon="↗", icon_bg=COLORS["badge_secondary"],
            icon_color=COLORS["secondary"],
            subtitle="Seluruh pemasukan pada periode", height=96,
        )
        self.card_expense = StatCard(
            cards, "Total Pengeluaran", "Rp 0",
            accent=COLORS["danger"], value_color=COLORS["danger"],
            icon="↘", icon_bg=COLORS["badge_danger"],
            icon_color=COLORS["danger"],
            subtitle="Seluruh pengeluaran pada periode", height=96,
        )
        self.card_count = StatCard(
            cards, "Jumlah Transaksi", "0",
            accent=COLORS["accent"], value_color=COLORS["accent_text"],
            icon="🧾", icon_bg=COLORS["badge_accent"],
            icon_color=COLORS["accent_text"],
            subtitle="Transaksi aktif pada periode", height=96,
        )
        for i, card in enumerate(
            (self.card_balance, self.card_income,
             self.card_expense, self.card_count)
        ):
            card.grid(row=0, column=i, sticky="nsew",
                      padx=(0 if i == 0 else 8, 0 if i == 3 else 8))

        # Grafik
        charts = ctk.CTkFrame(self, fg_color="transparent", height=0)
        charts.pack(fill="x", padx=LAYOUT["pad_outer"], pady=(0, 6))
        charts.grid_columnconfigure(0, weight=3)
        charts.grid_columnconfigure(1, weight=2)
        charts.grid_rowconfigure(0, minsize=CHART_HEIGHT)
        self._chart_title_labels: dict[
            ctk.CTkFrame, ctk.CTkLabel
        ] = {}

        self.frame_chart_monthly = self._chart_panel(
            charts, "Pemasukan vs Pengeluaran (Bulanan)"
        )
        self.frame_chart_monthly.grid(row=0, column=0, sticky="nsew",
                                       padx=(0, 8))

        self.frame_chart_category = self._chart_panel(
            charts, "Pengeluaran per Kategori"
        )
        self.frame_chart_category.grid(row=0, column=1, sticky="nsew")

        # Redraw grafik saat lebar panel berubah (jendela di-resize)
        self._chart_after: dict[str, str] = {}
        self._chart_width: dict[str, int] = {}
        for name, panel_widget in (("monthly", self.frame_chart_monthly),
                                   ("category", self.frame_chart_category)):
            panel_widget.bind(
                "<Configure>",
                lambda e, n=name: self._on_chart_resize(e, n),
                add="+",
            )

        # Baris bawah: tabel transaksi terbaru (3/4) + ringkasan (1/4)
        bottom = ctk.CTkFrame(self, fg_color="transparent", height=0)
        bottom.pack(fill="both", expand=True, padx=LAYOUT["pad_outer"],
                    pady=(6, 18))
        bottom.grid_columnconfigure(0, weight=3)
        bottom.grid_columnconfigure(1, weight=1)
        bottom.grid_rowconfigure(0, weight=1)

        table_card = panel(bottom)
        table_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        ctk.CTkLabel(
            table_card, text="Transaksi Terbaru",
            font=FONTS["h3"], text_color=COLORS["text"],
        ).pack(anchor="w", padx=16, pady=(12, 8))

        self.table = DataTable(
            table_card,
            columns=[
                {"id": "code", "title": "Kode", "width": 150},
                {"id": "date", "title": "Tanggal", "width": 95,
                 "anchor": "center"},
                {"id": "type", "title": "Jenis", "width": 100,
                 "anchor": "center"},
                {"id": "category", "title": "Kategori", "width": 170},
                {"id": "desc", "title": "Keterangan", "width": 260},
                {"id": "amount", "title": "Nominal", "width": 140,
                 "anchor": "e"},
                {"id": "status", "title": "Status", "width": 90,
                 "anchor": "center"},
            ],
            height=5,
            empty_text="Belum ada transaksi. Mulai catat pemasukan pertama.",
        )
        self.table.pack(fill="both", expand=True, padx=14, pady=(0, 14))

        # Kartu ringkasan saldo (kolom kanan 1/4)
        side = panel(bottom)
        side.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        ctk.CTkLabel(
            side, text="Ringkasan Saldo Kas",
            font=FONTS["h3"], text_color=COLORS["text"],
        ).pack(anchor="w", padx=16, pady=(12, 10))

        self._summary_rows: dict[str, tuple] = {}
        for key, color in (
            ("starting", COLORS["text"]),
            ("income", COLORS["secondary"]),
            ("expense", COLORS["danger"]),
            ("balance", COLORS["primary"]),
        ):
            line = ctk.CTkFrame(side, fg_color="transparent", height=0)
            line.pack(fill="x", padx=16, pady=5)
            label = ctk.CTkLabel(
                line, text=self._summary_label(key),
                font=FONTS["small"], text_color=COLORS["text_muted"],
                anchor="w",
            )
            label.pack(side="left")
            value = ctk.CTkLabel(
                line, text="Rp 0",
                font=FONTS["body_bold"], text_color=color, anchor="e",
            )
            value.pack(side="right")
            self._summary_rows[key] = (label, value)

        # Simpan data grafik
        self._monthly: list[dict] = []
        self._expense_cats: list[dict] = []

    @staticmethod
    def _summary_label(key: str) -> str:
        return {
            "starting": "Saldo Awal",
            "income": "Total Pemasukan",
            "expense": "Total Pengeluaran",
            "balance": "Saldo Kas Akhir",
        }[key]

    def _chart_panel(self, parent, title: str) -> ctk.CTkFrame:
        """Panel grafik berkartu dengan tinggi tetap agar tata letak stabil."""
        card = panel(parent, height=CHART_HEIGHT)
        card.pack_propagate(False)
        title_label = ctk.CTkLabel(
            card, text=title,
            font=FONTS["h3"], text_color=COLORS["text"],
        )
        title_label.pack(anchor="w", padx=16, pady=(12, 4))
        self._chart_title_labels[card] = title_label
        return card

    def _on_chart_resize(self, event, name: str) -> None:
        """Redraw grafik bila lebar panel berubah >20px (debounced)."""
        w = event.widget.winfo_width()
        last = self._chart_width.get(name, 0)
        if abs(w - last) < 20 or w < 50:
            return
        self._chart_width[name] = w
        if self._chart_after.get(name):
            try:
                event.widget.after_cancel(self._chart_after[name])
            except Exception:
                pass
        self._chart_after[name] = event.widget.after(
            250,
            self._draw_category_chart if name == "category"
            else self._draw_monthly_chart,
        )

    # ------------------------------------------------------------------ #
    # Data
    # ------------------------------------------------------------------ #

    def refresh(self) -> None:
        try:
            data = dashboard_service.get_dashboard_data(
                self.session, *self._range
            )
        except Exception:
            logger.exception("Gagal memuat data dashboard")
            from components.notification import show_toast

            show_toast(self, "Gagal memuat data dashboard", "error")
            return

        summary = data["summary"]
        self._summary = summary
        self.card_balance.set(format_rupiah(summary.balance))
        self.card_income.set(format_rupiah(summary.total_income))
        self.card_expense.set(format_rupiah(summary.total_expense))
        self.card_count.set(str(summary.transaction_count))

        self._update_summary_card(summary)

        self._monthly = data["monthly"]
        self._expense_cats = data["expense_by_category"]
        self._draw_charts()

        rows = []
        for t in data["recent"]:
            jenis = "Pemasukan" if t["type"] == "INCOME" else "Pengeluaran"
            status = "Aktif" if t["status"] == "ACTIVE" else "Dibatalkan"
            desc = t["description"] or t["source_or_recipient"] or ""
            rows.append((
                t["code"], format_date(t["date"]), jenis,
                t["category"], desc, format_rupiah(t["amount"]), status,
            ))
        self.table.set_rows(rows, item_ids=[t["id"] for t in data["recent"]])

    def _update_summary_card(self, summary) -> None:
        values = {
            "starting": format_rupiah(summary.starting_balance),
            "income": format_rupiah(summary.total_income),
            "expense": format_rupiah(summary.total_expense),
            "balance": format_rupiah(summary.balance),
        }
        for key, (_label, value) in self._summary_rows.items():
            value.configure(text=values[key])

    def _apply_filter(self) -> None:
        from utils.date_format import parse_date

        start = parse_date(self.entry_start.get())
        end = parse_date(self.entry_end.get())

        if self.entry_start.get().strip() and start is None:
            from components.notification import show_toast

            show_toast(self, "Tanggal awal tidak valid (dd/mm/yyyy)", "error")
            return
        if self.entry_end.get().strip() and end is None:
            from components.notification import show_toast

            show_toast(self, "Tanggal akhir tidak valid (dd/mm/yyyy)", "error")
            return
        if start and end and start > end:
            from components.notification import show_toast

            show_toast(self, "Tanggal awal melebihi tanggal akhir", "error")
            return

        self._range = (start, end)
        self.refresh()

    def _reset_filter(self) -> None:
        self.entry_start.delete(0, "end")
        self.entry_end.delete(0, "end")
        self._range = (None, None)
        self.refresh()

    # ------------------------------------------------------------------ #
    # Grafik (Matplotlib)
    # ------------------------------------------------------------------ #

    def _draw_charts(self) -> None:
        self._draw_monthly_chart()
        self._draw_category_chart()

    def _clear_panel(self, panel_widget) -> None:
        title_label = self._chart_title_labels[panel_widget]
        for w in panel_widget.winfo_children():
            if w is not title_label:
                w.destroy()

    def _draw_monthly_chart(self) -> None:
        self._clear_panel(self.frame_chart_monthly)
        try:
            from matplotlib.backends.backend_tkagg import (
                FigureCanvasTkAgg,
            )
            import matplotlib.pyplot as plt

            # Lebar figure mengikuti lebar panel (responsif resize)
            panel_w = self.frame_chart_monthly.winfo_width()
            fig_w = max(4.2, (panel_w - 26) / 100)
            fig, ax = plt.subplots(figsize=(fig_w, 1.55), dpi=100)
            labels = [
                format_month_id(m["year"], m["month"]).split()[0][:3]
                for m in self._monthly
            ]
            incomes = [m["income"] / 1_000_000 for m in self._monthly]
            expenses = [m["expense"] / 1_000_000 for m in self._monthly]

            x = range(len(labels))
            width = 0.38
            ax.bar([i - width / 2 for i in x], incomes, width,
                   label="Pemasukan", color=C_INCOME)
            ax.bar([i + width / 2 for i in x], expenses, width,
                   label="Pengeluaran", color=C_EXPENSE)

            ax.set_xticks(list(x))
            ax.set_xticklabels(labels, fontsize=8, color=C_TEXT)
            ax.tick_params(axis="y", labelsize=8, colors=C_TEXT)
            ax.set_ylabel("Rp juta", fontsize=8, color=C_TEXT)
            ax.legend(fontsize=8, frameon=False, loc="upper left", ncol=2)
            ax.spines[["top", "right"]].set_visible(False)
            ax.spines[["left", "bottom"]].set_color(C_GRID)
            ax.grid(axis="y", color=C_GRID, linewidth=0.6, alpha=0.7)
            ax.set_axisbelow(True)
            fig.tight_layout(pad=0.6)

            canvas = FigureCanvasTkAgg(fig, self.frame_chart_monthly)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True,
                                        padx=10, pady=(0, 8))
            plt.close(fig)
        except Exception:
            logger.exception("Gagal menggambar grafik bulanan")
            ctk.CTkLabel(
                self.frame_chart_monthly,
                text="Grafik tidak tersedia (lihat log).",
                text_color=COLORS["text_faint"],
            ).pack(pady=20)

    def _draw_category_chart(self) -> None:
        self._clear_panel(self.frame_chart_category)
        try:
            from matplotlib.backends.backend_tkagg import (
                FigureCanvasTkAgg,
            )
            import matplotlib.pyplot as plt

            if not self._expense_cats:
                ctk.CTkLabel(
                    self.frame_chart_category,
                    text="Belum ada data pengeluaran.",
                    text_color=COLORS["text_faint"],
                ).pack(pady=30)
                return

            data = self._expense_cats[:6]
            labels = [d["name"] for d in data]
            sizes = [d["total"] for d in data]

            panel_w = self.frame_chart_category.winfo_width()
            fig_w = max(3.2, (panel_w - 26) / 100)
            # sumbu dipasang manual: pie di kiri, legenda di kanan agar
            # tidak terpotong tepi figure (tinggi panel terbatas)
            fig = plt.figure(figsize=(fig_w, 1.55), dpi=100)
            ax = fig.add_axes([0.02, 0.06, 0.40, 0.88])
            colors = [COLORS["primary"], COLORS["secondary"],
                      COLORS["accent"], COLORS["text_muted"],
                      COLORS["danger"], "#334155"]
            wedges, _texts, _autotexts = ax.pie(
                sizes, labels=None, autopct=lambda p: f"{p:.0f}%",
                colors=colors[:len(data)], startangle=90,
                textprops={"fontsize": 7, "color": COLORS["white"]},
                wedgeprops={"linewidth": 1.5, "edgecolor": COLORS["card"]},
            )
            ax.set_aspect("equal")
            ax.legend(
                wedges, labels, loc="center left",
                bbox_to_anchor=(1.05, 0.5), fontsize=7,
                frameon=False,
            )

            canvas = FigureCanvasTkAgg(fig, self.frame_chart_category)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True,
                                        padx=10, pady=(0, 8))
            plt.close(fig)
        except Exception:
            logger.exception("Gagal menggambar grafik kategori")
            ctk.CTkLabel(
                self.frame_chart_category,
                text="Grafik tidak tersedia (lihat log).",
                text_color=COLORS["text_faint"],
            ).pack(pady=20)
