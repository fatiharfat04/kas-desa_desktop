# 02 — System Design

**Proyek:** Sistem Informasi Keuangan Kas Desa
**Versi:** 1.0
**Status:** Disetujui untuk implementasi

---

## 1. Arsitektur Aplikasi

Pemisahan tanggung jawab: **UI (views/components) → Services (business
logic) → Models/Database (SQLAlchemy + SQLite) → Utils**.

```mermaid
flowchart TB
    subgraph UI["Lapisan UI — CustomTkinter"]
        V[views/*]
        C[components/*]
    end

    subgraph SVC["Lapisan Service — Business Logic"]
        AS[auth_service]
        TS[transaction_service]
        CS[category_service]
        DS[dashboard_service]
        RS[report_service]
        US[user_service]
        AU[audit_service]
        BS[backup_service]
        SS[settings_service]
    end

    subgraph CORE["Core"]
        AUTH[core/auth.py — sesi]
        PERM[core/permissions.py]
        VAL[core/validators.py]
        EXC[core/exceptions.py]
        LOG[core/logging_config.py]
    end

    subgraph DB["Lapisan Data"]
        CONN[database/connection.py]
        MOD[database/models.py]
        INIT[database/initialization.py]
        SEED[database/seeders.py]
        SQLITE[(SQLite)]
    end

    UTIL[utils/* — currency, date_format, paths, file_dialogs]

    V --> C
    V --> SVC
    SVC --> CORE
    SVC --> MOD
    CONN --> SQLITE
    MOD --> CONN
    SVC --> UTIL
```

### Aturan lapisan

1. **Views tidak mengakses SQLAlchemy session langsung** — hanya memanggil
   service.
2. **Service** memegang validasi bisnis, otorisasi (permission check), dan
   transaksi database.
3. **Core** berisi infrastruktur lintas service (sesi auth, permission,
   validator, exception, logging).
4. **Utils** fungsi murni tanpa state (format rupiah, tanggal, path).
5. Hak akses **wajib** diperiksa di service layer.

---

## 2. Struktur Proyek

``` text
desktop-kas-desa/
├── main.py
├── config.py
├── theme.py             # design tokens (COLORS/LAYOUT/FONTS) + lambang desa
├── assets/
│   └── emblem.jpg       # lambang desa (ikut dikemas di KasDesa.spec)
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
├── PROGRESS.md
├── Master_Prompt_Kas_Desa_End_to_End.md
│
├── database/
│   ├── __init__.py
│   ├── connection.py
│   ├── models.py
│   ├── initialization.py
│   ├── seeders.py
│   └── migrations/
│       └── __init__.py
│
├── core/
│   ├── __init__.py
│   ├── auth.py
│   ├── permissions.py
│   ├── validators.py
│   ├── exceptions.py
│   └── logging_config.py
│
├── services/
│   ├── __init__.py
│   ├── auth_service.py
│   ├── dashboard_service.py
│   ├── transaction_service.py
│   ├── category_service.py
│   ├── report_service.py
│   ├── user_service.py
│   ├── audit_service.py
│   ├── backup_service.py
│   └── settings_service.py
│
├── views/
│   ├── __init__.py
│   ├── login_view.py
│   ├── main_view.py
│   ├── dashboard_view.py
│   ├── transaction_view.py   # halaman Transaksi (Pemasukan + Pengeluaran)
│   ├── category_view.py
│   ├── balance_view.py
│   ├── report_view.py
│   ├── user_view.py
│   ├── audit_view.py
│   ├── backup_view.py
│   └── settings_view.py
│
├── components/
│   ├── __init__.py
│   ├── sidebar.py
│   ├── topbar.py
│   ├── stat_card.py
│   ├── data_table.py
│   ├── form_dialog.py
│   ├── confirm_dialog.py
│   └── notification.py
│
├── utils/
│   ├── __init__.py
│   ├── currency.py
│   ├── date_format.py
│   ├── file_dialogs.py
│   └── paths.py
│
├── assets/
│   ├── icons/
│   └── images/
│
├── exports/        (dibuat saat runtime, lokasi data pengguna)
├── backups/        (dibuat saat runtime, lokasi data pengguna)
├── docs/
│   ├── 01-requirement-analysis.md
│   ├── 02-system-design.md
│   ├── 03-database-design.md
│   ├── USER_GUIDE.md
│   ├── INSTALLATION.md
│   ├── DEVELOPER_GUIDE.md
│   ├── DATABASE_BACKUP_RESTORE.md
│   └── TESTING.md
└── tests/
    ├── conftest.py
    ├── test_auth.py
    ├── test_transactions.py
    ├── test_categories.py
    ├── test_dashboard.py
    ├── test_reports.py
    ├── test_permissions.py
    └── test_backup.py
```

