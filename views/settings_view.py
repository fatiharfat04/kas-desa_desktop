"""
views/settings_view.py — Pengaturan identitas desa (Admin untuk ubah).

Field: nama desa, kecamatan, kabupaten, provinsi, alamat, saldo awal.
Perubahan tercatat di audit log.
"""

from __future__ import annotations

import tkinter as tk
from typing import Callable

import customtkinter as ctk

from components.form_dialog import FormDialog
from components.logo_editor import LogoEditor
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
                 on_logo_changed: Callable[[], None] | None = None,
                 scroll_area: tk.Misc | None = None,
                 **kwargs):
        super().__init__(parent, fg_color="#F8FAFC", **kwargs)
        self.session = session
        self.on_settings_changed = on_settings_changed
        self.on_logo_changed = on_logo_changed
        self._scroll_area = scroll_area if scroll_area is not None else self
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
        self.canvas = tk.Canvas(self, bg="#F8FAFC", highlightthickness=0)
        bar = ctk.CTkScrollbar(self, command=self.canvas.yview)
        bar.pack(side="right", fill="y")
        self.canvas.configure(yscrollcommand=bar.set, yscrollincrement=8)
        self.canvas.pack(fill="both", expand=True)
        body = ctk.CTkFrame(self.canvas, fg_color="#F8FAFC", corner_radius=0)
        slot = self.canvas.create_window(0, 0, window=body, anchor="nw")
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(slot, width=e.width))
        body.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self._wheel_remainder = 0.0
        self._wheel_id = self.winfo_toplevel().bind_all(
            "<MouseWheel>", self._wheel, add="+"
        )

        header = ctk.CTkFrame(body, fg_color="transparent")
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
            body,
            text=("Identitas ini ditampilkan pada kepala laporan PDF/Excel. "
                  + ("Saldo awal hanya dapat diubah oleh Admin."
                     if not self.can_edit else
                     "Saldo awal dihitung sebagai dasar saldo kas.")),
            font=ctk.CTkFont(size=12), text_color="#64748B", anchor="w",
        )
        info.pack(fill="x", padx=26, pady=(0, 12))

        # Panel identitas
        self.panel = ctk.CTkFrame(body, fg_color="#FFFFFF", corner_radius=10,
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
            body,
            text="Perubahan pengaturan dan saldo awal tercatat di Audit Log "
                 "(termasuk siapa dan kapan mengubahnya).",
            font=ctk.CTkFont(size=12), text_color="#94A3B8", anchor="w",
        ).pack(fill="x", padx=26)

        self.logo = LogoEditor(body, self.session, self.can_edit,
                               self.on_logo_changed or self._notify_changed)
        self.logo.pack(fill="x", padx=24, pady=(20, 28))

    def _wheel(self, event):
        if not self.winfo_ismapped() or not self._contains_pointer(event):
            return

        self._wheel_remainder -= event.delta * 3 / 120
        units = int(self._wheel_remainder)
        if units:
            self._wheel_remainder -= units
            self.canvas.yview_scroll(units, "units")
        return "break"

    def _contains_pointer(self, event) -> bool:
        left, top = self._scroll_area.winfo_rootx(), self._scroll_area.winfo_rooty()
        return (
            left <= event.x_root < left + self._scroll_area.winfo_width()
            and top <= event.y_root < top + self._scroll_area.winfo_height()
        )

    def destroy(self):
        root = self.winfo_toplevel()
        if self._wheel_id is not None:
            binding_script = root.tk.call("bind", "all", "<MouseWheel>")
            retained_scripts = [
                line
                for line in str(binding_script).splitlines()
                if self._wheel_id not in line
            ]
            root.tk.call(
                "bind", "all", "<MouseWheel>", "\n".join(retained_scripts)
            )
            root.deletecommand(self._wheel_id)
            self._wheel_id = None
        super().destroy()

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
        self.logo.refresh(s)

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
