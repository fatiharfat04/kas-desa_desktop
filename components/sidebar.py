"""
components/sidebar.py — Sidebar navigasi kini 230px mengikuti acuan
`contoh-aplikasi/python_app/ui/sidebar.py`:

    brand (lambang desa + judul + subtitle) → pembatas → menu berikon
    → pembatas → profil akun dengan menu tindakan.

Menu disesuaikan per role; item tersembunyi bukan satu-satunya
pengaman — service layer tetap mengecek permission.
"""

from __future__ import annotations

import datetime as dt
import math
import time
import tkinter as tk
from typing import Callable

import customtkinter as ctk

from core import permissions as perms
from services import settings_service
from theme import COLORS, FONTS, LAYOUT
from utils.logo import render_logo

# (key, label, ikon, permission atau None)
MENU_ITEMS = [
    ("dashboard", "Dashboard", "⊞", perms.PERM_DASHBOARD_VIEW),
    # Pemasukan & Pengeluaran digabung dalam satu halaman Transaksi —
    # tipe dipilih di dalam form tambah, bukan lewat menu terpisah.
    ("transaction", "Transaksi", "⇄", perms.PERM_TRANSACTION_VIEW),
    ("category", "Kategori", "▤", perms.PERM_CATEGORY_VIEW),
    ("balance", "Saldo Kas", "⚖", perms.PERM_BALANCE_VIEW),
    ("report", "Laporan", "📄", perms.PERM_REPORT_VIEW),
    ("user", "Pengguna", "👥", perms.PERM_USER_MANAGE),
    ("audit", "Audit Log", "🧾", perms.PERM_AUDIT_VIEW),
    ("backup", "Backup & Restore", "💾", perms.PERM_BACKUP_MANAGE),
    ("settings", "Pengaturan", "⚙", perms.PERM_SETTINGS_MANAGE),
]

# Menu yang dinonaktifkan sementara selama gerbang onboarding aktif
# (data desa + saldo awal belum lengkap). Klik tetap bisa menerima notif
# peringatan — lihat Sidebar._navigate / on_gated.
GATED_MENU_KEYS = ("transaction",)


