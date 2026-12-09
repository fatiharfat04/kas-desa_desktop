"""
core/validators.py — Validasi input bisnis (service layer).

Semua fungsi bersifat murni: menerima input → mengembalikan nilai valid
atau melempar ValidationError dengan pesan ramah.
"""

from __future__ import annotations

import datetime as dt
import re

from core.exceptions import ValidationError

# --- Username & nama -------------------------------------------------------- #

USERNAME_RE = re.compile(r"^[a-z0-9_.]{3,50}$")


def validate_username(username: str) -> str:
    if not username or not username.strip():
        raise ValidationError("Username wajib diisi.", field="username")
    username = username.strip().lower()
    if not USERNAME_RE.match(username):
        raise ValidationError(
            "Username 3-50 karakter: huruf kecil, angka, titik, atau garis bawah.",
            field="username",
        )
    return username


def validate_full_name(full_name: str) -> str:
    if not full_name or not full_name.strip():
        raise ValidationError("Nama lengkap wajib diisi.", field="full_name")
    full_name = full_name.strip()
    if len(full_name) < 2 or len(full_name) > 100:
        raise ValidationError(
            "Nama lengkap harus 2-100 karakter.", field="full_name"
        )
    return full_name


# --- Password --------------------------------------------------------------- #

MIN_PASSWORD_LENGTH = 8


def validate_new_password(password: str, username: str = "") -> str:
    """Validasi kekuatan password baru.

    Aturan: minimal 8 karakter, bukan seluruhnya angka, tidak sama dengan
    username.
    """
    if not password:
        raise ValidationError("Password wajib diisi.", field="password")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValidationError(
            f"Password minimal {MIN_PASSWORD_LENGTH} karakter.", field="password"
        )
    if password.isdigit():
        raise ValidationError(
            "Password tidak boleh hanya angka.", field="password"
        )
    if username and password.lower() == username.lower():
        raise ValidationError(
            "Password tidak boleh sama dengan username.", field="password"
        )
    return password


# --- Transaksi -------------------------------------------------------------- #


def validate_amount(amount) -> int:
    """Nominal wajib integer rupiah > 0."""
    if isinstance(amount, bool) or not isinstance(amount, int):
        raise ValidationError("Nominal harus berupa angka (rupiah).", field="amount")
    if amount <= 0:
        raise ValidationError("Nominal harus lebih besar dari nol.", field="amount")
    return amount


def validate_transaction_date(value) -> dt.date:
    """Tanggal transaksi wajib valid dan tidak di masa depan jauh."""
    if isinstance(value, dt.datetime):
        value = value.date()
    if not isinstance(value, dt.date):
        raise ValidationError("Tanggal transaksi tidak valid.", field="transaction_date")
    if value > dt.date.today():
        raise ValidationError(
            "Tanggal transaksi tidak boleh di masa depan.",
            field="transaction_date",
        )
    if value.year < 2000:
        raise ValidationError(
            "Tanggal transaksi terlalu lama (minimal tahun 2000).",
            field="transaction_date",
        )
    return value


def validate_required(value: str, label: str, field: str, max_len: int = 255) -> str:
    if value is None or not str(value).strip():
        raise ValidationError(f"{label} wajib diisi.", field=field)
    value = str(value).strip()
    if len(value) > max_len:
        raise ValidationError(
            f"{label} maksimal {max_len} karakter.", field=field
        )
    return value


def validate_optional(value: str | None, label: str, field: str, max_len: int = 255) -> str | None:
    if value is None or not str(value).strip():
        return None
    value = str(value).strip()
    if len(value) > max_len:
        raise ValidationError(
            f"{label} maksimal {max_len} karakter.", field=field
        )
    return value


def validate_date_range(start: dt.date, end: dt.date) -> tuple[dt.date, dt.date]:
    if start > end:
        raise ValidationError(
            "Tanggal awal tidak boleh melebihi tanggal akhir.",
            field="date_range",
        )
    return start, end


def validate_category_name(name: str) -> str:
    if not name or not name.strip():
        raise ValidationError("Nama kategori wajib diisi.", field="name")
    name = name.strip()
    if len(name) > 80:
        raise ValidationError("Nama kategori maksimal 80 karakter.", field="name")
    return name
