"""
utils/date_format.py — Format dan parsing tanggal gaya Indonesia.

Aturan:
- Tampilan tanggal Indonesia: dd/MM/yyyy dan gaya panjang
  '12 Desember 2026'.
- Zona waktu mengikuti zona lokal sistem (konsisten untuk seluruh app).
"""

from __future__ import annotations

import datetime as dt

BULAN_INDONESIA = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
]

BULAN_SINGKAT = [
    "Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
    "Jul", "Agu", "Sep", "Okt", "Nov", "Des",
]


def today() -> dt.date:
    """Tanggal hari ini (zona waktu lokal)."""
    return dt.date.today()


def now() -> dt.datetime:
    """Waktu sekarang (zona waktu lokal)."""
    return dt.datetime.now()


def format_date(value: dt.date | dt.datetime | None) -> str:
    """Format tanggal → 'dd/MM/yyyy'. None → ''. """
    if value is None:
        return ""
    if isinstance(value, dt.datetime):
        value = value.date()
    return value.strftime("%d/%m/%y".replace("%y", "%Y"))


def format_date_id(value: dt.date | dt.datetime | None) -> str:
    """Format panjang Indonesia → '12 Desember 2026'. None → ''. """
    if value is None:
        return ""
    if isinstance(value, dt.datetime):
        value = value.date()
    return f"{value.day} {BULAN_INDONESIA[value.month - 1]} {value.year}"


def format_datetime(value: dt.datetime | dt.date | None) -> str:
    """Format datetime → 'dd/MM/yyyy HH:MM'. None → ''. """
    if value is None:
        return ""
    if isinstance(value, dt.date) and not isinstance(value, dt.datetime):
        return format_date(value)
    return value.strftime("%d/%m/%Y %H:%M")


def format_month_id(year: int, month: int) -> str:
    """Nama bulan panjang → 'Desember 2026'."""
    return f"{BULAN_INDONESIA[month - 1]} {year}"


def parse_date(text: str) -> dt.date | None:
    """Parsing tanggal dari input pengguna.

    Menerima: 'dd/mm/yyyy', 'dd-mm-yyyy', 'dd/mm/yy', 'yyyy-mm-dd'.
    Mengembalikan None jika gagal atau tanggal tidak valid.
    """
    if not text or not text.strip():
        return None
    text = text.strip()
    for fmt in ("%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y", "%Y-%m-%d", "%d %m %Y"):
        try:
            return dt.datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def month_range(year: int, month: int) -> tuple[dt.date, dt.date]:
    """Rentang (awal, akhir) bulan berjalan."""
    first = dt.date(year, month, 1)
    if month == 12:
        last = dt.date(year, 12, 31)
    else:
        last = dt.date(year, month + 1, 1) - dt.timedelta(days=1)
    return first, last


def last_n_months(n: int, from_date: dt.date | None = None) -> list[tuple[int, int]]:
    """Daftar (tahun, bulan) untuk n bulan terakhir hingga from_date."""
    ref = from_date or today()
    result = []
    y, m = ref.year, ref.month
    for _ in range(n):
        result.append((y, m))
        m -= 1
        if m == 0:
            m, y = 12, y - 1
    result.reverse()
    return result