class Sidebar(ctk.CTkFrame):
    def __init__(
        self,
        parent,
        session,
        on_navigate: Callable[[str], None],
        on_logout: Callable[[], None],
        on_change_password: Callable[[], None],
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
        self.on_change_password = on_change_password
        self.on_gated = on_gated
        self._buttons: dict[str, ctk.CTkButton] = {}
        self._active_key: str | None = None
        self._gated = False
        self._menu: ctk.CTkFrame | None = None
        self._outside_click_bind_id: str | None = None
        self._outside_click_bind_after_id: str | None = None
        self._escape_bind_id: str | None = None
        self._menu_x = 0
        self._menu_open_y = 0
        self._menu_y = 0
        self._menu_state = "closed"
        self._menu_animation_id: str | None = None
        self._menu_close_callback: Callable[[], None] | None = None
        self._arrow_angle = math.pi
        self._subtitle = subtitle
        self._build()

    # ------------------------------------------------------------------ #
    # Brand
    # ------------------------------------------------------------------ #

    def _default_subtitle(self) -> str:
        """'Desa X · TA 2026' — jatuh ke teks generik bila belum diatur."""
        try:
            name = settings_service.get_settings(self.session).village_name
        except Exception:
            name = ""
        year = dt.date.today().year
        return f"{name} · TA {year}" if name else "Keuangan Desa"

    def _build_brand(self) -> None:
        brand = ctk.CTkFrame(self, fg_color="transparent", height=0)
        brand.pack(fill="x", padx=16, pady=(16, 12))

        self.emblem = ctk.CTkLabel(brand, text="", width=40, height=40)

        text_box = ctk.CTkFrame(brand, fg_color="transparent", height=0)
        text_box.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(
            text_box,
            text="KAS DESA",
            font=FONTS["h2"],
            text_color=COLORS["white"],
            anchor="w",
        ).pack(anchor="w")
        self.subtitle_label = ctk.CTkLabel(
            text_box,
            text="",
            font=FONTS["tiny"],
            text_color=COLORS["primary_soft_text"],
            anchor="w", justify="left",
        )
        self.subtitle_label.pack(anchor="w")
        self.refresh_brand()

        # Pembatas di bawah brand
        ctk.CTkFrame(
            self, height=1, fg_color=COLORS["primary_active"]
        ).pack(fill="x", padx=16, pady=(0, 10))

    def refresh_brand(self) -> None:
        logo, source, warning = settings_service.get_logo(self.session)
        self.emblem.pack_forget()
        if logo.sidebar:
            self.emblem.configure(image=ctk.CTkImage(
                render_logo(source, logo, 100), size=(40, 40)))
            self.emblem.pack(side="left", before=self.subtitle_label.master, padx=(0, 10))
        self.subtitle_label.configure(text=self._subtitle or self._default_subtitle(),
                                      wraplength=144 if logo.sidebar else 194)
        if warning:
            from components.notification import show_toast
            show_toast(self.winfo_toplevel(), warning, "warning")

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

    def _build_account(self) -> None:
        initial = (self.session.full_name or self.session.username or "?")
        initial = initial.strip()[:1].upper() or "?"
        self._account_trigger = ctk.CTkFrame(
            self,
            fg_color=COLORS["primary_active"],
            height=LAYOUT["menu_item_height"],
            corner_radius=LAYOUT["control_radius"],
        )
        ctk.CTkLabel(
            self._account_trigger,
            text=initial,
            width=24,
            height=24,
            corner_radius=12,
            fg_color=COLORS["primary"],
            text_color=COLORS["white"],
            font=FONTS["small_bold"],
        ).pack(side="left", padx=(8, 8), pady=5)
        ctk.CTkLabel(
            self._account_trigger,
            text=f"{self.session.full_name} · {self.session.role_name}",
            fg_color="transparent",
            text_color=COLORS["white"],
            font=FONTS["body_bold"],
            anchor="w",
        ).pack(side="left", fill="x", expand=True)
        self._arrow_canvas = tk.Canvas(
            self._account_trigger,
            width=20,
            height=20,
            highlightthickness=0,
            borderwidth=0,
            background=COLORS["primary_active"],
        )
        self._arrow_canvas.pack(side="right", padx=(4, 8))
        self._arrow_polygon = self._arrow_canvas.create_polygon(
            5, 13, 15, 13, 10, 7,
            fill=COLORS["white"],
            outline=COLORS["white"],
        )
        self._draw_account_arrow()
        self._bind_account_events(self._account_trigger)
        self._bind_account_events(self._account_trigger._canvas)
        self._account_trigger.pack(
            side="bottom", fill="x", padx=12, pady=(0, 12)
        )

        ctk.CTkFrame(
            self, height=1, fg_color=COLORS["primary_active"]
        ).pack(side="bottom", fill="x", padx=16, pady=(8, 8))

    def _bind_account_events(self, widget) -> None:
        bindings = (
            ("<Button-1>", self._on_account_click),
            ("<Enter>", self._on_account_pointer_change),
            ("<Leave>", self._on_account_pointer_change),
        )
        for sequence, handler in bindings:
            try:
                widget.bind(sequence, handler, add="+")
            except (AttributeError, NotImplementedError, tk.TclError):
                pass
        try:
            widget.configure(cursor="hand2")
        except (AttributeError, NotImplementedError, tk.TclError):
            pass
        for child in widget.winfo_children():
            self._bind_account_events(child)

    def _on_account_click(self, _event) -> str:
        self._toggle_account_menu()
        return "break"

    def _on_account_pointer_change(self, event) -> None:
        self._update_account_hover(event.x_root, event.y_root)

    def _update_account_hover(self, x: int, y: int) -> None:
        hovered = self._contains_point(self._account_trigger, x, y)
        if self._menu is not None:
            hovered = hovered or self._contains_point(self._menu, x, y)
            hovered = hovered or self._menu_state != "closed"
        color = (
            COLORS["primary_hover"]
            if hovered
            else COLORS["primary_active"]
        )
        self._account_trigger.configure(fg_color=color)
        self._arrow_canvas.configure(background=color)

    def _draw_account_arrow(self) -> None:
        center_x, center_y = 10, 10
        base_points = ((5, 13), (15, 13), (10, 7))
        cosine, sine = math.cos(self._arrow_angle), math.sin(self._arrow_angle)
        points = []
        for x, y in base_points:
            offset_x, offset_y = x - center_x, y - center_y
            points.extend((
                center_x + offset_x * cosine - offset_y * sine,
                center_y + offset_x * sine + offset_y * cosine,
            ))
        self._arrow_canvas.coords(self._arrow_polygon, *points)

    def _toggle_account_menu(self) -> None:
        if self._menu is None:
            self._create_account_menu()
            self._animate_account_menu(opening=True)
            return

        if self._menu_state == "closing":
            self._menu_close_callback = None
            self._bind_outside_click()
            self._animate_account_menu(opening=True)
        else:
            self._animate_account_menu(opening=False)

    def _create_account_menu(self) -> None:
        root = self.winfo_toplevel()
        root.update_idletasks()
        menu = ctk.CTkFrame(
            root,
            fg_color=COLORS["card"],
            corner_radius=LAYOUT["card_radius"],
            border_width=1,
            border_color=COLORS["border"],
            width=self._account_trigger.winfo_width(),
            height=0,
        )
        ctk.CTkButton(
            menu,
            text="  Ganti Password",
            height=34,
            corner_radius=LAYOUT["control_radius"],
            fg_color="transparent",
            text_color=COLORS["text"],
            hover_color=COLORS["table_header"],
            anchor="w",
            font=FONTS["body"],
            command=self._change_password,
        ).pack(fill="x", padx=6, pady=(6, 2))
        ctk.CTkButton(
            menu,
            text="  Logout",
            height=34,
            corner_radius=LAYOUT["control_radius"],
            fg_color="transparent",
            text_color=COLORS["danger"],
            hover_color=COLORS["danger_soft"],
            anchor="w",
            font=FONTS["body_bold"],
            command=self._logout,
        ).pack(fill="x", padx=6, pady=(0, 6))

        menu.update_idletasks()
        width = self._account_trigger.winfo_width()
        height = menu.winfo_reqheight()
        menu.pack_propagate(False)
        menu.configure(
            width=menu._reverse_widget_scaling(width),
            height=menu._reverse_widget_scaling(height),
        )
        menu.update_idletasks()
        self._menu_x = (
            self._account_trigger.winfo_rootx() - root.winfo_rootx()
        )
        self._menu_open_y = (
            self._account_trigger.winfo_rooty()
            - root.winfo_rooty()
            - menu.winfo_reqheight()
            - 6
        )
        self._menu_x = max(
            0, min(
                self._menu_x,
                root.winfo_width() - self._account_trigger.winfo_width(),
            )
        )
        self._menu_open_y = max(0, self._menu_open_y)
        self._menu = menu
        self._menu_state = "opening"
        self._menu_y = self._menu_open_y + 8
        self._place_account_menu()
        menu.lift()

    def _place_account_menu(self) -> None:
        if self._menu is None:
            return
        self._menu.place(
            x=self._menu._reverse_widget_scaling(self._menu_x),
            y=self._menu._reverse_widget_scaling(self._menu_y),
        )

    def _bind_outside_click(self) -> None:
        if (
            self._outside_click_bind_id is not None
            or self._outside_click_bind_after_id is not None
        ):
            return
        root = self.winfo_toplevel()
        self._outside_click_bind_after_id = root.after_idle(
            self._install_menu_bindings
        )

    def _install_menu_bindings(self) -> None:
        self._outside_click_bind_after_id = None
        if self._menu is None or self._menu_state == "closed":
            return
        root = self.winfo_toplevel()
        self._outside_click_bind_id = root.bind_all(
            "<Button-1>", self._close_on_outside_click, add="+"
        )
        self._escape_bind_id = root.bind_all(
            "<Escape>", self._close_on_escape, add="+"
        )

    def _animate_account_menu(
        self, opening: bool, on_closed: Callable[[], None] | None = None
    ) -> None:
        if self._menu is None:
            return
        if self._menu_animation_id is not None:
            self.after_cancel(self._menu_animation_id)
            self._menu_animation_id = None

        if opening:
            self._menu_close_callback = None
            self._menu_state = "opening"
            self._bind_outside_click()
            target_y = self._menu_open_y
            target_angle = 0.0
            duration = 0.25
        else:
            self._menu_state = "closing"
            self._unbind_outside_click()
            self._menu_close_callback = on_closed
            target_y = self._menu_open_y + 8
            target_angle = math.pi
            duration = 0.15

        start_y, start_angle = self._menu_y, self._arrow_angle
        started_at = time.perf_counter()

        def animate() -> None:
            progress = min((time.perf_counter() - started_at) / duration, 1.0)
            eased = 1 - (1 - progress) ** 3
            self._menu_y = round(start_y + (target_y - start_y) * eased)
            self._arrow_angle = (
                start_angle + (target_angle - start_angle) * eased
            )
            self._place_account_menu()
            self._draw_account_arrow()

            if progress < 1:
                self._menu_animation_id = self.after(16, animate)
                return

            self._menu_animation_id = None
            self._menu_y = target_y
            self._arrow_angle = target_angle
            if opening:
                self._menu_state = "open"
            else:
                callback = self._menu_close_callback
                self._menu_close_callback = None
                self._destroy_account_menu()
                if callback is not None:
                    callback()

        animate()

    def _close_on_outside_click(self, event) -> None:
        if self._menu is None or self._menu_state == "closing":
            return
        if self._contains_point(self._menu, event.x_root, event.y_root):
            return
        if self._contains_point(
            self._account_trigger, event.x_root, event.y_root
        ):
            return
        self._animate_account_menu(opening=False)

    def _close_on_escape(self, _event) -> str:
        if self._menu is not None and self._menu_state != "closing":
            self._animate_account_menu(opening=False)
        return "break"

    @staticmethod
    def _contains_point(widget, x: int, y: int) -> bool:
        left, top = widget.winfo_rootx(), widget.winfo_rooty()
        return (
            left <= x < left + widget.winfo_width()
            and top <= y < top + widget.winfo_height()
        )

    def _unbind_outside_click(self) -> None:
        root = self.winfo_toplevel()
        if self._outside_click_bind_after_id is not None:
            root.after_cancel(self._outside_click_bind_after_id)
            self._outside_click_bind_after_id = None
        for sequence, bind_id in (
            ("<Button-1>", self._outside_click_bind_id),
            ("<Escape>", self._escape_bind_id),
        ):
            if bind_id is None:
                continue
            binding_script = root.tk.call("bind", "all", sequence)
            retained_scripts = [
                line
                for line in str(binding_script).splitlines()
                if bind_id not in line
            ]
            root.tk.call(
                "bind", "all", sequence, "\n".join(retained_scripts)
            )
            root.deletecommand(bind_id)
        self._outside_click_bind_id = None
        self._escape_bind_id = None

    def _destroy_account_menu(self) -> None:
        self._unbind_outside_click()
        menu, self._menu = self._menu, None
        if menu is not None and menu.winfo_exists():
            menu.destroy()
        self._menu_state = "closed"
        self._menu_y = self._menu_open_y + 8
        self._arrow_angle = math.pi
        self._draw_account_arrow()
        root = self.winfo_toplevel()
        self._update_account_hover(*root.winfo_pointerxy())

    def _change_password(self) -> None:
        self._animate_account_menu(
            opening=False, on_closed=self.on_change_password
        )

    def _logout(self) -> None:
        self._animate_account_menu(opening=False, on_closed=self.on_logout)

    def destroy(self) -> None:
        if self._menu_animation_id is not None:
            self.after_cancel(self._menu_animation_id)
            self._menu_animation_id = None
        self._menu_close_callback = None
        self._destroy_account_menu()
        super().destroy()

    def _build(self) -> None:
        self._build_brand()
        self._build_menu()
        self._build_account()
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
