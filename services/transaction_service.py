"""
services/transaction_service.py — CRUD pemasukan & pengeluaran.

Aturan bisnis yang ditegakkan di sini (service layer):
- Nominal integer > 0, tanggal valid, kategori aktif & sesuai tipe.
- Kode transaksi unik (IN/EXP-YYYYMMDD-XXXX).
- Pengeluaran tidak boleh membuat saldo negatif.
- Operasi atomik (satu transaksi DB) + audit log untuk setiap perubahan.
- Hapus = VOID (soft) agar histori & rekonsiliasi terjaga (ADR-02).
"""

from __future__ import annotations

import datetime as dt
import logging
from typing import Sequence

from sqlalchemy import case, func, select
from sqlalchemy.orm import joinedload

from core import permissions as perms
from core.auth import Session as AuthSession
from core.auth import require_session
from core.exceptions import (
    BusinessRuleError,
    InsufficientBalanceError,
    NotFoundError,
    ValidationError,
)
from core.validators import (
    validate_amount,
    validate_optional,
    validate_required,
    validate_transaction_date,
)
from database.connection import session_scope
from services import settings_service
from database.models import (
    TX_ACTIVE,
    TX_EXPENSE,
    TX_INCOME,
    TX_TYPES,
    TX_VOID,
    Category,
    Transaction,
    VillageSettings,
)
from services import audit_service

logger = logging.getLogger("kasdesa.transaction")

PAYMENT_METHODS = ("Tunai", "Transfer", "Giro", "Lainnya")


# --------------------------------------------------------------------------- #
# Helper
# --------------------------------------------------------------------------- #

def _require(sess: AuthSession | None, perm: str) -> AuthSession:
    sess = sess or require_session()
    perms.require(sess, perm)
    return sess


def _validate_type(transaction_type: str) -> str:
    tt = (transaction_type or "").strip().upper()
    if tt not in TX_TYPES:
        raise ValidationError(
            f"Tipe transaksi tidak valid: '{transaction_type}'."
        )
    return tt


def _get_category(db, category_id, transaction_type: str) -> Category:
    cat = db.get(Category, category_id)
    if cat is None:
        raise ValidationError("Kategori tidak ditemukan.", field="category_id")
    if cat.transaction_type != transaction_type:
        raise ValidationError(
            f"Kategori '{cat.name}' tidak cocok untuk transaksi "
            f"{transaction_type}.",
            field="category_id",
        )
    if not cat.is_active:
        raise ValidationError(
            f"Kategori '{cat.name}' sedang nonaktif. Pilih kategori lain.",
            field="category_id",
        )
    return cat


def _current_balance(db, exclude_tx_id: int | None = None) -> int:
    """Saldo aktif saat ini (untuk cek saldo negatif)."""
    row = db.get(VillageSettings, 1)
    starting = int(row.starting_balance) if row and row.starting_balance else 0

    income_expr = func.coalesce(
        func.sum(case(
            (Transaction.transaction_type == TX_INCOME, Transaction.amount),
            else_=0,
        )),
        0,
    )
    expense_expr = func.coalesce(
        func.sum(case(
            (Transaction.transaction_type == TX_EXPENSE, Transaction.amount),
            else_=0,
        )),
        0,
    )
    stmt = select(income_expr, expense_expr).where(
        Transaction.status == TX_ACTIVE
    )
    if exclude_tx_id is not None:
        stmt = stmt.where(Transaction.id != exclude_tx_id)
    inc, exp = db.execute(stmt).one()
    return starting + int(inc) - int(exp)


def _generate_code(db, transaction_type: str, date: dt.date) -> str:
    """Kode unik: IN/EXP-YYYYMMDD-XXXX (urut per hari)."""
    prefix = "IN" if transaction_type == TX_INCOME else "EXP"
    day = date.strftime("%Y%m%d")

    like = f"{prefix}-{day}-%"
    count = db.execute(
        select(func.count(Transaction.id)).where(
            Transaction.transaction_code.like(like)
        )
    ).scalar() or 0

    for seq in range(count + 1, count + 500):
        code = f"{prefix}-{day}-{seq:04d}"
        exists = db.execute(
            select(Transaction.id).where(
                Transaction.transaction_code == code
            )
        ).first()
        if not exists:
            return code

    # Fallback (sangat jarang): pakai timestamp
    stamp = dt.datetime.now().strftime("%H%M%S")
    return f"{prefix}-{day}-T{stamp}"


# --------------------------------------------------------------------------- #
# Validasi input gabungan
# --------------------------------------------------------------------------- #

