"""
core/exceptions.py — Exception khusus bisnis aplikasi.

Dipakai service layer; UI menangkap exception ini dan menampilkan pesan
ramah, sementara detail teknis masuk log (tanpa secret).
"""

from __future__ import annotations


class AppError(Exception):
    """Base class untuk semua error bisnis aplikasi."""

    #: Pesan yang aman ditampilkan ke pengguna.
    user_message = "Terjadi kesalahan. Silakan coba lagi."


class AuthError(AppError):
    """Kegagalan autentikasi (login/password)."""

    user_message = "Username atau password salah."


class PermissionDeniedError(AppError):
    """Pengguna tidak memiliki hak akses untuk operasi."""

    user_message = "Anda tidak memiliki hak akses untuk melakukan aksi ini."


class ValidationError(AppError):
    """Validasi input bisnis gagal."""

    def __init__(self, message: str | None = None, field: str | None = None):
        self.field = field
        super().__init__(message or self.user_message)
        if message:
            self.user_message = message


class NotFoundError(AppError):
    """Data yang diminta tidak ditemukan."""

    user_message = "Data tidak ditemukan."


class ConflictError(AppError):
    """Pelanggaran unique constraint / duplikasi data."""

    user_message = "Data sudah ada dan tidak boleh duplikat."


class InsufficientBalanceError(AppError):
    """Pengeluaran melebihi saldo tersedia."""

    user_message = "Saldo tidak mencukupi untuk transaksi ini."


class BusinessRuleError(AppError):
    """Pelanggaran aturan bisnis lain (kategori terpakai, dsb.)."""

    user_message = "Aksi tidak dapat dilakukan karena melanggar aturan aplikasi."

    def __init__(self, message: str | None = None):
        super().__init__(message or self.user_message)
        if message:
            # Pesan spesifik aman ditampilkan ke pengguna (tanpa secret).
            self.user_message = message


class DatabaseError(AppError):
    """Kegagalan operasi database (commit/rollback)."""

    user_message = "Terjadi kesalahan pada database. Perubahan dibatalkan."
