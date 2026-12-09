"""
views/login_view.py — Halaman login + setup Admin pertama.

Mode:
1. FIRST RUN (belum ada pengguna) → form "Buat Admin Awal"
   (username, nama lengkap, password) — TANPA kredensial default.
2. NORMAL → form username + password.

Setelah login sukses memanggil callback on_success(session) yang
disiapkan main.py (Phase 6: membuka MainView).
"""

from __future__ import annotations

import tkinter as tk
from typing import Callable, Optional

import customtkinter as ctk

import config
from core.auth import Session
from core.exceptions import AppError, ValidationError
from core.logging_config import get_logger
from services import auth_service
from theme import COLORS, FONTS, LAYOUT, create_emblem_image

logger = get_logger("login_view")

PAD = {"padx": 24, "pady": 8}


class LoginWindow:
    """Membangun UI login di dalam root window yang diberikan."""

    def __init__(
        self,
        root: ctk.CTk,
        on_success: Callable[[Session], None],
    ):
        self.root = root
        self.on_success = on_success

        root.title(f"Login — {config.APP_FULL_NAME}")
        root.geometry(f"{LAYOUT['login_width']}x{LAYOUT['login_height']}")
        root.resizable(False, False)
        root.minsize(LAYOUT["login_width"], LAYOUT["login_height"])

        # Pusatkan jendela
        root.update_idletasks()
        sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
        x, y = (sw - LAYOUT["login_width"]) // 2, (sh - LAYOUT["login_height"]) // 2
        root.geometry(f"+{x}+{y}")

        from database.initialization import has_any_user

        self.setup_mode = not has_any_user()
        self._build()

    # ------------------------------------------------------------------ #
    # UI
    # ------------------------------------------------------------------ #

    def _build(self) -> None:
        for w in self.root.winfo_children():
            w.destroy()
        self.root.configure(fg_color=COLORS["background"])

        # Footer dulu (side=bottom) agar container di atasnya tinggal
        # menyisa ruang untuk kartu yang dipusatkan vertikal.
        ctk.CTkLabel(
            self.root,
            text=f"v{config.APP_VERSION} · Data tersimpan lokal di komputer ini",
            font=FONTS["small"],
            text_color=COLORS["text_faint"],
        ).pack(side="bottom", pady=16)

        # Wadah yang menopang kartu login (maks 410px ala LoginScreen.tsx)
        container = ctk.CTkFrame(self.root, fg_color="transparent", height=0)
        container.pack(fill="both", expand=True)

        card = ctk.CTkFrame(
            container,
            fg_color=COLORS["card"],
            corner_radius=LAYOUT["card_radius"],
            border_width=1,
            border_color=COLORS["border_strong"],
            height=0,
        )
        # expand tanpa fill="y" → kartu dipusatkan vertikal (seperti acuan
        # yang memakai flex items-center justify-center)
        card.pack(fill="x", padx=25, expand=True)

        # Pita hijau berlambang desa
        head = ctk.CTkFrame(card, fg_color=COLORS["primary"], height=0)
        head.pack(fill="x")

        head_inner = ctk.CTkFrame(head, fg_color="transparent", height=0)
        head_inner.pack(fill="x", padx=24, pady=20)

        badge = ctk.CTkFrame(
            head_inner,
            width=48,
            height=48,
            corner_radius=LAYOUT["control_radius"],
            fg_color=COLORS["primary_dark"],
            border_width=1,
            border_color=COLORS["accent"],
        )
        badge.pack(side="left", padx=(0, 14))
        badge.pack_propagate(False)
        ctk.CTkLabel(
            badge, image=create_emblem_image((40, 40)), text=""
        ).pack(expand=True)

        head_text = ctk.CTkFrame(head_inner, fg_color="transparent", height=0)
        head_text.pack(side="left", fill="x")

        ctk.CTkLabel(
            head_text, text="KAS DESA",
            font=FONTS["h2"], text_color=COLORS["white"], anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(
            head_text, text=config.APP_FULL_NAME,
            font=FONTS["body"], text_color=COLORS["primary_soft_text"],
            anchor="w",
        ).pack(anchor="w")

        # Badan formulir
        body = ctk.CTkFrame(card, fg_color="transparent", height=0)
        body.pack(fill="x", padx=24, pady=(20, 24))

        title = "Buat Akun Admin Awal" if self.setup_mode else "Masuk"
        ctk.CTkLabel(
            body, text=title,
            font=FONTS["h3"], text_color=COLORS["text"], anchor="w",
        ).pack(fill="x")

        if self.setup_mode:
            ctk.CTkLabel(
                body,
                text=(
                    "Sistem belum memiliki pengguna.\n"
                    "Buat akun Admin pertama Anda."
                ),
                font=FONTS["body"],
                text_color=COLORS["text_muted"],
                justify="left",
                anchor="w",
            ).pack(fill="x", pady=(4, 0))

        # Field
        self.entry_username = self._field(body, "Username")
        if self.setup_mode:
            self.entry_fullname = self._field(body, "Nama Lengkap")
        else:
            self.entry_fullname = None

        self.entry_password = self._field(body, "Password", show="*")
        if self.setup_mode:
            self.entry_confirm = self._field(body, "Ulangi Password", show="*")
        else:
            self.entry_confirm = None

        self.label_error = ctk.CTkLabel(
            body,
            text="",
            font=FONTS["small"],
            text_color=COLORS["danger"],
            wraplength=340,
            justify="left",
            anchor="w",
        )
        # Hanya dipasang saat ada pesan (ruang kosong tidak perlu)

        btn_text = "Buat Admin & Masuk" if self.setup_mode else "Masuk"
        self.btn_submit = ctk.CTkButton(
            body,
            text=btn_text,
            command=self._on_submit,
            height=40,
            corner_radius=LAYOUT["control_radius"],
            fg_color=COLORS["primary"],
            hover_color=COLORS["primary_hover"],
            font=FONTS["body_bold"],
        )
        self.btn_submit.pack(fill="x", padx=PAD["padx"], pady=(14, 0))

        # Enter → submit
        self.root.bind("<Return>", lambda _e: self._on_submit())

        # Fokus awal
        self.entry_username.focus_set()

    def _field(self, parent, label: str, show: str = "") -> ctk.CTkEntry:
        ctk.CTkLabel(
            parent, text=label, font=FONTS["body_bold"],
            text_color=COLORS["text"], anchor="w",
        ).pack(fill="x", padx=PAD["padx"], pady=(10, 0))
        entry = ctk.CTkEntry(
            parent,
            placeholder_text=label,
            show=show,
            height=38,
            corner_radius=LAYOUT["control_radius"],
            border_color=COLORS["border_strong"],
        )
        entry.pack(fill="x", padx=PAD["padx"], pady=(4, 0))
        return entry

    # ------------------------------------------------------------------ #
    # Aksi
    # ------------------------------------------------------------------ #

    def _set_error(self, message: str) -> None:
        """Tampilkan/sembunyikan pesan error (label hanya ada saat dipakai)."""
        was_mapped = bool(self.label_error.winfo_ismapped())
        if message and not was_mapped:
            # Susun ulang: label error harus muncul SEBELUM tombol submit
            self.btn_submit.pack_forget()
            self.label_error.pack(fill="x", padx=PAD["padx"], pady=(10, 0))
            self.btn_submit.pack(fill="x", padx=PAD["padx"], pady=(14, 0))
        elif not message and was_mapped:
            self.label_error.pack_forget()
        self.label_error.configure(text=message)

    def _on_submit(self) -> None:
        self._set_error("")
        username = self.entry_username.get().strip()
        password = self.entry_password.get()

        if self.setup_mode:
            self._submit_setup(username, password)
        else:
            self._submit_login(username, password)

    def _submit_login(self, username: str, password: str) -> None:
        try:
            session = auth_service.login(username, password)
        except AppError as exc:
            self._set_error(exc.user_message)
            logger.info("Login ditolak UI: %s", type(exc).__name__)
            return
        except Exception:
            logger.exception("Kesalahan tak terduga saat login")
            self._set_error("Terjadi kesalahan. Silakan coba lagi.")
            return

        logger.info("Login sukses UI: %s", session.username)
        self.on_success(session)

    def _submit_setup(self, username: str, password: str) -> None:
        fullname = self.entry_fullname.get().strip() if self.entry_fullname else ""
        confirm = self.entry_confirm.get() if self.entry_confirm else ""

        if password != confirm:
            self._set_error("Konfirmasi password tidak sama.")
            return

        try:
            auth_service.create_first_admin(username, fullname, password)
        except ValidationError as exc:
            self._set_error(exc.user_message)
            return
        except AppError as exc:
            self._set_error(exc.user_message)
            return
        except Exception:
            logger.exception("Gagal membuat Admin awal")
            self._set_error("Gagal membuat akun. Periksa kembali input Anda.")
            return

        # Langsung login setelah setup
        self.setup_mode = False
        self._submit_login(username.lower(), password)
