"""
components/stat_card.py — Kartu ringkasan (saldo, pemasukan, dst.).

Mengikuti acuan `python_app/ui/dashboard_view.py`:
    label (huruf kecil, abu) → nilai besar BERWARNA → catatan kecil.
Selalu menampilkan LABEL TEKS (bukan warna saja) sesuai pedoman UI.
"""

from __future__ import annotations

import customtkinter as ctk

from theme import COLORS, FONTS, LAYOUT


class StatCard(ctk.CTkFrame):
    def __init__(
        self,
        parent,
        label: str,
        value: str = "Rp 0",
        accent: str = COLORS["primary"],
        subtitle: str = "",
        value_color: str | None = None,
        icon: str = "",
        icon_bg: str | None = None,
        icon_color: str | None = None,
        **kwargs,
    ):
        super().__init__(
            parent,
            corner_radius=LAYOUT["card_radius"],
            fg_color=COLORS["card"],
            border_width=1,
            border_color=COLORS["border"],
            **kwargs,
        )

        # Strip warna aksen di kiri (ditemani teks, bukan satu-satunya pembeda)
        # height=0: frame kosong jangan meminta tinggi default 200px milik
        # CTkFrame (membuat kartu menggembung); fill="y" tetap meregangkannya.
        strip = ctk.CTkFrame(self, width=5, height=0, corner_radius=3,
                             fg_color=accent)
        strip.pack(side="left", fill="y", padx=(10, 8), pady=10)

        body = ctk.CTkFrame(self, fg_color="transparent", height=0)
        body.pack(side="left", fill="both", expand=True, padx=(0, 12), pady=10)

        # Baris atas: label kiri + lencana ikon kanan (ala acuan)
        top = ctk.CTkFrame(body, fg_color="transparent", height=0)
        top.pack(fill="x")

        self.label_widget = ctk.CTkLabel(
            top, text=label,
            font=FONTS["small_bold"],
            text_color=COLORS["text_muted"], anchor="w",
        )
        self.label_widget.pack(side="left")

        if icon:
            badge = ctk.CTkFrame(
                top,
                width=28,
                height=28,
                corner_radius=LAYOUT["control_radius"],
                fg_color=icon_bg or COLORS["primary_soft"],
            )
            badge.pack(side="right")
            badge.pack_propagate(False)
            ctk.CTkLabel(
                badge, text=icon,
                font=FONTS["body_bold"],
                text_color=icon_color or accent,
            ).pack(expand=True)

        self.value_widget = ctk.CTkLabel(
            body, text=value,
            font=FONTS["kpi_value"],
            text_color=value_color or COLORS["text"], anchor="w",
        )
        self.value_widget.pack(fill="x", pady=(4, 0))

        self.subtitle_widget = ctk.CTkLabel(
            body, text=subtitle,
            font=FONTS["small"],
            text_color=COLORS["text_muted"], anchor="w",
        )
        if subtitle:
            self.subtitle_widget.pack(fill="x", pady=(2, 0))

    def set(self, value: str, subtitle: str | None = None) -> None:
        self.value_widget.configure(text=value)
        if subtitle is not None:
            self.subtitle_widget.configure(text=subtitle)