**Catatan path:** database, export, dan backup berada di direktori data
pengguna Windows (`%LOCALAPPDATA%\KasDesa\`) melalui `utils/paths.py` —
bukan di folder instalasi (bisa tidak punya izin tulis).

---

## 3. Alur Autentikasi & Otorisasi

```mermaid
sequenceDiagram
    participant U as User
    participant LV as login_view
    participant AS as auth_service
    participant CORE as core.auth
    participant DB as SQLite
    participant MV as main_view

    U->>LV: input username & password
    LV->>AS: login(username, password)
    AS->>DB: SELECT user WHERE username
    DB-->>AS: user record (atau tidak ada)
    AS->>AS: cek is_active + verify hash
    alt gagal
        AS-->>LV: AuthError("Username atau password salah")
        LV-->>U: pesan umum
    else sukses
        AS->>CORE: create_session(user)
        AS->>DB: INSERT audit_logs (LOGIN)
        AS-->>LV: session user
        LV->>MV: buka main window(role)
    end

    Note over MV,CORE: Setiap aksi service memanggil<br/>permissions.require(user, "action")
```

**Keputusan:**
- Session in-memory (`core/auth.py`) — cukup untuk aplikasi single-window.
- Permission check dipanggil di awal setiap method service yang terbatas.
- Login gagal tidak membedakan "username tidak ada" vs "password salah".

---

## 4. Alur Pembuatan / Perubahan / Penghapusan Transaksi

```mermaid
flowchart TD
    A[Form dialog validasi UI] --> B[transaction_service.create/update]
    B --> C[permissions.require hak akses]
    C --> D[validators: nominal, tanggal, kategori, saldo]
    D -- gagal --> E[TransactionError → UI tampilkan]
    D -- lolos --> F[Mulai session DB]
    F --> G{Jenis operasi}
    G -- create --> H[Generate kode transaksi unik]
    G -- update --> I[Tandai old values]
    G -- delete/void --> J{Sesuai kebijakan}
    H --> K[INSERT transaksi]
    I --> L[UPDATE transaksi]
    J --> K2[UPDATE status VOID / DELETE]
    K --> M[Tulis audit_logs]
    L --> M
    K2 --> M
    M --> N{Commit}
    N -- gagal --> O[Rollback → TransactionError]
    N -- sukses --> P[Return hasil → UI refresh + hitung ulang saldo]
```

**Keputusan kebijakan hapus:**
- Default: **void/soft-status** untuk menjaga histori & auditabilitas
  (diusulkan di ADR-02).
- Kategori & pengguna: **tidak pernah dihapus fisik** jika sudah terpakai.

---

## 5. Strategi Saldo dan Laporan

```
Saldo Awal        = village_settings.starting_balance
Saldo Aktif       = Saldo Awal + SUM(amount WHERE type='INCOME' AND status='ACTIVE')
                              − SUM(amount WHERE type='EXPENSE' AND status='ACTIVE')
Saldo Awal Periode = Saldo Aktif pada (tanggal_awal − 1 hari)
Saldo Akhir Periode = Saldo Awal Periode + SUM(INCOME periode) − SUM(EXPENSE periode)
```

- Seluruh perhitungan di **service layer** (`dashboard_service`,
  `report_service`), tidak di UI.
- Saldo tidak pernah disimpan sebagai angka yang diubah manual —
  selalu diturunkan dari transaksi (ADR-03).
- Query memakai index pada `transaction_date` dan `transaction_type`.

---

## 6. Penanganan Transaksi DB & Rollback

1. Setiap operasi menulis = satu `Session` SQLAlchemy + `commit`/`rollback`.
2. Operational ganda (mis. restore) = satu unit commit atau rollback penuh.
3. `PRAGMA foreign_keys = ON` saat tiap koneksi.
4. Exception business (`core/exceptions.py`) ditangkap service → pesan ramah
   ke UI, detail teknis ke log (tanpa secret).
5. Session selalu ditutup di `finally` / context manager.

---

## 7. Wireframe (Mermaid)

### 7.1 Login

```mermaid
flowchart TB
    subgraph LoginWindow["Login — 420x520"]
        L1[Logo / Judul: Sistem Informasi Keuangan Kas Desa]
        L2[Username]
        L3[Password]
        L4[Button: Masuk]
        L5[Label versi aplikasi]
        L1 --- L2 --- L3 --- L4 --- L5
    end
```

### 7.2 Main Window

```mermaid
flowchart TB
    subgraph Main["Main Window 1366x768"]
        subgraph SB["Sidebar 230px — #14532D"]
            S1[Dashboard]
            S2[Transaksi - Pemasukan & Pengeluaran]
            S4[Kategori]
            S5[Saldo Kas]
            S6[Laporan]
            S7[Pengguna - Admin]
            S8[Audit Log - Admin]
            S9[Backup & Restore - Admin]
            S10[Pengaturan]
            S11[Logout]
        end
        subgraph TB2["Topbar 56px"]
            T1[Judul halaman] --- T2[Tanggal] --- T3[User aktif] --- T4[Menu akun]
        end
        subgraph CT["Area Konten"]
            C1[Isi halaman aktif]
        end
        TB2 --- CT
        SB --- TB2
    end
```

### 7.3 Dashboard

```mermaid
flowchart TB
    subgraph D["Dashboard"]
        SC1[Stat: Saldo Kas] --- SC2[Stat: Total Pemasukan] --- SC3[Stat: Total Pengeluaran] --- SC4[Stat: Jumlah Transaksi]
        FIL[Filter periode: dari - sampai]
        G1[Grafik Pemasukan vs Pengeluaran Bulanan]
        G2[Grafik Kategori Pengeluaran]
        TT[Tabel Transaksi Terbaru]
        FIL --- G1 --- G2 --- TT
    end
```

### 7.4 Halaman Transaksi (Pemasukan + Pengeluaran digabung)

```mermaid
flowchart TB
    subgraph TX["Halaman Transaksi"]
        H1[Judul + Tombol + Tambah Transaksi]
        F1[Cari...] --- F2[Dari tanggal] --- F3[Sampai tanggal] --- F4[Tipe ▾] --- F5[Kategori ▾] --- F6[Status ▾]
        TBL[Tabel: Tipe, Kode, Tanggal, Kategori, Sumber/Penerima, Keterangan, Nominal, Status]
        PG[Pagination]
        H1 --- F1 --- TBL --- PG
    end
```

Menu sidebar hanya satu item **Transaksi** — tipe dipilih lewat filter
daftar dan lewat form tambah (bukan lewat menu terpisah).

### 7.5 Form Dialog Transaksi

```mermaid
flowchart TB
    subgraph FD["Dialog Form Transaksi"]
        A0[Tipe Transaksi ▾ — mengubah kategori & label sumber] --- A1[Tanggal] --- A2[Kategori ▾]
        A3[Sumber / Penerima] --- A4[Nominal — format Rupiah]
        A5[Keterangan] --- A6[Metode Pembayaran ▾]
        A7[Nomor Bukti] --- A8[Batal] --- A9[Simpan]
    end
```

### 7.6 Halaman Laporan

```mermaid
flowchart LR
    subgraph R["Laporan"]
        R1[Jenis laporan ▾] --- R2[Filter periode/kategori/tipe]
        R3[Preview tabel + ringkasan total & saldo] --- R4[Ekspor PDF] --- R5[Ekspor Excel]
        R4 --> D[Dialog "Simpan sebagai…"]
        R5 --> D
        D --> E[File Explorer terbuka menunjuk file]
    end
```

---

## 8. Design Tokens UI

| Token | Nilai | Pemakaian |
|-------|-------|-----------|
| primary | `#14532D` | Sidebar, header, tombol utama |
| secondary | `#16A34A` | Aksi positif, aksen hijau |
| accent | `#D4A017` | Sorotan/aksen emas |
| background | `#F8FAFC` | Latar aplikasi |
| surface | `#FFFFFF` | Kartu, tabel, dialog |
| text_primary | `#1E293B` | Teks utama |
| text_secondary | `#64748B` | Teks sekunder |
| danger | `#DC2626` | Error, pengeluaran, hapus |
| border | `#E2E8F0` | Garis pemisah |

- Font: **Segoe UI** (sans-serif Windows), ukuran dasar 13px.
- Warna status: hijau = pemasukan, merah = pengeluaran, kuning = peringatan —
  selalu disertai teks/label.
- Komponen reusable: sidebar, topbar, stat_card, data_table, search_bar,
  date_range_filter, form_dialog, confirm_dialog, notification/toast,
  pagination, empty_state, error_state.

---

## 9. ADR (Architecture Decision Records)

### ADR-01 — SQLite lokal + SQLAlchemy 2.x

- **Status:** Diterima
- **Konteks:** Aplikasi desktop single-machine, tanpa server.
- **Keputusan:** SQLite untuk storage, SQLAlchemy 2.x sebagai ORM.
- **Konsekuensi:** Foreign key harus diaktifkan manual per koneksi;
  backup harus memakai mekanisme konsisten SQLite.
- **Alternatif ditolak:** PostgreSQL (butuh server), raw sqlite3 (kurang
  terstruktur untuk multi-model).

### ADR-02 — Void/soft-status untuk transaksi

- **Status:** Diterima
- **Konteks:** Histori keuangan harus dapat ditelusuri; menghapus fisik
  merusak rekonsiliasi dan audit.
- **Keputusan:** Kolom `status` pada `transactions`
  (`ACTIVE` / `VOID`). Penghapusan transaksi = ubah status ke VOID, tidak
  dihitung pada saldo, tetap tampil di histori (opsional ditandai).
- **Konsekuensi:** Saldo selalu difilter `status='ACTIVE'`.
- **Alternatif ditolak:** Hard delete (kehilangan jejak audit).

### ADR-03 — Saldo selalu diturunkan dari transaksi

- **Status:** Diterima
- **Konteks:** Angka saldo tersimpan rawan tidak konsisten.
- **Keputusan:** `starting_balance` disimpan sekali di
  `village_settings`; saldo aktif selalu dihitung dengan query agregat.
  Perubahan saldo awal = update setting + audit log.
- **Konsekuensi:** Perlu index agar agregasi cepat.

### ADR-04 — Integer Rupiah

- **Status:** Diterima
- **Konteks:** Floating point menimbulkan pembulatan error.
- **Keputusan:** `amount` bertipe integer (rupiah utuh). Format tampilan
  `Rp 1.234.567` via `utils/currency.py`.

### ADR-05 — Permission di service layer

- **Status:** Diterima
- **Keputusan:** Setiap method service yang terbatas memanggil
  `core.permissions.require(...)`; UI menyembunyikan menu hanyalah
  lapisan kenyamanan.
- **Konsekuensi:** Test permission dilakukan langsung pada service tanpa UI.

### ADR-06 — Data runtime di direktori data pengguna

- **Status:** Diterima
- **Keputusan:** `%LOCALAPPDATA%\KasDesa\` berisi `kas_desa.db`,
  `exports/`, `backups/`, `logs/` melalui `utils/paths.py`.
  Folder instalasi bersifat read-only setelah打包 PyInstaller.
- **Alternatif ditolak:** Menaruh DB di folder exe (gagal saat Program Files).

### ADR-07 — Kode transaksi unik

- **Status:** Diterima
- **Keputusan:** Format `IN-YYYYMMDD-XXXX` / `EXP-YYYYMMDD-XXXX` dengan
  penomoran urut per hari + fallback detik-timestamp bila bentrok;
  constraint UNIQUE di database.

---

*End of Phase 2 — System Design*
