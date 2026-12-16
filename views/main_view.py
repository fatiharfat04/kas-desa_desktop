"""
views/main_view.py — Jendela utama: sidebar + topbar + area konten.

Navigasi antar halaman dilakukan dengan menampilkan/menyembunyikan
frame halaman (tanpa membuka jendela baru).
"""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk

import config
from components.sidebar import Sidebar
from components.topbar import Topbar
from core.auth import Session
from core.logging_config import get_logger
from theme import COLORS, LAYOUT

logger = get_logger("main_view")

PAGE_TITLES = {
    "dashboard": "Dashboard",
    "transaction": "Transaksi",
    "category": "Kategori",
    "balance": "Saldo Kas",
    "report": "Laporan",
    "user": "Manajemen Pengguna",
    "audit": "Audit Log",
    "backup": "Backup & Restore",
    "settings": "Pengaturan Desa",
}


class MainView:
    """Bangun jendela utama setelah login."""

    def __init__(self, root: ctk.CTk, session: Session,
                 on_logout: Callable[[], None]):
        self.root = root
        self.session = session
        self.on_logout_callback = on_logout

        root.title(f"{config.APP_FULL_NAME}")
        root.resizable(True, True)
        root.minsize(LAYOUT["window_min_width"], LAYOUT["window_min_height"])
        root.geometry(f"{LAYOUT['window_width']}x{LAYOUT['window_height']}")
        root.configure(fg_color=COLORS["background"])

        # Pusatkan
        root.update_idletasks()
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        x, y = max((sw - LAYOUT["window_width"]) // 2, 0), max(
            (sh - LAYOUT["window_height"]) // 2, 0
        )
        root.geometry(
            f"{LAYOUT['window_width']}x{LAYOUT['window_height']}+{x}+{y}"
        )

        self._build()
        self.navigate("dashboard")

    # ------------------------------------------------------------------ #

    def _build(self) -> None:
        from services import settings_service

        self._gated = not settings_service.is_onboarding_complete()

        self.sidebar = Sidebar(
            self.root, self.session,
            on_navigate=self.navigate,
            on_logout=self.handle_logout,
            on_change_password=self._change_password,
            on_gated=self._on_gated_menu,
        )
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.set_gated(self._gated)

        right = ctk.CTkFrame(self.root, fg_color=COLORS["background"],
                             corner_radius=0)
        right.pack(side="right", fill="both", expand=True)

        self.topbar = Topbar(right)
        self.topbar.pack(fill="x")

        # Area konten
        self.content = ctk.CTkFrame(right, fg_color=COLORS["background"],
                                    corner_radius=0)
        self.content.pack(fill="both", expand=True)

        self._pages: dict[str, object] = {}
        self._current: str | None = None

    # ------------------------------------------------------------------ #

    def navigate(self, key: str) -> None:
        if key == self._current and key in self._pages:
            return
        try:
            page = self._get_page(key)
        except Exception:
            logger.exception("Gagal memuat halaman %s", key)
            from components.notification import show_toast

            show_toast(self.content, f"Gagal memuat halaman {key}", "error")
            return

        # Sembunyikan semua halaman
        for frame in self._pages.values():
            try:
                frame.pack_forget()
            except Exception:
                pass

        page.pack(fill="both", expand=True)
        self._current = key
        self.topbar.set_title(PAGE_TITLES.get(key, key.title()))
        # Sinkronkan menu sidebar (berguna saat navigasi programatis)
        try:
            self.sidebar.set_active(key)
        except Exception:
            pass

        # Refresh saat ditampilkan
        refresh = getattr(page, "refresh", None)
        if callable(refresh):
            try:
                refresh()
            except Exception:
                logger.exception("Gagal refresh halaman %s", key)

    def _get_page(self, key: str):
        if key in self._pages:
            return self._pages[key]

        page = self._create_page(key)
        self._pages[key] = page
        return page

    def _create_page(self, key: str):
        if key == "dashboard":
            from views.dashboard_view import DashboardView

            return DashboardView(
                self.content, self.session, on_navigate=self.navigate
            )
        if key == "transaction":
            from views.transaction_view import TransactionPage

            # transaction_type=None → satu halaman gabungan
            # (Pemasukan + Pengeluaran dalam satu form)
            return TransactionPage(
                self.content, self.session,
                transaction_type=None,
                on_navigate=self.navigate,
            )
        if key == "category":
            from views.category_view import CategoryView

            return CategoryView(self.content, self.session)
        if key == "balance":
            from views.balance_view import BalanceView

            return BalanceView(
                self.content, self.session,
                on_settings_changed=self.refresh_gate,
            )
        if key == "report":
            from views.report_view import ReportView

            return ReportView(self.content, self.session)
        if key == "user":
            from views.user_view import UserView

            return UserView(self.content, self.session)
        if key == "audit":
            from views.audit_view import AuditView

            return AuditView(self.content, self.session)
        if key == "backup":
            from views.backup_view import BackupView

            return BackupView(self.content, self.session)
        if key == "settings":
            from views.settings_view import SettingsView

            return SettingsView(
                self.content, self.session,
                on_settings_changed=self.refresh_gate,
                on_logo_changed=self.sidebar.refresh_brand,
                scroll_area=self.topbar.master,
            )
        raise ValueError(f"Halaman tidak dikenal: {key}")

    # ------------------------------------------------------------------ #
    # Gerbang onboarding (Transaksi: Pemasukan & Pengeluaran)
    # ------------------------------------------------------------------ #

    def _on_gated_menu(self, key: str) -> None:
        """Klik menu terkunci: notif peringatan + arahkan ke Pengaturan."""
        from components.notification import show_toast
        from services import settings_service

        label = PAGE_TITLES.get(key, key.title())
        show_toast(
            self.content,
            f"Fitur {label} belum aktif. {settings_service.ONBOARDING_HINT}",
            "warning",
        )
        self.navigate("settings")

    def refresh_gate(self) -> None:
        """Hitung ulang gerbang onboarding setelah pengaturan disimpan.

        Saat onboarding selesai, menu Transaksi diaktifkan kembali dan
        halaman yang sedang tampil di-refresh.
        """
        from services import settings_service

        was_gated = self._gated
        self._gated = not settings_service.is_onboarding_complete()
        self.sidebar.set_gated(self._gated)
        self.sidebar.refresh_brand()

        if was_gated and not self._gated:
            from components.notification import show_toast

            show_toast(
                self.content,
                "Data desa lengkap — fitur Transaksi aktif.",
                "success",
            )

        page = self._pages.get(self._current)
        refresh = getattr(page, "refresh", None) if page else None
        if callable(refresh):
            try:
                refresh()
            except Exception:
                logger.exception("Gagal refresh halaman setelah gerbang berubah")

    # ------------------------------------------------------------------ #

    def handle_logout(self) -> None:
        from components.confirm_dialog import ask_confirm

        if not ask_confirm(
            self.root, "Logout",
            "Keluar dari aplikasi? Sesi Anda akan diakhiri.",
            confirm_text="Logout", danger=True,
        ):
            return

        from services import auth_service

        auth_service.logout()
        logger.info("Logout dari MainView")
        self.on_logout_callback()

    def _change_password(self) -> None:
        from components.form_dialog import FormDialog
        from components.notification import show_toast
        from core.exceptions import AppError
        from services import auth_service

        dlg = FormDialog(
            self.root,
            title="Ganti Password",
            fields=[
                {"key": "old", "label": "Password Lama", "type": "password",
                 "required": True},
                {"key": "new", "label": "Password Baru", "type": "password",
                 "required": True,
                 "placeholder": "Minimal 8 karakter"},
                {"key": "confirm", "label": "Ulangi Password Baru",
                 "type": "password", "required": True},
            ],
            submit_text="Ubah Password",
        )
        self.root.wait_window(dlg)
        if not dlg.result:
            return

        values = dlg.values
        if values["new"] != values["confirm"]:
            show_toast(self.content, "Konfirmasi password baru tidak sama",
                       "error")
            return
        try:
            auth_service.change_own_password(values["old"], values["new"])
            show_toast(self.content, "Password berhasil diubah", "success")
        except AppError as exc:
            show_toast(self.content, exc.user_message, "error")
