"""
components/sidebar.py — Sidebar navigasi kini 230px mengikuti acuan
`contoh-aplikasi/python_app/ui/sidebar.py`:

    brand (lambang desa + judul + subtitle) → pembatas → menu berikon
    → pembatas → logout transparan merah.

Menu disesuaikan per role; item tersembunyi bukan satu-satunya
pengaman — service layer tetap mengecek permission.
"""

from __future__ import annotations

import datetime as dt
from typing import Callable

import customtkinter as ctk

from core import permissions as perms
from theme import COLORS, FONTS, LAYOUT, create_emblem_image

# (key, label, ikon, permission atau None)
MENU_ITEMS = [
    ("dashboard", "Dashboard", "⊞", perms.PERM_DASHBOARD_VIEW),
    ("income", "Pemasukan", "↙", perms.PERM_TRANSACTION_VIEW),
    ("expense", "Pengeluaran", "↗", perms.PERM_TRANSACTION_VIEW),
    ("category", "Kategori", "▤", perms.PERM_CATEGORY_VIEW),
    ("balance", "Saldo Kas", "⚖", perms.PERM_BALANCE_VIEW),
    ("report", "Laporan", "📄", perms.PERM_REPORT_VIEW),
    ("user", "Pengguna", "👥", perms.PERM_USER_MANAGE),
    ("audit", "Audit Log", "🧾", perms.PERM_AUDIT_VIEW),
    ("backup", "Backup & Restore", "💾", perms.PERM_BACKUP_MANAGE),
    ("settings", "Pengaturan", "⚙", perms.PERM_SETTINGS_MANAGE),
]

LOGOUT_ICON = "⏻"

# Menu yang dinonaktifkan sementara selama gerbang onboarding aktif
# (data desa + saldo awal belum lengkap). Klik tetap bisa menerima notif
# peringatan — lihat Sidebar._navigate / on_gated.
GATED_MENU_KEYS = ("income", "expense")


class Sidebar(ctk.CTkFrame):
    def __init__(
        self,
        parent,
        session,
        on_navigate: Callable[[str], None],
        on_logout: Callable[[], None],
        subtitle: str | None = None,
        on_gated: Callable[[str], None] | None = None,
        **kwargs,
    ):
        super().__init__(
            parent,
            width=LAYOUT["sidebar_width"],
            corner_radius=0,
            fg_color=COLORS["primary"],
            **kwargs,
        )
        self.pack_propagate(False)
        self.session = session
        self.on_navigate = on_navigate
        self.on_logout = on_logout
        self.on_gated = on_gated
        self._buttons: dict[str, ctk.CTkButton] = {}
        self._active_key: str | None = None
        self._gated = False
        self._subtitle = subtitle or self._default_subtitle()
        self._build()

    # ------------------------------------------------------------------ #
    # Brand
    # ------------------------------------------------------------------ #

    def _default_subtitle(self) -> str:
        """'Desa X · TA 2026' — jatuh ke teks generik bila belum diatur."""
        try:
            from services import settings_service

            name = settings_service.get_settings(self.session).village_name
        except Exception:
            name = ""
        year = dt.date.today().year
        return f"{name} · TA {year}" if name else "Keuangan Desa"

    def _build_brand(self) -> None:
        brand = ctk.CTkFrame(self, fg_color="transparent", height=0)
        brand.pack(fill="x", padx=16, pady=(16, 12))

        ctk.CTkLabel(
            brand,
            image=create_emblem_image((40, 40)),
            text="",
            width=40,
            height=40,
        ).pack(side="left", padx=(0, 10))

        text_box = ctk.CTkFrame(brand, fg_color="transparent", height=0)
        text_box.pack(side="left", fill="x")

        ctk.CTkLabel(
            text_box,
            text="KAS DESA",
            font=FONTS["h2"],
            text_color=COLORS["white"],
            anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(
            text_box,
            text=self._subtitle,
            font=FONTS["tiny"],
            text_color=COLORS["primary_soft_text"],
            anchor="w",
        ).pack(anchor="w")

        # Pembatas di bawah brand
        ctk.CTkFrame(
            self, height=1, fg_color=COLORS["primary_active"]
        ).pack(fill="x", padx=16, pady=(0, 10))

    # ------------------------------------------------------------------ #
    # Menu
    # ------------------------------------------------------------------ #

    def _build_menu(self) -> None:
        menu = ctk.CTkFrame(self, fg_color="transparent", height=0)
        menu.pack(fill="both", expand=True, padx=12)

        for key, label, icon, permission in MENU_ITEMS:
            if permission and not perms.has_permission(self.session, permission):
                continue  # sembunyikan menu (kenyamanan)
            btn = ctk.CTkButton(
                menu,
                text=f"  {icon}   {label}",
                anchor="w",
                height=LAYOUT["menu_item_height"],
                corner_radius=LAYOUT["control_radius"],
                fg_color="transparent",
                hover_color=COLORS["primary_hover"],
                text_color="#E2E8F0",
                font=FONTS["body"],
                command=lambda k=key: self._navigate(k),
            )
            btn.pack(fill="x", pady=1)
            self._buttons[key] = btn

    def _build_logout(self) -> None:
        ctk.CTkFrame(
            self, height=1, fg_color=COLORS["primary_active"]
        ).pack(fill="x", padx=16, pady=(8, 8))

        ctk.CTkButton(
            self,
            text=f"  {LOGOUT_ICON}   Logout",
            anchor="w",
            height=LAYOUT["menu_item_height"],
            corner_radius=LAYOUT["control_radius"],
            fg_color="transparent",
            hover_color=COLORS["danger"],
            text_color=COLORS["danger_text"],
            font=FONTS["body_bold"],
            command=self.on_logout,
        ).pack(fill="x", padx=12, pady=(0, 14))

    def _build(self) -> None:
        self._build_brand()
        self._build_menu()
        self._build_logout()
        self.set_active("dashboard")

    # ------------------------------------------------------------------ #

    def _navigate(self, key: str) -> None:
        # Gerbang onboarding: Pemasukan & Pengeluaran nonaktif sampai
        # data desa + saldo awal lengkap → notif peringatan + ke Pengaturan.
        if self._gated and key in GATED_MENU_KEYS:
            if self.on_gated is not None:
                self.on_gated(key)
            else:  # fallback tanpa callback (mis. pemakaian mandiri)
                self.set_active("settings")
                self.on_navigate("settings")
            return
        self.set_active(key)
        self.on_navigate(key)

    def set_gated(self, gated: bool) -> None:
        """Redupkan menu Pemasukan & Pengeluaran selama onboarding."""
        gated = bool(gated)
        if gated == self._gated:
            return
        self._gated = gated
        self._style_buttons()

    @property
    def gated(self) -> bool:
        return self._gated

    def _style_buttons(self) -> None:
        """Warna menu: aktif (hijau tua), gerbang (redup), sisanya normal."""
        for k, btn in self._buttons.items():
            if self._gated and k in GATED_MENU_KEYS:
                btn.configure(
                    fg_color="transparent",
                    text_color=COLORS["text_muted"],
                    font=FONTS["body"],
                )
            elif k == self._active_key:
                btn.configure(
                    fg_color=COLORS["primary_active"],
                    text_color=COLORS["white"],
                    font=FONTS["body_bold"],
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color="#E2E8F0",
                    font=FONTS["body"],
                )

    def set_active(self, key: str) -> None:
        """Tandai menu aktif (bg hijau tua + teks putih tebal)."""
        self._active_key = key
        self._style_buttons()
