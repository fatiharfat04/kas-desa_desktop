"""
components/notification.py — Toast/notifikasi popup ringan di jendela utama.

Mendukung tipe: success (hijau), error (merah), warning (kuning),
info (biru). Selalu menyertakan teks (bukan hanya warna).
"""

from __future__ import annotations

import customtkinter as ctk

COLORS = {
    "success": {"fg": "#16A34A", "hover": "#15803D"},
    "error": {"fg": "#DC2626", "hover": "#B91C1C"},
    "warning": {"fg": "#D4A017", "hover": "#B8860B"},
    "info": {"fg": "#14532D", "hover": "#166534"},
}

ICONS = {
    "success": "BERHASIL",
    "error": "GAGAL",
    "warning": "PERINGATAN",
    "info": "INFO",
}


class Toast:
    """Notifikasi muncul otomatis dan hilang sendiri."""

    def __init__(self, parent: ctk.CTk, message: str, kind: str = "info",
                 duration_ms: int = 3500):
        self.parent = parent
        color = COLORS.get(kind, COLORS["info"])
        label_text = f"  {ICONS.get(kind, 'INFO')}  ·  {message}"

        self.widget = ctk.CTkLabel(
            parent,
            text=label_text,
            fg_color=color["fg"],
            text_color="#FFFFFF",
            corner_radius=8,
            padx=14,
            pady=10,
            font=ctk.CTkFont(size=12, weight="bold"),
            wraplength=420,
            justify="left",
        )
        # Posisi: kanan atas area konten
        self.widget.place(relx=1.0, rely=0.0, anchor="ne", x=-16, y=12)
        self.widget.after(duration_ms, self._dismiss)

    def _dismiss(self) -> None:
        try:
            self.widget.destroy()
        except Exception:
            pass


def show_toast(parent: ctk.CTk, message: str, kind: str = "info",
               duration_ms: int = 3500) -> Toast:
    """Tampilkan toast di parent."""
    return Toast(parent, message, kind, duration_ms)
