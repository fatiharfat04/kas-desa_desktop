"""
database/seeders.py — Seeder idempoten (roles, kategori default, settings).

Aturan master prompt:
- Tidak membuat data duplikat saat dijalankan ulang.
- Kategori awal BUKAN nomenklatur resmi — dapat diubah Admin.
- Data demo (jika diminta eksplisit) harus diberi label jelas.

Penting: seeder TIDAK membuat akun admin default permanen. Akun pertama
dibuat pengguna melalui layar "Buat Admin Awal" saat aplikasi pertama
dijalankan (lihat Phase 5), sehingga tidak ada kredensial bawaan.
"""

from __future__ import annotations

import logging

from sqlalchemy import select

from database.connection import session_scope
from database.models import (
    TX_EXPENSE,
    TX_INCOME,
    Category,
    Role,
    VillageSettings,
)

logger = logging.getLogger("kasdesa.database.seeders")

DEFAULT_ROLES = ["Admin", "Bendahara"]

DEFAULT_CATEGORIES = {
    TX_INCOME: [
        "Dana Desa",
        "Alokasi Dana Desa",
        "Pendapatan Asli Desa",
        "Bagi Hasil Pajak dan Retribusi",
        "Bantuan Pemerintah",
        "Pendapatan Lainnya",
    ],
    TX_EXPENSE: [
        "Belanja Pegawai",
        "Barang dan Jasa",
        "Belanja Modal",
        "Pembangunan Infrastruktur",
        "Operasional Desa",
        "Kegiatan Sosial",
        "Pengeluaran Lainnya",
    ],
}


def seed_roles() -> int:
    """Tambah role bila belum ada. Mengembalikan jumlah role baru."""
    added = 0
    with session_scope() as session:
        existing = set(
            session.execute(select(Role.name)).scalars().all()
        )
        for name in DEFAULT_ROLES:
            if name not in existing:
                session.add(Role(name=name))
                added += 1
    if added:
        logger.info("Seeder: %d role ditambahkan", added)
    return added


def seed_categories() -> int:
    """Tambah kategori default bila belum ada (unik per nama+tipe)."""
    added = 0
    with session_scope() as session:
        existing = set(
            session.execute(
                select(Category.name, Category.transaction_type)
            ).all()
        )
        for tx_type, names in DEFAULT_CATEGORIES.items():
            for name in names:
                if (name, tx_type) not in existing:
                    session.add(Category(name=name, transaction_type=tx_type))
                    added += 1
    if added:
        logger.info("Seeder: %d kategori ditambahkan", added)
    return added


def seed_village_settings() -> None:
    """Pastikan baris settings ada (idempoten)."""
    with session_scope() as session:
        if session.get(VillageSettings, 1) is None:
            session.add(VillageSettings(id=1, village_name="", starting_balance=0))


def seed_roles_and_categories() -> tuple[int, int]:
    """Jalankan seluruh seeder non-demo. Aman diulang."""
    r = seed_roles()
    c = seed_categories()
    seed_village_settings()
    return r, c


def seed_demo_data(user_id: int | None = None) -> dict:
    """DEMO ONLY — membuat transaksi contoh berlabel.

    Hanya dipanggil eksplisit (mis. `python -m database.seeders --demo`).
    Semua transaksi demo memuat kata 'DEMO' pada description agar jelas
    bukan data nyata. Tidak dijalankan otomatis saat inisialisasi.
    """
    import datetime as dt

    from database.models import TX_ACTIVE, Transaction

    today = dt.date.today()
    demo = [
        (TX_INCOME, "Dana Desa", 100_000_000, "Transfer Pemda — DEMO"),
        (TX_EXPENSE, "Operasional Desa", 2_500_000, "ATK kantor — DEMO"),
        (TX_EXPENSE, "Kegiatan Sosial", 1_750_000, "Santunan — DEMO"),
        (TX_INCOME, "Pendapatan Asli Desa", 5_000_000, "Retribusi pasar — DEMO"),
    ]
    created = 0
    with session_scope() as session:
        from database.models import Category

        for tx_type, cat_name, amount, desc in demo:
            cat = session.execute(
                select(Category).where(
                    Category.name == cat_name,
                    Category.transaction_type == tx_type,
                )
            ).scalar_one_or_none()
            if cat is None:
                continue
            # Kode unik demo
            code = f"{'IN' if tx_type == TX_INCOME else 'EXP'}-DEMO-{created + 1:04d}"
            exists = session.execute(
                select(Transaction.id).where(Transaction.transaction_code == code)
            ).first()
            if exists:
                continue
            session.add(
                Transaction(
                    transaction_code=code,
                    transaction_type=tx_type,
                    category_id=cat.id,
                    transaction_date=today,
                    amount=amount,
                    source_or_recipient="Contoh",
                    description=desc,
                    payment_method="Tunai",
                    receipt_number=f"DEMO-{created + 1}",
                    status=TX_ACTIVE,
                    created_by=user_id or 1,
                )
            )
            created += 1
    logger.info("Seeder DEMO: %d transaksi contoh dibuat", created)
    return {"created": created, "label": "DEMO"}


if __name__ == "__main__":  # pragma: no cover
    import sys

    from database.initialization import initialize_database

    initialize_database()
    if "--demo" in sys.argv:
        seed_demo_data()
    print("Seeding selesai.")
