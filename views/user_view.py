"""
views/user_view.py — Manajemen pengguna (khusus Admin).

Fitur: daftar, tambah, ubah nama/role, aktif/nonaktif, reset password.
"""

from __future__ import annotations

import customtkinter as ctk

from components.confirm_dialog import ask_confirm
from components.data_table import DataTable
from components.form_dialog import FormDialog
from components.notification import show_toast
from core.auth import Session
from core.exceptions import AppError
from core.logging_config import get_logger
from services import user_service

logger = get_logger("user_view")


class UserView(ctk.CTkFrame):
    def __init__(self, parent, session: Session, **kwargs):
        super().__init__(parent, fg_color="#F8FAFC", **kwargs)
        self.session = session
        self._selected_id: int | None = None
        self._cache: list = []
        self._build()

    def _build(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(20, 8))

        ctk.CTkLabel(
            header, text="Manajemen Pengguna",
            font=ctk.CTkFont(size=16, weight="bold"), text_color="#1E293B",
        ).pack(side="left")

        ctk.CTkButton(
            header, text="+ Tambah Pengguna", width=170, height=36,
            fg_color="#14532D", hover_color="#166534",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._on_add,
        ).pack(side="right")

        ctk.CTkLabel(
            self,
            text="Akun tidak dihapus secara fisik agar histori transaksi "
                 "tetap terjaga — gunakan status nonaktif.",
            font=ctk.CTkFont(size=12), text_color="#64748B", anchor="w",
        ).pack(fill="x", padx=26, pady=(0, 8))

        table_frame = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=10,
                                   border_width=1, border_color="#E2E8F0")
        table_frame.pack(fill="both", expand=True, padx=24, pady=(0, 8))

        self.table = DataTable(
            table_frame,
            columns=[
                {"id": "username", "title": "Username", "width": 150},
                {"id": "name", "title": "Nama Lengkap", "width": 230},
                {"id": "role", "title": "Peran", "width": 130,
                 "anchor": "center"},
                {"id": "status", "title": "Status", "width": 110,
                 "anchor": "center"},
                {"id": "created", "title": "Dibuat", "width": 120,
                 "anchor": "center"},
            ],
            height=15,
            empty_text="Belum ada pengguna.",
            on_select=self._on_select,
            on_double_click=lambda _i: self._on_edit(),
        )
        self.table.pack(fill="both", expand=True, padx=10, pady=10)

        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.pack(fill="x", padx=24, pady=(0, 18))

        self.btn_edit = ctk.CTkButton(
            bottom, text="Ubah", width=90, height=32,
            fg_color="#14532D", hover_color="#166534",
            state="disabled", command=self._on_edit,
        )
        self.btn_edit.pack(side="left", padx=(0, 6))

        self.btn_toggle = ctk.CTkButton(
            bottom, text="Nonaktifkan", width=130, height=32,
            fg_color="#D4A017", hover_color="#B8860B",
            state="disabled", command=self._on_toggle,
        )
        self.btn_toggle.pack(side="left", padx=(0, 6))

        self.btn_reset = ctk.CTkButton(
            bottom, text="Reset Password", width=140, height=32,
            fg_color="#475569", hover_color="#334155",
            state="disabled", command=self._on_reset_password,
        )
        self.btn_reset.pack(side="left")

    # ------------------------------------------------------------------ #

    def refresh(self) -> None:
        try:
            users = user_service.list_users(self.session)
        except AppError as exc:
            show_toast(self, exc.user_message, "error")
            return

        self._cache = users
        rows = []
        for u in users:
            rows.append((
                u.username, u.full_name,
                u.role.name if u.role else "-",
                "Aktif" if u.is_active else "Nonaktif",
                f"{u.created_at:%d/%m/%Y}",
            ))
        self.table.set_rows(rows, item_ids=[u.id for u in users])
        self._selected_id = None
        self._update_buttons()

    def _on_select(self, item_id) -> None:
        self._selected_id = item_id
        self._update_buttons()

    def _selected(self):
        for u in self._cache:
            if u.id == self._selected_id:
                return u
        return None

    def _update_buttons(self) -> None:
        user = self._selected()
        if user is None:
            for b in (self.btn_edit, self.btn_toggle, self.btn_reset):
                b.configure(state="disabled")
            return
        is_self = user.id == self.session.user_id
        self.btn_edit.configure(state="disabled" if is_self else "normal")
        self.btn_toggle.configure(
            state="disabled" if is_self else "normal",
            text="Nonaktifkan" if user.is_active else "Aktifkan",
        )
        self.btn_reset.configure(state="disabled" if is_self else "normal")

    # ------------------------------------------------------------------ #

    def _on_add(self) -> None:
        dlg = FormDialog(
            self.winfo_toplevel(),
            title="Tambah Pengguna",
            fields=[
                {"key": "username", "label": "Username", "type": "text",
                 "required": True,
                 "placeholder": "huruf kecil, angka, titik, garis bawah"},
                {"key": "full_name", "label": "Nama Lengkap", "type": "text",
                 "required": True},
                {"key": "role", "label": "Peran", "type": "combo",
                 "values": ["Bendahara", "Admin"], "default": "Bendahara",
                 "required": True},
                {"key": "password", "label": "Password", "type": "password",
                 "required": True, "placeholder": "Minimal 8 karakter"},
                {"key": "confirm", "label": "Ulangi Password",
                 "type": "password", "required": True},
            ],
            submit_text="Buat Pengguna",
        )
        self.winfo_toplevel().wait_window(dlg)
        if not dlg.result:
            return

        v = dlg.values
        if v["password"] != v["confirm"]:
            show_toast(self, "Konfirmasi password tidak sama", "error")
            return
        try:
            user_service.create_user(
                self.session, v["username"], v["full_name"],
                v["password"], v["role"],
            )
            show_toast(self, f"Pengguna '{v['username']}' dibuat", "success")
            self.refresh()
        except AppError as exc:
            show_toast(self, exc.user_message, "error")

    def _on_edit(self) -> None:
        user = self._selected()
        if user is None:
            return
        dlg = FormDialog(
            self.winfo_toplevel(),
            title=f"Ubah Pengguna — {user.username}",
            fields=[
                {"key": "full_name", "label": "Nama Lengkap", "type": "text",
                 "required": True, "default": user.full_name},
                {"key": "role", "label": "Peran", "type": "combo",
                 "values": ["Admin", "Bendahara"],
                 "default": user.role.name if user.role else "Bendahara",
                 "required": True},
            ],
            submit_text="Simpan",
        )
        self.winfo_toplevel().wait_window(dlg)
        if not dlg.result:
            return
        try:
            user_service.update_user(
                self.session, user.id,
                full_name=dlg.values["full_name"],
                role_name=dlg.values["role"],
            )
            show_toast(self, "Pengguna diperbarui", "success")
            self.refresh()
        except AppError as exc:
            show_toast(self, exc.user_message, "error")

    def _on_toggle(self) -> None:
        user = self._selected()
        if user is None:
            return
        if user.is_active:
            ok = ask_confirm(
                self.winfo_toplevel(), "Nonaktifkan Pengguna",
                f"Nonaktifkan '{user.username}'?\n"
                "Pengguna tidak dapat login sampai diaktifkan kembali.",
                confirm_text="Nonaktifkan", danger=True,
            )
            if not ok:
                return
        try:
            user_service.set_active(self.session, user.id, not user.is_active)
            show_toast(
                self,
                f"Pengguna {'diaktifkan' if not user.is_active else 'dinonaktifkan'}",
                "success",
            )
            self.refresh()
        except AppError as exc:
            show_toast(self, exc.user_message, "error")

    def _on_reset_password(self) -> None:
        user = self._selected()
        if user is None:
            return
        ok = ask_confirm(
            self.winfo_toplevel(), "Reset Password",
            f"Reset password untuk '{user.username}'?\n"
            "Password sementara akan dibuat dan hanya ditampilkan satu kali.",
            confirm_text="Reset",
        )
        if not ok:
            return
        try:
            temp = user_service.reset_password(self.session, user.id)
            # Tampilkan password sementara (sekali saja)
            dlg = FormDialog(
                self.winfo_toplevel(),
                title="Password Sementara",
                fields=[
                    {"key": "temp", "label": "Bagikan ke pengguna "
                                             "(tampil sekali)",
                     "type": "text", "required": True, "default": temp},
                ],
                submit_text="Selesai",
            )
            self.winfo_toplevel().wait_window(dlg)
            self.refresh()
        except AppError as exc:
            show_toast(self, exc.user_message, "error")
