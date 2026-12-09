"""
components/topbar.py — Bar atas mengikuti acuan `python_app/ui/topbar.py`:

    tinggi 58px · judul halaman di kiri · di kanan: tanggal, lalu kotak
    profil berbingkai (avatar inisial + nama · peran + panah) yang
    membuka menu akun.
"""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from theme import COLORS, FONTS, LAYOUT
from utils.date_format import format_date_id, today


class Topbar(ctk.CTkFrame):
    def __init__(
        self,
        parent,
        session,
        on_change_password: Callable[[], None],
        on_logout: Callable[[], None] | None = None,
        **kwargs,
    ):
        super().__init__(
            parent,
            height=LAYOUT["topbar_height"],
            corner_radius=0,
            fg_color=COLORS["card"],
            **kwargs,
        )
        self.pack_propagate(False)
        self.session = session
        self.on_change_password = on_change_password
        self.on_logout = on_logout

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

        self._profile = self._build_profile(right)

        self._menu: ctk.CTkFrame | None = None

    # ------------------------------------------------------------------ #
    # Kotak profil
    # ------------------------------------------------------------------ #

    def _build_profile(self, parent) -> ctk.CTkFrame:
        box = ctk.CTkFrame(
            parent,
            fg_color=COLORS["background"],
            border_width=1,
            border_color=COLORS["border"],
            corner_radius=LAYOUT["control_radius"],
            height=0,
        )
        box.pack(side="left")

        initial = (self.session.full_name or self.session.username or "?")
        initial = initial.strip()[:1].upper() or "?"

        ctk.CTkLabel(
            box,
            text=initial,
            width=24,
            height=24,
            corner_radius=12,
            fg_color=COLORS["primary"],
            text_color=COLORS["white"],
            font=FONTS["small_bold"],
        ).pack(side="left", padx=(6, 8), pady=5)

        ctk.CTkLabel(
            box,
            text=f"{self.session.full_name} · {self.session.role_name}",
            font=FONTS["small_bold"],
            text_color=COLORS["primary"],
        ).pack(side="left", padx=(0, 4), pady=5)

        ctk.CTkLabel(
            box,
            text="▾",
            font=FONTS["tiny"],
            text_color=COLORS["text_muted"],
        ).pack(side="left", padx=(0, 8), pady=5)

        # Seluruh kotak (termasuk kanvas internal CustomTkinter) bisa diklik
        self._bind_click(box, lambda _e: self._toggle_menu())
        return box

    @staticmethod
    def _bind_click(widget, handler) -> None:
        """Rekursif: CTkLabel/CTkFrame punya kanvas internal yang menerima klik."""
        try:
            widget.bind("<Button-1>", handler, add="+")
        except Exception:
            return
        for child in widget.winfo_children():
            Topbar._bind_click(child, handler)

    # ------------------------------------------------------------------ #

    def set_title(self, title: str) -> None:
        self.title_label.configure(text=title)

    def _toggle_menu(self) -> None:
        if self._menu is not None:
            self._close_menu()
            return

        menu = ctk.CTkFrame(
            self,
            fg_color=COLORS["card"],
            corner_radius=LAYOUT["card_radius"],
            border_width=1,
            border_color=COLORS["border"],
            width=190,
            height=0,
        )
        menu.place(relx=1.0, rely=1.0, anchor="se", x=-20, y=2)

        ctk.CTkButton(
            menu,
            text="  Ganti Password",
            width=176,
            height=34,
            corner_radius=LAYOUT["control_radius"],
            fg_color="transparent",
            text_color=COLORS["text"],
            hover_color=COLORS["table_header"],
            anchor="w",
            font=FONTS["body"],
            command=self._on_change_password,
        ).pack(fill="x", padx=6, pady=(6, 2))

        if self.on_logout is not None:
            ctk.CTkButton(
                menu,
                text="  Logout",
                width=176,
                height=34,
                corner_radius=LAYOUT["control_radius"],
                fg_color="transparent",
                text_color=COLORS["danger"],
                hover_color=COLORS["danger_soft"],
                anchor="w",
                font=FONTS["body_bold"],
                command=self._on_logout,
            ).pack(fill="x", padx=6, pady=(0, 6))

        self._menu = menu
        self.after(80, self._bind_outside)

    def _bind_outside(self) -> None:
        if self._menu is None:
            return
        try:
            self._menu.bind(
                "<Button-1>",
                lambda _e: self._close_menu(),
                add="+",
            )
        except Exception:
            pass

    def _close_menu(self) -> None:
        if self._menu is not None:
            self._menu.destroy()
            self._menu = None

    def _on_change_password(self) -> None:
        self._close_menu()
        self.on_change_password()

    def _on_logout(self) -> None:
        self._close_menu()
        if self.on_logout is not None:
            self.on_logout()
