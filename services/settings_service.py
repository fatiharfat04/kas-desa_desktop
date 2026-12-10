"""
services/settings_service.py — Pengaturan identitas desa & saldo awal.

- Hanya Admin dapat mengubah (PERM_SETTINGS_MANAGE).
- Perubahan saldo awal & pengaturan tercatat di audit log.
- Saldo awal TIDAK mengubah transaksi — hanya dasar perhitungan saldo.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from core import permissions as perms
from core.auth import Session as AuthSession
from core.auth import require_session
from core.exceptions import ValidationError
from database.connection import session_scope
from database.models import VillageSettings
from services import audit_service

logger = logging.getLogger("kasdesa.settings_service")


@dataclass
class SettingsData:
    village_name: str
    subdistrict: str | None
    regency: str | None
    province: str | None
    address: str | None
    starting_balance: int


# --------------------------------------------------------------------------- #
# Gerbang onboarding (user baru)
# --------------------------------------------------------------------------- #

#: Pesan peringatan selama data desa & saldo awal belum lengkap.
ONBOARDING_HINT = (
    "Data desa belum lengkap. Lengkapi nama desa dan masukkan saldo awal "
    "pada menu Pengaturan Desa terlebih dahulu."
)

#: Kondisi baris village_settings bila belum pernah diisi (seed default).
_DEFAULT_VILLAGE_NAME = ""
_DEFAULT_STARTING_BALANCE = 0


def missing_setup_items() -> list[str]:
    """Daftar bagian onboarding yang belum diisi, mis. ['nama desa'].

    Predikat tingkat sistem (tanpa sesi/permission): hanya membaca satu
    baris `village_settings` id=1 yang memang dimiliki aplikasi, bukan
    data pribadi pengguna. Dipakai UI untuk menonaktifkan menu
    Pemasukan & Pengeluaran sampai admin melengkapinya.
    """
    with session_scope() as db:
        row = db.get(VillageSettings, 1)

    missing: list[str] = []
    if row is None or not (row.village_name or "").strip():
        missing.append("nama desa")
    if row is None or (row.starting_balance or 0) <= _DEFAULT_STARTING_BALANCE:
        missing.append("saldo awal")
    return missing


def is_onboarding_complete() -> bool:
    """True bila data desa + saldo awal sudah lengkap.

    Selama False, fitur Pemasukan & Pengeluaran dinonaktifkan di UI dan
    `transaction_service.create_transaction` menolak pembuatan transaksi.
    """
    return not missing_setup_items()


def _require_manage(sess: AuthSession | None) -> AuthSession:
    sess = sess or require_session()
    perms.require(sess, perms.PERM_SETTINGS_MANAGE)
    return sess


def _require_view(sess: AuthSession | None) -> AuthSession:
    sess = sess or require_session()
    perms.require(sess, perms.PERM_BALANCE_VIEW)
    return sess


def get_settings(sess: AuthSession | None = None) -> SettingsData:
    """Baca pengaturan desa (semua pengguna login — untuk laporan)."""
    _require_view(sess)
    with session_scope() as db:
        row = db.get(VillageSettings, 1)
        if row is None:
            return SettingsData("", None, None, None, None, 0)
        return SettingsData(
            village_name=row.village_name or "",
            subdistrict=row.subdistrict,
            regency=row.regency,
            province=row.province,
            address=row.address,
            starting_balance=row.starting_balance or 0,
        )


def update_settings(
    sess: AuthSession | None,
    *,
    village_name: str | None = None,
    subdistrict: str | None = None,
    regency: str | None = None,
    province: str | None = None,
    address: str | None = None,
    starting_balance: int | None = None,
) -> SettingsData:
    """Ubah pengaturan desa (Admin). Hanya field yang diberikan berubah."""
    actor = _require_manage(sess)

    if village_name is not None:
        village_name = village_name.strip()
        if len(village_name) > 100:
            raise ValidationError(
                "Nama desa maksimal 100 karakter.", field="village_name"
            )

    if starting_balance is not None:
        if isinstance(starting_balance, bool) or not isinstance(starting_balance, int):
            raise ValidationError(
                "Saldo awal harus berupa angka (rupiah).",
                field="starting_balance",
            )
        if starting_balance < 0:
            raise ValidationError(
                "Saldo awal tidak boleh negatif.", field="starting_balance"
            )

    with session_scope() as db:
        row = db.get(VillageSettings, 1)
        if row is None:
            row = VillageSettings(id=1)
            db.add(row)

        changes: list[str] = []
        mapping = {
            "village_name": village_name,
            "subdistrict": subdistrict,
            "regency": regency,
            "province": province,
            "address": address,
        }
        for field, value in mapping.items():
            if value is None:
                continue
            old = getattr(row, field) or ""
            if value != old:
                setattr(row, field, value)
                changes.append(field)

        if starting_balance is not None and starting_balance != row.starting_balance:
            changes.append(
                f"saldo awal {row.starting_balance:,} → {starting_balance:,}"
            )
            row.starting_balance = starting_balance

        if changes:
            audit_service.log_action(
                db,
                user_id=actor.user_id,
                action=(
                    audit_service.ACTION_UPDATE_STARTING_BALANCE
                    if starting_balance is not None
                    else audit_service.ACTION_UPDATE_SETTINGS
                ),
                description=(
                    f"Mengubah pengaturan desa: {', '.join(changes)} "
                    f"oleh {actor.username}"
                ),
                entity_type="VillageSettings",
                entity_id=1,
            )
            logger.info("Pengaturan desa diubah: %s", changes)

        return SettingsData(
            village_name=row.village_name or "",
            subdistrict=row.subdistrict,
            regency=row.regency,
            province=row.province,
            address=row.address,
            starting_balance=row.starting_balance or 0,
        )