def _validate_input(values: dict, transaction_type: str) -> dict:
    tt = _validate_type(transaction_type)

    amount = values.get("amount")
    if isinstance(amount, str):
        from utils.currency import parse_rupiah

        amount = parse_rupiah(amount)
        if amount is None:
            raise ValidationError("Nominal tidak valid.", field="amount")
    amount = validate_amount(amount)

    tx_date = values.get("transaction_date")
    if isinstance(tx_date, str):
        from utils.date_format import parse_date

        parsed = parse_date(tx_date)
        if parsed is None:
            raise ValidationError(
                "Tanggal transaksi tidak valid (dd/mm/yyyy).",
                field="transaction_date",
            )
        tx_date = parsed
    tx_date = validate_transaction_date(tx_date)

    category_id = values.get("category_id")
    if isinstance(category_id, str):
        try:
            category_id = int(category_id)
        except ValueError:
            raise ValidationError("Kategori tidak valid.", field="category_id")
    if not isinstance(category_id, int) or category_id <= 0:
        raise ValidationError("Kategori wajib dipilih.", field="category_id")

    source = validate_required(
        values.get("source_or_recipient"),
        "Sumber pemasukan" if tt == TX_INCOME else "Penerima pengeluaran",
        "source_or_recipient", 120,
    )
    description = validate_optional(
        values.get("description"), "Keterangan", "description", 255
    )
    payment_method = validate_optional(
        values.get("payment_method"), "Metode pembayaran",
        "payment_method", 30,
    )
    receipt_number = validate_optional(
        values.get("receipt_number"), "Nomor bukti", "receipt_number", 50
    )

    return {
        "transaction_type": tt,
        "amount": amount,
        "transaction_date": tx_date,
        "category_id": category_id,
        "source_or_recipient": source,
        "description": description,
        "payment_method": payment_method,
        "receipt_number": receipt_number,
    }


# --------------------------------------------------------------------------- #
# Operasi
# --------------------------------------------------------------------------- #

def create_transaction(
    sess: AuthSession | None, values: dict, transaction_type: str
) -> Transaction:
    """Buat transaksi baru (atomik + audit)."""
    actor = _require(sess, perms.PERM_TRANSACTION_CREATE)

    # Gerbang onboarding: user baru harus melengkapi data desa + saldo awal
    # sebelum fitur Pemasukan & Pengeluaran dapat dipakai.
    if not settings_service.is_onboarding_complete():
        raise BusinessRuleError(settings_service.ONBOARDING_HINT)

    data = _validate_input(values, transaction_type)

    with session_scope() as db:
        _get_category(db, data["category_id"], data["transaction_type"])

        # Cek saldo bila pengeluaran
        if data["transaction_type"] == TX_EXPENSE:
            balance = _current_balance(db)
            if balance - data["amount"] < 0:
                raise InsufficientBalanceError(
                    f"Saldo tidak mencukupi. Saldo saat ini "
                    f"Rp {balance:,}, pengeluaran Rp {data['amount']:,}."
                )

        code = _generate_code(db, data["transaction_type"],
                              data["transaction_date"])

        tx = Transaction(
            transaction_code=code,
            created_by=actor.user_id,
            updated_by=actor.user_id,
            status=TX_ACTIVE,
            **data,
        )
        db.add(tx)
        db.flush()

        jenis = "pemasukan" if data["transaction_type"] == TX_INCOME else "pengeluaran"
        audit_service.log_action(
            db,
            user_id=actor.user_id,
            action=audit_service.ACTION_CREATE_TRANSACTION,
            description=(
                f"Membuat {jenis} {code} senilai "
                f"Rp {data['amount']:,} oleh {actor.username}"
            ),
            entity_type="Transaction",
            entity_id=tx.id,
        )
        db.expunge(tx)
        logger.info("Transaksi %s dibuat oleh %s", code, actor.username)
        return tx


