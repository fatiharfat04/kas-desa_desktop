"""
components/topbar.py — Bar atas mengikuti acuan `python_app/ui/topbar.py`:

    tinggi 58px · judul halaman di kiri · tanggal di kanan.
"""

from __future__ import annotations

import customtkinter as ctk

from theme import COLORS, FONTS, LAYOUT
from utils.date_format import format_date_id, today


class Topbar(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(
            parent,
            height=LAYOUT["topbar_height"],
            corner_radius=0,
            fg_color=COLORS["card"],
            **kwargs,
        )
        self.pack_propagate(False)

        # Garis pemisah bawah (border-bottom ala acuan)
        ctk.CTkFrame(
            self, height=1, fg_color=COLORS["border"]
        ).pack(side="bottom", fill="x")

        self.title_label = ctk.CTkLabel(
            self,
            text="Dashboard",
            font=FONTS["h1"],
            text_color=COLORS["text"],
        )
        self.title_label.pack(side="left", padx=(20, 0), pady=8)

        right = ctk.CTkFrame(self, fg_color="transparent", height=0)
        right.pack(side="right", padx=20, pady=8)

        ctk.CTkLabel(
            right,
            text=f"Tanggal: {format_date_id(today())}",
            font=FONTS["small"],
            text_color=COLORS["text_muted"],
        ).pack(side="left", padx=(0, 14))

    def set_title(self, title: str) -> None:
        self.title_label.configure(text=title)
