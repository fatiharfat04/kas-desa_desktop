# 03 — Database Design

**Proyek:** Sistem Informasi Keuangan Kas Desa
**Engine:** SQLite (diaktifkan `PRAGMA foreign_keys = ON`)
**ORM:** SQLAlchemy 2.x (declarative)
**Versi:** 1.0

---

## 1. ERD (Mermaid)

```mermaid
erDiagram
    roles ||--o{ users : "has"
    users ||--o{ transactions : "created_by"
    users ||--o{ transactions : "updated_by"
    users ||--o{ audit_logs : "performs"
    categories ||--o{ transactions : "belongs to"
    village_settings ||--|| single_row : "one row"

    roles {
        int id PK
        string name UK
    }

    users {
        int id PK
        int role_id FK
        string username UK
        string full_name
        string password_hash
        bool is_active
        datetime created_at
        datetime updated_at
    }

    categories {
        int id PK
        string name
        string transaction_type
        string description
        bool is_active
        datetime created_at
        datetime updated_at
    }

    transactions {
        int id PK
        string transaction_code UK
        string transaction_type
        int category_id FK
        date transaction_date
        int amount
        string source_or_recipient
        string description
        string payment_method
        string receipt_number
        string status
        int created_by FK
        int updated_by FK
        datetime created_at
        datetime updated_at
    }

    village_settings {
        int id PK
        string village_name
        string subdistrict
        string regency
        string province
        string address
        int starting_balance
        datetime updated_at
    }

    audit_logs {
        int id PK
        int user_id FK
        string action
        string entity_type
        int entity_id
        string description
        datetime created_at
    }
```

---

## 2. Tabel & Kolom

### 2.1 `roles`

| Kolom | Tipe | Constraint |
|-------|------|-----------|
| id | INTEGER | PK, AUTOINCREMENT |
| name | VARCHAR(30) | NOT NULL, UNIQUE |

Data: `Admin`, `Bendahara` (seeder, idempoten).

### 2.2 `users`

| Kolom | Tipe | Constraint |
|-------|------|-----------|
| id | INTEGER | PK, AUTOINCREMENT |
| role_id | INTEGER | NOT NULL, FK → roles.id (RESTRICT) |
| username | VARCHAR(50) | NOT NULL, UNIQUE |
| full_name | VARCHAR(100) | NOT NULL |
| password_hash | VARCHAR(255) | NOT NULL |
| is_active | BOOLEAN | NOT NULL, DEFAULT 1 |
| created_at | DATETIME | NOT NULL, DEFAULT now |
| updated_at | DATETIME | NOT NULL, DEFAULT now, ON UPDATE now |

Catatan: akun **tidak dihapus fisik** — dinonaktifkan (`is_active=0`)
untuk menjaga referensi histori (`transactions.created_by`,
`audit_logs.user_id`).

### 2.3 `categories`

| Kolom | Tipe | Constraint |
|-------|------|-----------|
| id | INTEGER | PK, AUTOINCREMENT |
| name | VARCHAR(80) | NOT NULL |
| transaction_type | VARCHAR(10) | NOT NULL, CHECK IN ('INCOME','EXPENSE') |
| description | VARCHAR(255) | NULL |
| is_active | BOOLEAN | NOT NULL, DEFAULT 1 |
| created_at | DATETIME | NOT NULL |
| updated_at | DATETIME | NOT NULL |

- **UNIQUE (name, transaction_type)** — nama sama diizinkan untuk tipe
  berbeda, tidak untuk tipe sama.
- Kategori terpakai tidak dapat dihapus fisik → hanya `is_active=0`.

### 2.4 `transactions`

| Kolom | Tipe | Constraint |
|-------|------|-----------|
| id | INTEGER | PK, AUTOINCREMENT |
| transaction_code | VARCHAR(30) | NOT NULL, UNIQUE |
| transaction_type | VARCHAR(10) | NOT NULL, CHECK IN ('INCOME','EXPENSE') |
| category_id | INTEGER | NOT NULL, FK → categories.id (RESTRICT) |
| transaction_date | DATE | NOT NULL |
| amount | INTEGER | NOT NULL, CHECK (amount > 0) |
| source_or_recipient | VARCHAR(120) | NOT NULL |
| description | VARCHAR(255) | NULL |
| payment_method | VARCHAR(30) | NULL |
| receipt_number | VARCHAR(50) | NULL |
| status | VARCHAR(10) | NOT NULL, DEFAULT 'ACTIVE', CHECK IN ('ACTIVE','VOID') |
| created_by | INTEGER | NOT NULL, FK → users.id (RESTRICT) |
| updated_by | INTEGER | NULL, FK → users.id (RESTRICT) |
| created_at | DATETIME | NOT NULL |
| updated_at | DATETIME | NOT NULL |

**Asumsi (ADR-02):** penghapusan transaksi = ubah `status` → `VOID`
(*void*), bukan hard delete. Transaksi VOID tidak dihitung saldo tetap
tercatat di histori/audit.

### 2.5 `village_settings`

| Kolom | Tipe | Constraint |
|-------|------|-----------|
| id | INTEGER | PK (nilai selalu 1, satu baris) |
| village_name | VARCHAR(100) | NOT NULL, DEFAULT '' |
| subdistrict | VARCHAR(100) | NULL |
| regency | VARCHAR(100) | NULL |
| province | VARCHAR(100) | NULL |
| address | VARCHAR(255) | NULL |
| starting_balance | INTEGER | NOT NULL, DEFAULT 0 |
| updated_at | DATETIME | NOT NULL |

