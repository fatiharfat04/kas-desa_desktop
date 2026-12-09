"""
theme.py — Design tokens terpusat: warna, tipografi, dimensi, dan lambang.

Dibuat mengikuti struktur `contoh-aplikasi/python_app/theme.py` supaya
seluruh UI memakai SATU sumber kebenaran tampilan, bukan literal warna
yang tersebar di tiap file.

Pemakaian:
    from theme import COLORS, FONTS, LAYOUT
    ctk.CTkLabel(..., text_color=COLORS["text"], font=FONTS["h2"])
"""

from __future__ import annotations

from pathlib import Path

import customtkinter as ctk
from PIL import Image, ImageDraw

from utils.currency import format_rupiah  # noqa: F401  (dipakai ulang UI)

# --- Warna (design tokens) ------------------------------------------------- #

COLORS = {
    # Hijau utama — sidebar, tombol aksi, aksen teks
    "primary": "#14532D",
    "primary_hover": "#166534",
    "primary_active": "#1E6B3B",      # item sidebar aktif
    "primary_dark": "#0F3F22",        # latar lambang / bayangan sidebar
    "primary_soft": "#DCFCE7",        # latar lembut hijau
    "primary_soft_text": "#BBF7D0",   # teks sekunder di atas hijau

    # Hijau emerald — pemasukan & sukses
    "secondary": "#16A34A",
    "secondary_hover": "#15803D",
    "secondary_soft": "#ECFDF5",

    # Netral
    "background": "#F8FAFC",          # latar kerja
    "card": "#FFFFFF",                # kartu putih
    "border": "#E2E8F0",              # garis tepi 1px
    "border_strong": "#CBD5E1",
    "text": "#1E293B",
    "text_muted": "#64748B",
    "text_faint": "#94A3B8",
    "white": "#FFFFFF",

    # Aksen emas — lambang desa & penanda penting
    "accent": "#D4A017",
    "accent_hover": "#B8860B",
    "accent_soft": "#FEF9C3",
    "accent_text": "#B4830A",

    # Lencana ikon kartu KPI (warna utama diencerkan di atas putih)
    "badge_primary": "#E8EEEA",
    "badge_secondary": "#E8F6ED",
    "badge_danger": "#FCE9E9",
    "badge_accent": "#F9F1DC",

    # Merah — pengeluaran, pembatalan, logout
    "danger": "#DC2626",
    "danger_hover": "#B91C1C",
    "danger_soft": "#FEF2F2",
    "danger_text": "#FECACA",         # teks logout di atas sidebar

    # Tabel
    "table_header": "#F1F5F9",
    "table_header_text": "#475569",
    "table_stripe": "#F8FAFC",
    "table_selected": "#DCFCE7",
}

# --- Dimensi --------------------------------------------------------------- #

LAYOUT = {
    "window_width": 1366,
    "window_height": 768,
    "window_min_width": 1366,
    "window_min_height": 768,
    "sidebar_width": 230,
    "topbar_height": 58,
    "login_width": 460,
    # Cukup untuk mode "Buat Admin Awal" (4 field) tanpa kartu terpotong
    "login_height": 720,
    "card_radius": 8,
    "panel_radius": 10,
    "control_radius": 6,
    "pad_outer": 24,
    "pad_inner": 14,
    "menu_item_height": 38,
    "table_row_height": 28,
}

# --- Tipografi (Segoe UI) --------------------------------------------------- #

FONTS = {
    "family": "Segoe UI",
    "h1": ("Segoe UI", 18, "bold"),     # judul di topbar
    "h2": ("Segoe UI", 16, "bold"),     # judul halaman
    "h3": ("Segoe UI", 13, "bold"),     # judul kartu / panel
    "h4": ("Segoe UI", 12, "bold"),
    "kpi_value": ("Segoe UI", 19, "bold"),
    "body": ("Segoe UI", 12),
    "body_bold": ("Segoe UI", 12, "bold"),
    "small": ("Segoe UI", 11),
    "small_bold": ("Segoe UI", 11, "bold"),
    "tiny": ("Segoe UI", 10),
    "tiny_bold": ("Segoe UI", 10, "bold"),
}


def panel(parent, **kwargs) -> ctk.CTkFrame:
    """Kartu putih standar (latar + garis tepi) sesuai acuan."""
    kwargs.setdefault("fg_color", COLORS["card"])
    kwargs.setdefault("corner_radius", LAYOUT["panel_radius"])
    kwargs.setdefault("border_width", 1)
    kwargs.setdefault("border_color", COLORS["border"])
    return ctk.CTkFrame(parent, **kwargs)


# --- Lambang desa ---------------------------------------------------------- #

# Cache HANYA citra PIL (bebas dari interpreter Tk). CTkImage TIDAK boleh
# di-cache lintas jendela: PhotoImage-nya terikat root Tk yang sudah
# dimusnahkan → _tkinter.TclError: image "pyimageN" doesn't exist.
_PIL_CACHE: dict[str, Image.Image] = {}


def create_emblem_image(size: tuple[int, int] = (40, 40)) -> ctk.CTkImage:
    """Lambang desa (assets/emblem.jpg) dengan fallback gambar sederhana.

    Berkas aset boleh tidak ada (mis. build tanpa data) — aplikasi tetap
    jalan memakai lambang hasil gambar PIL.
    """
    pil_img = _load_emblem_pil()
    if pil_img.size != tuple(size):
        pil_img = pil_img.resize(size, Image.Resampling.LANCZOS)

    # Salinan segar per pemakaian (state CTkImage melekat pada root Tk)
    return ctk.CTkImage(light_image=pil_img.copy(), size=size)


def _load_emblem_pil() -> Image.Image:
    cached = _PIL_CACHE.get("emblem")
    if cached is not None:
        return cached

    asset = _find_asset("emblem.jpg")
    pil_img = None
    if asset is not None:
        try:
            pil_img = Image.open(asset).convert("RGBA")
        except Exception:
            pil_img = None

    if pil_img is None:
        pil_img = Image.new("RGBA", (64, 64), (20, 83, 45, 255))
        draw = ImageDraw.Draw(pil_img)
        draw.ellipse((3, 3, 60, 60), outline="#D4A017", width=4)
        draw.polygon([(19, 40), (32, 18), (45, 40)], fill="#D4A017")

    _PIL_CACHE["emblem"] = pil_img
    return pil_img


def _find_asset(name: str) -> Path | None:
    """Cari aset di folder assets/ — berlaku untuk dev maupun build PyInstaller."""
    here = Path(__file__).resolve().parent
    candidates = [here / "assets" / name]
    import sys

    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(Path(meipass) / "assets" / name)
    for path in candidates:
        if path.exists():
            return path
    return None
