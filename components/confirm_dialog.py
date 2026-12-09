"""
components/confirm_dialog.py — Dialog konfirmasi aksi penting.

Mengembalikan True bila pengguna menekan "Ya".
"""

from __future__ import annotations

import customtkinter as ctk

from components.notification import COLORS  # noqa: F401 (konsistensi warna)


class ConfirmDialog(ctk.CTkToplevel):
    """Dialog modal sederhana: judul, pesan, tombol Ya/Batal."""

    def __init__(
        self,
        parent,
        title: str = "Konfirmasi",
        message: str = "Apakah Anda yakin?",
        confirm_text: str = "Ya",
        cancel_text: str = "Batal",
        danger: bool = False,
    ):
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.result = False

        width = 420
        height = 170
        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - width) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - height) // 2
        self.geometry(f"{width}x{height}+{max(x, 0)}+{max(y, 0)}")

        ctk.CTkLabel(
            self,
            text=title,
            font=ctk.CTkFont(size=15, weight="bold"),
        ).pack(padx=24, pady=(20, 6), anchor="w")

        ctk.CTkLabel(
            self,
            text=message,
            font=ctk.CTkFont(size=13),
            text_color="#64748B",
            wraplength=370,
            justify="left",
        ).pack(padx=24, pady=(0, 16), anchor="w")

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(side="bottom", padx=24, pady=(0, 18), fill="x")

        cancel_btn = ctk.CTkButton(
            btn_row,
            text=cancel_text,
            width=100,
            fg_color="#E2E8F0",
            text_color="#1E293B",
            hover_color="#CBD5E1",
            command=self._on_cancel,
        )
        cancel_btn.pack(side="right", padx=(8, 0))

        confirm_btn = ctk.CTkButton(
            btn_row,
            text=confirm_text,
            width=100,
            fg_color="#DC2626" if danger else "#14532D",
            hover_color="#B91C1C" if danger else "#166534",
            command=self._on_confirm,
        )
        confirm_btn.pack(side="right")

        self.protocol("WM_DELETE_WINDOW", self._on_cancel)
        self.bind("<Escape>", lambda _e: self._on_cancel())
        self.after(50, confirm_btn.focus_set)

    def _on_confirm(self) -> None:
        self.result = True
        self.destroy()

    def _on_cancel(self) -> None:
        self.result = False
        self.destroy()


def ask_confirm(parent, title: str, message: str, *,
                confirm_text: str = "Ya", danger: bool = False) -> bool:
    """Buka dialog konfirmasi dan tunggu hasilnya (blocking)."""
    dialog = ConfirmDialog(
        parent, title=title, message=message,
        confirm_text=confirm_text, danger=danger,
    )
    parent.wait_window(dialog)
    return dialog.result