def update_transaction(
    sess: AuthSession | None, tx_id: int, values: dict
) -> Transaction:
    """Ubah transaksi (hanya yang masih ACTIVE) + audit."""
    actor = _require(sess, perms.PERM_TRANSACTION_EDIT)

    with session_scope() as db:
        tx = db.get(Transaction, tx_id)
        if tx is None:
            raise NotFoundError("Transaksi tidak ditemukan.")
        if tx.status != TX_ACTIVE:
            raise BusinessRuleError(
                "Transaksi yang sudah dibatalkan tidak dapat diubah."
            )

        old = {
            "amount": tx.amount,
            "date": tx.transaction_date,
            "category_id": tx.category_id,
            "type": tx.transaction_type,
        }
        old_code = tx.transaction_code

        data = _validate_input(values, tx.transaction_type)
        _get_category(db, data["category_id"], data["transaction_type"])

        if data["transaction_type"] == TX_EXPENSE:
            balance = _current_balance(db, exclude_tx_id=tx_id)
            if balance - data["amount"] < 0:
                raise InsufficientBalanceError(
                    "Perubahan ini membuat saldo menjadi negatif. "
                    "Kurangi nominal pengeluaran."
                )

        changes: list[str] = []
        if data["amount"] != old["amount"]:
            changes.append(f"nominal Rp {old['amount']:,} → Rp {data['amount']:,}")
        if data["transaction_date"] != old["date"]:
            changes.append(
                f"tanggal {old['date']:%d/%m/%Y} → "
                f"{data['transaction_date']:%d/%m/%Y}"
            )
        if data["category_id"] != old["category_id"]:
            changes.append("kategori diubah")

        for field, value in data.items():
            setattr(tx, field, value)
        tx.updated_by = actor.user_id

        if changes:
            audit_service.log_action(
                db,
                user_id=actor.user_id,
                action=audit_service.ACTION_UPDATE_TRANSACTION,
                description=(
                    f"Mengubah transaksi {old_code}: " + ", ".join(changes)
                    + f" oleh {actor.username}"
                ),
                entity_type="Transaction",
                entity_id=tx.id,
            )
            logger.info("Transaksi %s diubah oleh %s", old_code, actor.username)

        # Flush dulu: perubahan harus masuk transaksi SEBELUM objek
        # dilepas dari session (expunge membuang perubahan yang belum flush).
        db.flush()
        db.expunge(tx)
        return tx


def void_transaction(sess: AuthSession | None, tx_id: int,
                     reason: str = "") -> None:
    """Batalkan (VOID) transaksi — tidak menghapus fisik (ADR-02)."""
    actor = _require(sess, perms.PERM_TRANSACTION_DELETE)

    with session_scope() as db:
        tx = db.get(Transaction, tx_id)
        if tx is None:
            raise NotFoundError("Transaksi tidak ditemukan.")
        if tx.status == TX_VOID:
            raise BusinessRuleError("Transaksi sudah dibatalkan sebelumnya.")

        code, amount, ttype = tx.transaction_code, tx.amount, tx.transaction_type
        tx.status = TX_VOID
        tx.updated_by = actor.user_id

        suffix = f" — alasan: {reason.strip()}" if reason.strip() else ""
        audit_service.log_action(
            db,
            user_id=actor.user_id,
            action=audit_service.ACTION_VOID_TRANSACTION,
            description=(
                f"Membatalkan transaksi {code} "
                f"(Rp {amount:,}) oleh {actor.username}{suffix}"
            ),
            entity_type="Transaction",
            entity_id=tx.id,
        )
        logger.info("Transaksi %s di-VOID oleh %s", code, actor.username)


def restore_transaction(sess: AuthSession | None, tx_id: int) -> None:
    """Kembalikan transaksi VOID → ACTIVE (Admin/Bendahara dengan hak edit)."""
    actor = _require(sess, perms.PERM_TRANSACTION_EDIT)

    with session_scope() as db:
        tx = db.get(Transaction, tx_id)
        if tx is None:
            raise NotFoundError("Transaksi tidak ditemukan.")
        if tx.status == TX_ACTIVE:
            raise BusinessRuleError("Transaksi sudah aktif.")

        # Pastikan pengembalian tidak membuat saldo negatif
        if tx.transaction_type == TX_EXPENSE:
            balance = _current_balance(db)
            if balance - tx.amount < 0:
                raise InsufficientBalanceError(
                    "Saldo tidak mencukupi untuk mengaktifkan kembali "
                    "pengeluaran ini."
                )

        tx.status = TX_ACTIVE
        tx.updated_by = actor.user_id
        audit_service.log_action(
            db,
            user_id=actor.user_id,
            action=audit_service.ACTION_UPDATE_TRANSACTION,
            description=(
                f"Mengaktifkan kembali transaksi {tx.transaction_code} "
                f"oleh {actor.username}"
            ),
            entity_type="Transaction",
            entity_id=tx.id,
        )


def get_transaction(sess: AuthSession | None, tx_id: int) -> Transaction:
    _require(sess, perms.PERM_TRANSACTION_VIEW)
    with session_scope() as db:
        tx = db.execute(
            select(Transaction)
            .options(joinedload(Transaction.category),
                     joinedload(Transaction.creator))
            .where(Transaction.id == tx_id)
        ).unique().scalar_one_or_none()
        if tx is None:
            raise NotFoundError("Transaksi tidak ditemukan.")
        db.expunge(tx)
        return tx


