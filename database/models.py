"""
database/models.py — Model SQLAlchemy 2.x (declarative) untuk SQLite.

Skema mengikuti docs/03-database-design.md:
  roles, users, categories, transactions, village_settings, audit_logs,
  app_meta.

Catatan aturan:
- Nominal INTEGER rupiah (bukan float).
- Transaksi dihapus secara soft (status VOID) — ADR-02.
- Kategori & pengguna tidak dihapus fisik bila masih dirujuk (FK RESTRICT).
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _now() -> dt.datetime:
    return dt.datetime.now()


class Base(DeclarativeBase):
    """Base deklaratif untuk seluruh model."""


# --------------------------------------------------------------------------- #
# Enum / konstanta tipe
# --------------------------------------------------------------------------- #

TX_INCOME = "INCOME"
TX_EXPENSE = "EXPENSE"
TX_TYPES = (TX_INCOME, TX_EXPENSE)

TX_ACTIVE = "ACTIVE"
TX_VOID = "VOID"
TX_STATUSES = (TX_ACTIVE, TX_VOID)


# --------------------------------------------------------------------------- #
# roles
# --------------------------------------------------------------------------- #

class Role(Base):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(30), nullable=False, unique=True)

    users: Mapped[list["User"]] = relationship(back_populates="role")

    def __repr__(self) -> str:
        return f"<Role {self.name}>"


# --------------------------------------------------------------------------- #
# users
# --------------------------------------------------------------------------- #

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    role_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("roles.id", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
    )
    username: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    full_name: Mapped[str] = mapped_column(String(100), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    must_change_password: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime, nullable=False, default=_now
    )
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime, nullable=False, default=_now, onupdate=_now
    )

    role: Mapped[Role] = relationship(back_populates="users", lazy="selectin")

    @property
    def is_admin(self) -> bool:
        return self.role is not None and self.role.name == "Admin"

    def __repr__(self) -> str:
        return f"<User {self.username}>"


# --------------------------------------------------------------------------- #
# categories
# --------------------------------------------------------------------------- #

class Category(Base):
    __tablename__ = "categories"
    __table_args__ = (
        UniqueConstraint("name", "transaction_type", name="uq_cat_name_type"),
        CheckConstraint(
            "transaction_type IN ('INCOME','EXPENSE')",
            name="ck_cat_type",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(80), nullable=False)
    transaction_type: Mapped[str] = mapped_column(String(10), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime, nullable=False, default=_now
    )
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime, nullable=False, default=_now, onupdate=_now
    )

    transactions: Mapped[list["Transaction"]] = relationship(back_populates="category")

    def __repr__(self) -> str:
        return f"<Category {self.name} ({self.transaction_type})>"


# --------------------------------------------------------------------------- #
# transactions
# --------------------------------------------------------------------------- #

class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (
        CheckConstraint("transaction_type IN ('INCOME','EXPENSE')", name="ck_tx_type"),
        CheckConstraint("amount > 0", name="ck_tx_amount_positive"),
        CheckConstraint("status IN ('ACTIVE','VOID')", name="ck_tx_status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    transaction_code: Mapped[str] = mapped_column(
        String(30), nullable=False, unique=True
    )
    transaction_type: Mapped[str] = mapped_column(String(10), nullable=False)
    category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("categories.id", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
    )
    transaction_date: Mapped[dt.date] = mapped_column(Date, nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    source_or_recipient: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    payment_method: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    receipt_number: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    status: Mapped[str] = mapped_column(
        String(10), nullable=False, default=TX_ACTIVE
    )
    created_by: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT", onupdate="CASCADE"),
        nullable=False,
    )
    updated_by: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL", onupdate="CASCADE"),
        nullable=True,
    )
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime, nullable=False, default=_now
    )
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime, nullable=False, default=_now, onupdate=_now
    )

    category: Mapped[Category] = relationship(back_populates="transactions")
    creator: Mapped[User] = relationship(foreign_keys=[created_by])
    updater: Mapped[Optional[User]] = relationship(foreign_keys=[updated_by])

    def __repr__(self) -> str:
        return f"<Transaction {self.transaction_code} {self.transaction_type} {self.amount}>"


# --------------------------------------------------------------------------- #
# village_settings (satu baris, id = 1)
# --------------------------------------------------------------------------- #

class VillageSettings(Base):
    __tablename__ = "village_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    village_name: Mapped[str] = mapped_column(
        String(100), nullable=False, default=""
    )
    subdistrict: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    regency: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    province: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    starting_balance: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    logo_options: Mapped[Optional[str]] = mapped_column(String(255))
    logo_image: Mapped[Optional[bytes]] = mapped_column(LargeBinary, deferred=True)
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime, nullable=False, default=_now, onupdate=_now
    )


# --------------------------------------------------------------------------- #
# audit_logs
# --------------------------------------------------------------------------- #

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL", onupdate="CASCADE"),
        nullable=True,
    )
    action: Mapped[str] = mapped_column(String(40), nullable=False)
    entity_type: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    entity_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime, nullable=False, default=_now, index=True
    )

    user: Mapped[Optional[User]] = relationship()

    def __repr__(self) -> str:
        return f"<AuditLog {self.action} {self.created_at}>"


# --------------------------------------------------------------------------- #
# app_meta — penyimpanan versi skema & info aplikasi
# --------------------------------------------------------------------------- #

class AppMeta(Base):
    __tablename__ = "app_meta"

    key: Mapped[str] = mapped_column(String(50), primary_key=True)
    value: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)


SCHEMA_VERSION = "2"
