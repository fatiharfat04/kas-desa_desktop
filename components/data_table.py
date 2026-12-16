"""
components/data_table.py — Tabel data reusable berbasis ttk.Treeview.

Fitur: header, zebra rows, empty state, selection, callback double-click,
format kolom opsional (rupiah/tanggal), pagination opsional.
"""

from __future__ import annotations

from tkinter import font as tkfont
from tkinter import ttk
from typing import Callable, Sequence

import customtkinter as ctk

from theme import COLORS, FONTS, LAYOUT


class DataTable(ctk.CTkFrame):
    def __init__(
        self,
        parent,
        columns: Sequence[dict],
        *,
        on_select: Callable | None = None,
        on_double_click: Callable | None = None,
        empty_text: str = "Belum ada data",
        height: int = 12,
        auto_size_columns: bool = False,
        **kwargs,
    ):
        """columns: list of dict {id, title, width, anchor}"""
        super().__init__(parent, fg_color="transparent", **kwargs)

        self.columns = list(columns)
        self.on_select = on_select
        self.on_double_click = on_double_click
        self.empty_text = empty_text
        self._rows: list = []
        self._auto_size_columns = auto_size_columns

        # Responsif: jumlah baris tabel menyesuaikan tinggi ruang tersedia
        self._fit_rows = height
        self._fit_after: str | None = None
        self._base_height = height

        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure(
            "KasDesa.Treeview",
            background=COLORS["card"],
            foreground=COLORS["text"],
            fieldbackground=COLORS["card"],
            rowheight=LAYOUT["table_row_height"],
            font=FONTS["body"],
            borderwidth=0,
        )
        # Header tabel terang (abu muda) — mengikuti acuan contoh-aplikasi
        style.configure(
            "KasDesa.Treeview.Heading",
            background=COLORS["table_header"],
            foreground=COLORS["table_header_text"],
            font=FONTS["tiny_bold"],
            relief="flat",
            padding=(8, 6),
        )
        style.map(
            "KasDesa.Treeview",
            background=[("selected", COLORS["table_selected"])],
            foreground=[("selected", COLORS["primary"])],
        )

        self.tree = ttk.Treeview(
            self, columns=[c["id"] for c in self.columns],
            show="headings", style="KasDesa.Treeview", height=height,
        )

        for col in self.columns:
            self.tree.heading(col["id"], text=col["title"])
            self.tree.column(
                col["id"],
                width=col.get("width", 120),
                anchor=col.get("anchor", "w"),
                stretch=col.get("stretch", True),
            )

        vsb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)

        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self._horizontal_scrollbar = None
        if auto_size_columns:
            self._horizontal_scrollbar = ttk.Scrollbar(
                self, orient="horizontal", command=self.tree.xview
            )
            self.tree.configure(xscrollcommand=self._horizontal_scrollbar.set)
            self._horizontal_scrollbar.pack(side="bottom", fill="x")

        if on_select:
            self.tree.bind("<<TreeviewSelect>>", self._handle_select)
        if on_double_click:
            self.tree.bind("<Double-1>", self._handle_double)

        self._empty_label = ctk.CTkLabel(
            self, text=empty_text, text_color=COLORS["text_faint"],
            font=FONTS["body"],
        )

        # Sesuaikan tinggi tabel dengan ruang yang tersedia (debounced)
        self.bind("<Configure>", self._schedule_fit, add="+")

    # ------------------------------------------------------------------ #
    # Responsif
    # ------------------------------------------------------------------ #

    def _schedule_fit(self, _event=None) -> None:
        if self._fit_after is not None:
            return
        self._fit_after = self.after(120, self._fit_height)

    def _fit_height(self) -> None:
        self._fit_after = None
        try:
            avail = self.winfo_height()
        except Exception:
            return
        if avail < 80:  # belum terpakai / terlalu kecil
            return
        # 28px per baris (rowheight) + 28px header tabel + 16px padding
        # dalam + 6px margin aman. Rumus harus MEMPERHATIKAN header —
        # kalau tidak, permintaan tinggi tabel melebihi ruang yang ada dan
        # widget lain (pagination) terkompres.
        rh = LAYOUT["table_row_height"]
        rows = max(3, min(60, (avail - 16 - 28 - 6) // rh))
        if rows != self._fit_rows:
            self._fit_rows = rows
            self.tree.configure(height=rows)

    # ------------------------------------------------------------------ #

    def set_rows(self, rows: Sequence[Sequence], item_ids: Sequence | None = None) -> None:
        """Isi tabel. rows = list of tuple sesuai urutan columns.

        item_ids: id logis per baris (default: index).
        """
        self.tree.delete(*self.tree.get_children())
        self._rows = list(rows)
        self._item_ids = list(item_ids) if item_ids else list(range(len(rows)))
        if self._auto_size_columns:
            self._fit_column_widths(self._rows)

        for idx, row in enumerate(rows):
            self.tree.insert(
                "", "end", iid=str(idx), values=list(row),
                tags=("odd" if idx % 2 else "even",),
            )

        self.tree.tag_configure("odd", background=COLORS["table_stripe"])
        self.tree.tag_configure("even", background=COLORS["card"])

        # Empty state
        if not rows:
            self._empty_label.place(relx=0.5, rely=0.5, anchor="center")
        else:
            self._empty_label.place_forget()

    def _fit_column_widths(self, rows: Sequence[Sequence]) -> None:
        style = ttk.Style(self)
        body_font = tkfont.Font(
            self, font=style.lookup("KasDesa.Treeview", "font")
        )
        heading_font = tkfont.Font(
            self, font=style.lookup("KasDesa.Treeview.Heading", "font")
        )
        for index, column in enumerate(self.columns):
            title_width = heading_font.measure(str(column["title"]))
            value_width = max(
                (
                    body_font.measure(str(row[index]))
                    for row in rows
                    if index < len(row)
                ),
                default=0,
            )
            self.tree.column(
                column["id"],
                width=max(72, title_width, value_width) + 24,
                stretch=False,
            )

    def selected_index(self) -> int | None:
        sel = self.tree.selection()
        if not sel:
            return None
        return int(sel[0])

    def selected_item_id(self):
        idx = self.selected_index()
        if idx is None or idx >= len(self._item_ids):
            return None
        return self._item_ids[idx]

    def clear(self) -> None:
        self.set_rows([])

    def row_count(self) -> int:
        return len(self._rows)

    # ------------------------------------------------------------------ #

    def _handle_select(self, _event=None) -> None:
        if self.on_select:
            self.on_select(self.selected_item_id())

    def _handle_double(self, _event=None) -> None:
        if self.on_double_click:
            self.on_double_click(self.selected_item_id())