def list_transactions(
    sess: AuthSession | None,
    transaction_type: str,
    *,
    start: dt.date | None = None,
    end: dt.date | None = None,
    category_id: int | None = None,
    search: str | None = None,
    status: str | None = None,
    order: str = "date_desc",
    limit: int | None = None,
    offset: int = 0,
) -> tuple[list[Transaction], int]:
    """Daftar transaksi + total (untuk pagination).

    `transaction_type` menerima "INCOME" / "EXPENSE", atau "ALL" untuk
    mengambil kedua tipe sekaligus (halaman Transaksi gabungan).

    Mengembalikan (rows, total_count).
    """
    _require(sess, perms.PERM_TRANSACTION_VIEW)
    tt = (transaction_type or "").strip().upper()
    if tt in ("ALL", "SEMUA", "*"):
        tt = None  # tanpa filter tipe
    else:
        tt = _validate_type(tt)

    with session_scope() as db:
        conds = []
        if tt is not None:
            conds.append(Transaction.transaction_type == tt)
        stmt = (
            select(Transaction)
            .options(joinedload(Transaction.category),
                     joinedload(Transaction.creator))
            .where(*conds)
        )
        count_stmt = select(func.count(Transaction.id)).where(*conds)

        if start is not None:
            stmt = stmt.where(Transaction.transaction_date >= start)
            count_stmt = count_stmt.where(Transaction.transaction_date >= start)
        if end is not None:
            stmt = stmt.where(Transaction.transaction_date <= end)
            count_stmt = count_stmt.where(Transaction.transaction_date <= end)
        if category_id is not None:
            stmt = stmt.where(Transaction.category_id == category_id)
            count_stmt = count_stmt.where(
                Transaction.category_id == category_id
            )
        if status:
            stmt = stmt.where(Transaction.status == status)
            count_stmt = count_stmt.where(Transaction.status == status)
        if search and search.strip():
            like = f"%{search.strip()}%"
            cond = (
                Transaction.transaction_code.like(like)
                | Transaction.source_or_recipient.like(like)
                | Transaction.description.like(like)
                | Transaction.receipt_number.like(like)
            )
            stmt = stmt.where(cond)
            count_stmt = count_stmt.where(cond)

        order_map = {
            "date_desc": (Transaction.transaction_date.desc(),
                          Transaction.id.desc()),
            "date_asc": (Transaction.transaction_date.asc(),
                         Transaction.id.asc()),
            "amount_desc": (Transaction.amount.desc(),
                            Transaction.id.desc()),
            "amount_asc": (Transaction.amount.asc(), Transaction.id.asc()),
        }
        stmt = stmt.order_by(*order_map.get(order, order_map["date_desc"]))

        total = db.execute(count_stmt).scalar() or 0
        if limit is not None:
            stmt = stmt.limit(limit).offset(offset)

        rows = list(db.execute(stmt).unique().scalars().all())
        for r in rows:
            db.expunge(r)
        return rows, total


def delete_transaction_permanently(
    sess: AuthSession | None, tx_id: int
) -> None:
    """Hapus fisik — HANYA untuk transaksi VOID dan hanya Admin.

    Default aplikasi adalah VOID; penghapusan fisik disediakan untuk
    data salah input yang belum berpengaruh histori (tetap diaudit).
    """
    actor = _require(sess, perms.PERM_TRANSACTION_DELETE)
    if not actor.is_admin:
        raise BusinessRuleError(
            "Penghapusan fisik hanya dapat dilakukan oleh Admin."
        )

    with session_scope() as db:
        tx = db.get(Transaction, tx_id)
        if tx is None:
            raise NotFoundError("Transaksi tidak ditemukan.")
        if tx.status != TX_VOID:
            raise BusinessRuleError(
                "Hanya transaksi yang sudah dibatalkan (VOID) yang dapat "
                "dihapus fisik."
            )

        code = tx.transaction_code
        audit_service.log_action(
            db,
            user_id=actor.user_id,
            action=audit_service.ACTION_UPDATE_TRANSACTION,
            description=(
                f"Menghapus fisik transaksi VOID {code} "
                f"oleh {actor.username}"
            ),
            entity_type="Transaction",
            entity_id=tx.id,
        )
        db.delete(tx)
        logger.info("Transaksi %s dihapus fisik oleh %s", code, actor.username)
