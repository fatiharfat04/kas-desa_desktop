"""
views/category_view.py — Manajemen kategori (tambah/ubah/aktif/nonaktif).

Bendahara hanya dapat MELIHAT; tombol kelola hanya untuk Admin
(disembunyikan di UI + dicek lagi di service layer).
"""

from __future__ import annotations

import customtkinter as ctk

from components.confirm_dialog import ask_confirm
from components.data_table import DataTable
from components.form_dialog import FormDialog
from components.notification import show_toast
from core import permissions as perms
from core.auth import Session
from core.exceptions import AppError
from core.logging_config import get_logger
from services import category_service

logger = get_logger("category_view")

TYPE_LABEL = {"INCOME": "Pemasukan", "EXPENSE": "Pengeluaran"}


class CategoryView(ctk.CTkFrame):
    def __init__(self, parent, session: Session, **kwargs):
        super().__init__(parent, fg_color="#F8FAFC", **kwargs)
        self.session = session
        self._selected_id: int | None = None
        self._cache: list = []
        self.can_manage = perms.has_permission(session, perms.PERM_CATEGORY_MANAGE)
        self._build()

    def _build(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(20, 8))

        ctk.CTkLabel(
            header, text="Kategori Transaksi",
            font=ctk.CTkFont(size=16, weight="bold"), text_color="#1E293B",
        ).pack(side="left")

        if self.can_manage:
            ctk.CTkButton(
                header, text="+ Tambah Kategori", width=160, height=36,
                fg_color="#14532D", hover_color="#166534",
                font=ctk.CTkFont(size=13, weight="bold"),
                command=self._on_add,
            ).pack(side="right")

        info = ctk.CTkLabel(
            self,
            text=("Kategori yang sudah digunakan tidak dapat dihapus — "
                  "gunakan status aktif/nonaktif agar histori transaksi "
                  "tetap utuh."),
            font=ctk.CTkFont(size=12), text_color="#64748B", anchor="w",
        )
        info.pack(fill="x", padx=26, pady=(0, 8))

        table_frame = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=10,
                                   border_width=1, border_color="#E2E8F0")
        table_frame.pack(fill="both", expand=True, padx=24, pady=(0, 8))

        cols = [
            {"id": "name", "title": "Nama Kategori", "width": 240},
            {"id": "type", "title": "Tipe", "width": 130,
             "anchor": "center"},
            {"id": "desc", "title": "Deskripsi", "width": 330},
            {"id": "used", "title": "Dipakai", "width": 90,
             "anchor": "center"},
            {"id": "status", "title": "Status", "width": 110,
             "anchor": "center"},
        ]
        self.table = DataTable(
            table_frame, columns=cols, height=16,
            empty_text="Belum ada kategori.",
            on_select=self._on_select,
            on_double_click=lambda _i: self._on_edit() if self.can_manage else None,
        )
        self.table.pack(fill="both", expand=True, padx=10, pady=10)

        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.pack(fill="x", padx=24, pady=(0, 18))

        if self.can_manage:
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

            self.btn_delete = ctk.CTkButton(
                bottom, text="Hapus", width=90, height=32,
                fg_color="#DC2626", hover_color="#B91C1C",
                state="disabled", command=self._on_delete,
            )
            self.btn_delete.pack(side="left")
        else:
            ctk.CTkLabel(
                bottom,
                text="Mode lihat saja — pengelolaan kategori oleh Admin.",
                font=ctk.CTkFont(size=12), text_color="#94A3B8",
            ).pack(side="left")

    # ------------------------------------------------------------------ #

    def refresh(self) -> None:
        try:
            cats = category_service.list_categories(
                self.session, include_inactive=True
            )
        except AppError as exc:
            show_toast(self, exc.user_message, "error")
            return

        self._cache = cats
        rows = []
        for c in cats:
            used = category_service.count_transactions(self.session, c.id)
            rows.append((
                c.name,
                TYPE_LABEL.get(c.transaction_type, c.transaction_type),
                c.description or "-",
                f"{used}x",
                "Aktif" if c.is_active else "Nonaktif",
            ))
        self.table.set_rows(rows, item_ids=[c.id for c in cats])
        self._selected_id = None
        self._update_buttons()

    def _on_select(self, item_id) -> None:
        self._selected_id = item_id
        self._update_buttons()

    def _selected(self):
        for c in self._cache:
            if c.id == self._selected_id:
                return c
        return None

    def _update_buttons(self) -> None:
        if not self.can_manage:
            return
        cat = self._selected()
        if cat is None:
            for b in (self.btn_edit, self.btn_toggle, self.btn_delete):
                b.configure(state="disabled")
            return
        self.btn_edit.configure(state="normal")
        self.btn_toggle.configure(
            text="Nonaktifkan" if cat.is_active else "Aktifkan",
            state="normal",
        )
        self.btn_delete.configure(state="normal")

    # ------------------------------------------------------------------ #

    def _on_add(self) -> None:
        dlg = FormDialog(
            self.winfo_toplevel(),
            title="Tambah Kategori",
            fields=[
                {"key": "name", "label": "Nama Kategori", "type": "text",
                 "required": True},
                {"key": "transaction_type", "label": "Tipe Transaksi",
                 "type": "combo", "required": True,
                 "values": ["Pemasukan", "Pengeluaran"],
                 "default": "Pemasukan"},
                {"key": "description", "label": "Deskripsi", "type": "text"},
            ],
        )
        self.winfo_toplevel().wait_window(dlg)
        if not dlg.result:
            return

        tt = ("INCOME" if dlg.values["transaction_type"] == "Pemasukan"
              else "EXPENSE")
        try:
            category_service.create_category(
                self.session, dlg.values["name"], tt,
                dlg.values.get("description") or None,
            )
            show_toast(self, "Kategori berhasil ditambahkan", "success")
            self.refresh()
        except AppError as exc:
            show_toast(self, exc.user_message, "error")

    def _on_edit(self) -> None:
        cat = self._selected()
        if cat is None:
            return
        dlg = FormDialog(
            self.winfo_toplevel(),
            title=f"Ubah Kategori — {cat.name}",
            fields=[
                {"key": "name", "label": "Nama Kategori", "type": "text",
                 "required": True, "default": cat.name},
                {"key": "description", "label": "Deskripsi", "type": "text",
                 "default": cat.description or ""},
            ],
        )
        self.winfo_toplevel().wait_window(dlg)
        if not dlg.result:
            return
        try:
            category_service.update_category(
                self.session, cat.id,
                name=dlg.values["name"],
                description=dlg.values.get("description") or None,
            )
            show_toast(self, "Kategori diperbarui", "success")
            self.refresh()
        except AppError as exc:
            show_toast(self, exc.user_message, "error")

    def _on_toggle(self) -> None:
        cat = self._selected()
        if cat is None:
            return
        if cat.is_active:
            ok = ask_confirm(
                self.winfo_toplevel(), "Nonaktifkan Kategori",
                f"Nonaktifkan '{cat.name}'?\n"
                "Kategori tidak muncul di form baru, tetapi transaksi lama "
                "tetap menampilkannya.",
                confirm_text="Nonaktifkan", danger=True,
            )
            if not ok:
                return
        try:
            category_service.set_active_category(
                self.session, cat.id, not cat.is_active
            )
            show_toast(
                self,
                f"Kategori {'diaktifkan' if not cat.is_active else 'dinonaktifkan'}",
                "success",
            )
            self.refresh()
        except AppError as exc:
            show_toast(self, exc.user_message, "error")

    def _on_delete(self) -> None:
        cat = self._selected()
        if cat is None:
            return
        ok = ask_confirm(
            self.winfo_toplevel(), "Hapus Kategori",
            f"Hapus kategori '{cat.name}'?\n"
            "Hanya bisa dilakukan bila belum pernah dipakai transaksi.",
            confirm_text="Hapus", danger=True,
        )
        if not ok:
            return
        try:
            category_service.delete_category(self.session, cat.id)
            show_toast(self, "Kategori dihapus", "success")
            self.refresh()
        except AppError as exc:
            show_toast(self, exc.user_message, "error")
