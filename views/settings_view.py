"""
views/settings_view.py — Pengaturan identitas desa (Admin untuk ubah).

Field: nama desa, kecamatan, kabupaten, provinsi, alamat, saldo awal.
Perubahan tercatat di audit log.
"""

from __future__ import annotations

from typing import Callable

import customtkinter as ctk

from components.form_dialog import FormDialog
from components.notification import show_toast
from core import permissions as perms
from core.auth import Session
from core.exceptions import AppError
from core.logging_config import get_logger
from services import settings_service
from utils.currency import format_rupiah, parse_rupiah

logger = get_logger("settings_view")


class SettingsView(ctk.CTkFrame):
    def __init__(self, parent, session: Session, *,
                 on_settings_changed: Callable[[], None] | None = None,
                 **kwargs):
        super().__init__(parent, fg_color="#F8FAFC", **kwargs)
        self.session = session
        self.on_settings_changed = on_settings_changed
        self.can_edit = perms.has_permission(
            session, perms.PERM_SETTINGS_MANAGE
        )
        self._build()

    def _notify_changed(self) -> None:
        """Beri tahu MainView agar gerbang onboarding dihitung ulang."""
        if self.on_settings_changed is None:
            return
        try:
            self.on_settings_changed()
        except Exception:
            logger.exception("Gagal memberi tahu perubahan pengaturan")

    def _build(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(20, 8))

        ctk.CTkLabel(
            header, text="Pengaturan Desa",
            font=ctk.CTkFont(size=16, weight="bold"), text_color="#1E293B",
        ).pack(side="left")

        if self.can_edit:
            ctk.CTkButton(
                header, text="Ubah Pengaturan", width=160, height=36,
                fg_color="#14532D", hover_color="#166534",
                font=ctk.CTkFont(size=13, weight="bold"),
                command=self._on_edit,
            ).pack(side="right")

        info = ctk.CTkLabel(
            self,
            text=("Identitas ini ditampilkan pada kepala laporan PDF/Excel. "
                  + ("Saldo awal hanya dapat diubah oleh Admin."
                     if not self.can_edit else
                     "Saldo awal dihitung sebagai dasar saldo kas.")),
            font=ctk.CTkFont(size=12), text_color="#64748B", anchor="w",
        )
        info.pack(fill="x", padx=26, pady=(0, 12))

        # Panel identitas
        self.panel = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=10,
                                  border_width=1, border_color="#E2E8F0")
        self.panel.pack(fill="x", padx=24, pady=(0, 12))
        self.panel.grid_columnconfigure((0, 1), weight=1, uniform="f")

        self._labels: dict[str, ctk.CTkLabel] = {}
        fields = [
            ("village_name", "Nama Desa"),
            ("subdistrict", "Kecamatan"),
            ("regency", "Kabupaten / Kota"),
            ("province", "Provinsi"),
            ("address", "Alamat"),
            ("starting_balance", "Saldo Awal Kas"),
        ]
        for i, (key, label) in enumerate(fields):
            row, col = divmod(i, 2)
            cell = ctk.CTkFrame(self.panel, fg_color="transparent")
            cell.grid(row=row, column=col, sticky="nsew",
                      padx=16, pady=10)
            ctk.CTkLabel(
                cell, text=label.upper(),
                font=ctk.CTkFont(size=10, weight="bold"),
                text_color="#64748B", anchor="w",
            ).pack(fill="x")
            value = ctk.CTkLabel(
                cell, text="—",
                font=ctk.CTkFont(size=14), text_color="#1E293B",
                anchor="w", wraplength=480, justify="left",
            )
            value.pack(fill="x", pady=(3, 0))
            self._labels[key] = value

        # Catatan
        ctk.CTkLabel(
            self,
            text="Perubahan pengaturan dan saldo awal tercatat di Audit Log "
                 "(termasuk siapa dan kapan mengubahnya).",
            font=ctk.CTkFont(size=12), text_color="#94A3B8", anchor="w",
        ).pack(fill="x", padx=26)

    # ------------------------------------------------------------------ #

    def refresh(self) -> None:
        try:
            s = settings_service.get_settings(self.session)
        except AppError as exc:
            show_toast(self, exc.user_message, "error")
            return

        self._labels["village_name"].configure(
            text=s.village_name or "(belum diatur)")
        self._labels["subdistrict"].configure(
            text=s.subdistrict or "—")
        self._labels["regency"].configure(text=s.regency or "—")
        self._labels["province"].configure(text=s.province or "—")
        self._labels["address"].configure(text=s.address or "—")
        self._labels["starting_balance"].configure(
            text=format_rupiah(s.starting_balance))

    def _on_edit(self) -> None:
        try:
            s = settings_service.get_settings(self.session)
        except AppError as exc:
            show_toast(self, exc.user_message, "error")
            return

        dlg = FormDialog(
            self.winfo_toplevel(),
            title="Ubah Pengaturan Desa",
            fields=[
                {"key": "village_name", "label": "Nama Desa",
                 "type": "text", "required": True,
                 "default": s.village_name},
                {"key": "subdistrict", "label": "Kecamatan", "type": "text",
                 "default": s.subdistrict or ""},
                {"key": "regency", "label": "Kabupaten / Kota",
                 "type": "text", "default": s.regency or ""},
                {"key": "province", "label": "Provinsi", "type": "text",
                 "default": s.province or ""},
                {"key": "address", "label": "Alamat", "type": "text",
                 "default": s.address or ""},
                {"key": "starting_balance", "label": "Saldo Awal Kas (Rp)",
                 "type": "text", "required": True,
                 "default": format_rupiah(
                     s.starting_balance, with_symbol=False)},
            ],
            submit_text="Simpan",
            width=500,
        )
        self.winfo_toplevel().wait_window(dlg)
        if not dlg.result:
            return

        v = dlg.values
        balance = parse_rupiah(v["starting_balance"])
        if balance is None or balance < 0:
            show_toast(self, "Saldo awal tidak valid (angka ≥ 0)", "error")
            return

        try:
            settings_service.update_settings(
                self.session,
                village_name=v["village_name"],
                subdistrict=v["subdistrict"] or None,
                regency=v["regency"] or None,
                province=v["province"] or None,
                address=v["address"] or None,
                starting_balance=balance,
            )
            show_toast(self, "Pengaturan disimpan dan tercatat di audit log",
                       "success")
            self.refresh()
            self._notify_changed()
        except AppError as exc:
            show_toast(self, exc.user_message, "error")
