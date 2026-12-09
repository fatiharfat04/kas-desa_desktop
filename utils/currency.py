"""
utils/currency.py — Format mata uang Rupiah (integer, bukan float).

Aturan (ADR-04): nominal disimpan sebagai integer rupiah; fungsi ini
hanya untuk TAMPILAN.
"""

from __future__ import annotations

import re

RP_PREFIX = "Rp"


def format_rupiah(amount: int, with_symbol: bool = True) -> str:
    """Format integer menjadi 'Rp 1.234.567'.

    Nilai negatif ditampilkan dengan tanda minus di depan angka:
    '-Rp 1.000' atau '-1.000' sesuai with_symbol.
    """
    if amount is None:
        amount = 0
    if not isinstance(amount, int):
        try:
            amount = int(round(float(amount)))
        except (TypeError, ValueError):
            amount = 0

    negative = amount < 0
    digits = f"{abs(amount):,}".replace(",", ".")
    body = f"{RP_PREFIX} {digits}" if with_symbol else digits
    return f"-{body}" if negative else body


def parse_rupiah(text: str) -> int | None:
    """Parse teks pengguna ('Rp 1.234.567', '1.234.567', '1234567') → int.

    Mengembalikan None jika tidak dapat diparse atau mengandung karakter
    selain angka, spasi, titik, koma, dan awalan Rp.
    """
    if text is None:
        return None
    cleaned = text.strip()
    if not cleaned:
        return None

    # Buang awalan Rp (dengan atau tanpa spasi)
    cleaned = re.sub(r"^rp\s*", "", cleaned, flags=re.IGNORECASE).strip()

    # Hanya izinkan angka, titik, koma, spasi, tanda minus
    if not re.fullmatch(r"-?[\d.,\s]+", cleaned):
        return None

    cleaned = cleaned.replace(" ", "")
    # Angka Indonesia: titik = pemisah ribuan → buang
    if "." in cleaned and "," in cleaned:
        # mis. 1.234.567,89 → buang koma desimal lalu titik
        cleaned = cleaned.replace(",", "")
    cleaned = cleaned.replace(".", "").replace(",", "")

    if cleaned in ("", "-", "+"):
        return None
    try:
        return int(cleaned)
    except ValueError:
        return None


def is_valid_amount(amount) -> bool:
    """True jika amount integer > 0."""
    return isinstance(amount, int) and not isinstance(amount, bool) and amount > 0
