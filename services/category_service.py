"""
services/category_service.py — Manajemen kategori transaksi.

Aturan:
- Semua pengguna login dapat MELIHAT kategori (untuk form transaksi).
- Hanya Admin dapat menambah/mengubah/mengaktifkan (PERM_CATEGORY_MANAGE).
- Kategori terpakai TIDAK dihapus fisik → hanya aktif/nonaktif.
- Nama unik per tipe transaksi.
"""

from __future__ import annotations

import logging

from sqlalchemy import func, select

from core import permissions as perms
from core.auth import Session as AuthSession
from core.auth import require_session
from core.exceptions import BusinessRuleError, ConflictError, NotFoundError
from core.validators import validate_category_name
from database.connection import session_scope
from database.models import TX_TYPES, Category, Transaction
from services import audit_service

logger = logging.getLogger("kasdesa.category_service")


def _require_view(sess: AuthSession | None) -> AuthSession:
    sess = sess or require_session()
    perms.require(sess, perms.PERM_CATEGORY_VIEW)
    return sess


def _require_manage(sess: AuthSession | None) -> AuthSession:
    sess = sess or require_session()
    perms.require(sess, perms.PERM_CATEGORY_MANAGE)
    return sess


def _validate_type(transaction_type: str) -> str:
    tt = (transaction_type or "").strip().upper()
    if tt not in TX_TYPES:
        raise ValueError(
            f"Tipe transaksi tidak valid: '{transaction_type}'. "
            f"Pilihan: {', '.join(TX_TYPES)}"
        )
    return tt


# --------------------------------------------------------------------------- #
# Operasi
# --------------------------------------------------------------------------- #

def list_categories(
    sess: AuthSession | None = None,
    transaction_type: str | None = None,
    include_inactive: bool = False,
    active_only: bool = False,
) -> list[Category]:
    """Daftar kategori. default: semua (aktif+nonaktif) untuk riwayat."""
    _require_view(sess)
    with session_scope() as db:
        stmt = select(Category)
        if transaction_type:
            stmt = stmt.where(
                Category.transaction_type == _validate_type(transaction_type)
            )
        if active_only or not include_inactive:
            # active_only=True dipakai form transaksi
            if active_only:
                stmt = stmt.where(Category.is_active.is_(True))
        stmt = stmt.order_by(Category.transaction_type, Category.name)
        cats = list(db.execute(stmt).scalars().all())
        for c in cats:
            db.expunge(c)
        return cats


def get_category(sess: AuthSession | None, category_id: int) -> Category:
    _require_view(sess)
    with session_scope() as db:
        cat = db.get(Category, category_id)
        if cat is None:
            raise NotFoundError("Kategori tidak ditemukan.")
        db.expunge(cat)
        return cat


def create_category(
    sess: AuthSession | None,
    name: str,
    transaction_type: str,
    description: str | None = None,
) -> Category:
    actor = _require_manage(sess)
    name = validate_category_name(name)
    tt = _validate_type(transaction_type)

    with session_scope() as db:
        exists = db.execute(
            select(Category.id).where(
                Category.name == name, Category.transaction_type == tt
            )
        ).first()
        if exists:
            raise ConflictError(
                f"Kategori '{name}' untuk tipe {tt} sudah ada."
            )

        cat = Category(
            name=name, transaction_type=tt, description=description, is_active=True
        )
        db.add(cat)
        db.flush()
        audit_service.log_action(
            db,
            user_id=actor.user_id,
            action=audit_service.ACTION_CREATE_CATEGORY,
            description=f"Membuat kategori '{name}' ({tt})",
            entity_type="Category",
            entity_id=cat.id,
        )
        db.expunge(cat)
        logger.info("Kategori '%s' dibuat oleh %s", name, actor.username)
        return cat


def update_category(
    sess: AuthSession | None,
    category_id: int,
    *,
    name: str | None = None,
    description: str | None = None,
) -> Category:
    actor = _require_manage(sess)

    with session_scope() as db:
        cat = db.get(Category, category_id)
        if cat is None:
            raise NotFoundError("Kategori tidak ditemukan.")

        changes: list[str] = []
        if name is not None:
            new_name = validate_category_name(name)
            if new_name != cat.name:
                exists = db.execute(
                    select(Category.id).where(
                        Category.name == new_name,
                        Category.transaction_type == cat.transaction_type,
                        Category.id != cat.id,
                    )
                ).first()
                if exists:
                    raise ConflictError(
                        f"Kategori '{new_name}' sudah ada untuk tipe "
                        f"{cat.transaction_type}."
                    )
                changes.append(f"nama '{cat.name}' → '{new_name}'")
                cat.name = new_name
        if description is not None and description != cat.description:
            changes.append("deskripsi diubah")
            cat.description = description

        if changes:
            audit_service.log_action(
                db,
                user_id=actor.user_id,
                action=audit_service.ACTION_UPDATE_CATEGORY,
                description=f"Mengubah kategori #{cat.id}: " + ", ".join(changes),
                entity_type="Category",
                entity_id=cat.id,
            )
        db.flush()  # simpan perubahan sebelum objek dilepas dari session
        db.expunge(cat)
        return cat


def set_active_category(
    sess: AuthSession | None, category_id: int, active: bool
) -> Category:
    """Aktif/nonaktifkan kategori (TIDAK PERNAH menghapus fisik)."""
    actor = _require_manage(sess)

    with session_scope() as db:
        cat = db.get(Category, category_id)
        if cat is None:
            raise NotFoundError("Kategori tidak ditemukan.")
        if cat.is_active == active:
            return cat

        cat.is_active = active
        audit_service.log_action(
            db,
            user_id=actor.user_id,
            action=audit_service.ACTION_UPDATE_CATEGORY,
            description=(
                f"{'Mengaktifkan' if active else 'Menonaktifkan'} "
                f"kategori '{cat.name}'"
            ),
            entity_type="Category",
            entity_id=cat.id,
        )
        db.flush()  # simpan perubahan sebelum objek dilepas dari session
        db.expunge(cat)
        logger.info("Kategori #%s active=%s oleh %s",
                    category_id, active, actor.username)
        return cat


def delete_category(sess: AuthSession | None, category_id: int) -> None:
    """Hapus fisik HANYA bila belum pernah dipakai.

    Jika sudah dipakai → BusinessRuleError (gunakan nonaktifkan).
    """
    actor = _require_manage(sess)

    with session_scope() as db:
        cat = db.get(Category, category_id)
        if cat is None:
            raise NotFoundError("Kategori tidak ditemukan.")

        used = db.execute(
            select(func.count(Transaction.id)).where(
                Transaction.category_id == category_id
            )
        ).scalar()
        if used:
            raise BusinessRuleError(
                f"Kategori '{cat.name}' sudah digunakan {used} transaksi. "
                "Nonaktifkan saja agar histori tetap utuh."
            )

        audit_service.log_action(
            db,
            user_id=actor.user_id,
            action=audit_service.ACTION_UPDATE_CATEGORY,
            description=f"Menghapus kategori '{cat.name}' (belum terpakai)",
            entity_type="Category",
            entity_id=cat.id,
        )
        db.delete(cat)
        logger.info("Kategori '%s' dihapus oleh %s", cat.name, actor.username)


def count_transactions(sess: AuthSession | None, category_id: int) -> int:
    """Jumlah transaksi yang memakai kategori (untuk UI)."""
    _require_view(sess)
    with session_scope() as db:
        return (
            db.execute(
                select(func.count(Transaction.id)).where(
                    Transaction.category_id == category_id
                )
            ).scalar()
            or 0
        )