`starting_balance` hanya diubah Admin dan selalu tercatat di audit log.

### 2.6 `audit_logs`

| Kolom | Tipe | Constraint |
|-------|------|-----------|
| id | INTEGER | PK, AUTOINCREMENT |
| user_id | INTEGER | NULL, FK → users.id (SET NULL) |
| action | VARCHAR(30) | NOT NULL (LOGIN, LOGOUT, CREATE_TRANSACTION, UPDATE_TRANSACTION, VOID_TRANSACTION, CREATE_CATEGORY, UPDATE_CATEGORY, CREATE_USER, UPDATE_USER, UPDATE_STARTING_BALUP, BACKUP, RESTORE, UPDATE_SETTINGS, CHANGE_PASSWORD, ...) |
| entity_type | VARCHAR(30) | NULL (Transaction, Category, User, VillageSettings, ...) |
| entity_id | INTEGER | NULL |
| description | VARCHAR(255) | NOT NULL |
| created_at | DATETIME | NOT NULL, DEFAULT index |

Tabel ini **tidak menyediakan update/delete dari aplikasi** dan tidak
menyimpan password/hash.

---

## 3. Index

| Tabel | Index | Kolom | Alasan |
|-------|-------|-------|--------|
| transactions | ix_tx_date | (transaction_date) | Filter periode & saldo |
| transactions | ix_tx_type_date | (transaction_type, transaction_date) | Agregasi dashboard/laporan |
| transactions | ix_tx_category | (category_id) | Filter kategori & join |
| transactions | ix_tx_status | (status) | Filter saldo aktif |
| transactions | uq_tx_code | (transaction_code) UNIQUE | Kode unik |
| audit_logs | ix_audit_created | (created_at) | Tampilan & filter log |
| audit_logs | ix_audit_user | (user_id) | Log per pengguna |
| categories | uq_cat_name_type | (name, transaction_type) UNIQUE | Nama kategori unik per tipe |
| users | uq_username | (username) UNIQUE | Username unik |

---

## 4. Relasi

| Relasi | Tipe | On Delete | On Update |
|--------|------|-----------|-----------|
| roles → users | 1:N | RESTRICT | CASCADE |
| users → transactions (created_by) | 1:N | RESTRICT | CASCADE |
| users → transactions (updated_by) | 1:N | SET NULL | CASCADE |
| categories → transactions | 1:N | RESTRICT | CASCADE |
| users → audit_logs | 1:N | SET NULL | CASCADE |

`RESTRICT` pada kategori & pengguna menegakkan aturan: data yang masih
dirujuk tidak boleh dihapus.

---

## 5. Constraint Lain (Check & Integrity)

1. `CHECK (amount > 0)` — nominal wajib positif.
2. `CHECK (transaction_type IN ('INCOME','EXPENSE'))`.
3. `CHECK (status IN ('ACTIVE','VOID'))`.
4. `PRAGMA foreign_keys = ON` di setiap koneksi.
5. Operasi multi-baris wajib satu transaksi SQLAlchemy
   (`begin` → `commit` / `rollback`).

---

## 6. Strategi Saldo (query dasar)

```sql
-- Saldo aktif
SELECT
  (SELECT starting_balance FROM village_settings WHERE id = 1)
  + COALESCE(SUM(CASE WHEN transaction_type = 'INCOME'  THEN amount END), 0)
  - COALESCE(SUM(CASE WHEN transaction_type = 'EXPENSE' THEN amount END), 0)
FROM transactions
WHERE status = 'ACTIVE'
  AND transaction_date BETWEEN :start AND :end;  -- tanpa filter = seluruh data
```

- **Saldo awal periode** = saldo aktif sampai (`start - 1 hari`).
- **Saldo akhir periode** = saldo awal periode + pemasukan periode −
  pengeluaran periode.
- Hanya `status='ACTIVE'` yang dihitung.

---

## 7. Kategori Default (Seeder — idempoten)

**INCOME:** Dana Desa · Alokasi Dana Desa · Pendapatan Asli Desa ·
Bagi Hasil Pajak dan Retribusi · Bantuan Pemerintah · Pendapatan Lainnya

**EXPENSE:** Belanja Pegawai · Barang dan Jasa · Belanja Modal ·
Pembangunan Infrastruktur · Operasional Desa · Kegiatan Sosial ·
Pengeluaran Lainnya

> Kategori tersebut adalah **contoh yang dapat diubah Admin**, bukan
> nomenklatur resmi universal.

**Roles:** `Admin`, `Bendahara`.
Seeder memakai *insert-if-not-exists* — aman dijalankan ulang tanpa
duplikat.

---

## 8. Inisialisasi & Migrasi

- `database/initialization.py` membuat tabel via `Base.metadata.create_all`
  bila file DB belum ada.
- **Admin awal:** dibuat aman saat setup — tidak ada password default
  permanen (fase implementasi menentukan mekanisme: prompt password pertama
  saat login pertama / akun dihapus setelah setup; lihat Phase 4).
- **Versi skema:** kolom `schema_version` disimpan di tabel
  `app_meta (key, value)`; strategi migrasi sederhana bertingkat di
  `database/migrations/` (tambah kolom/tabel baru tanpa menghapus data).
- Database, export, backup berada di direktori data pengguna Windows
  (`%LOCALAPPDATA%\KasDesa\`) — bukan folder instalasi.

---

*End of Phase 2 — Database Design*
