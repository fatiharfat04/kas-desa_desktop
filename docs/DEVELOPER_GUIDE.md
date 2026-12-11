# Panduan Developer

## 1. Arsitektur

Lapisan ketat — **UI tidak pernah menyentuh database langsung**:

```
views/  ──memanggil──▶  services/  ──memakai──▶  database/
  │                       │
components/            core/ (auth, permissions, validators, exceptions)
utils/ (currency, date_format, paths)
```

Aturan emas:

1. **Semua akses data lewat `services/`.** `views/` hanya menampilkan
   hasil dan memanggil service.
2. **Permission diperiksa di service** (`perms.require(...)`), bukan
   hanya dengan menyembunyikan tombol di UI.
3. **Integer Rupiah** — tidak pernah `float`. Format/parse via
   `utils/currency.py`.
4. **Operasi atomik** — satu perubahan multi-tabel = satu blok
   `with session_scope() as db:` (commit/rollback otomatis).
5. **Audit log** untuk setiap aksi penting, tanpa pernah memuat
   password/hash.

## 2. Struktur Folder

```
config.py            konfigurasi pusat (versi, nama, ukuran halaman)
theme.py             design tokens: COLORS/LAYOUT/FONTS, panel(),
                     create_emblem_image() — sumber kebenaran tampilan
assets/              emblem.jpg (lambang desa; ikut dikemas di KasDesa.spec)
main.py              entry point + mode --smoke-test
core/                auth (sesi), permissions, validators, exceptions,
                     logging_config (filter data sensitif)
database/            connection (engine/session), models (SQLAlchemy),
                     initialization, seeders, migrations/
services/            seluruh logika bisnis (auth, user, category,
                     transaction, balance, dashboard, report, export,
                     settings, backup, audit)
views/               halaman CustomTkinter (login, main, dashboard,
                     transaction, category, balance, report, user,
                     audit, backup, settings)
components/          sidebar, topbar, stat_card, data_table,
                     form_dialog, confirm_dialog, notification (toast)
utils/               currency, date_format, paths
docs/                dokumentasi
tests/               pytest
```

## 3. Model Data

6 tabel: `users`, `roles`, `categories`, `transactions`,
`audit_logs`, `village_settings` (+ `app_meta` untuk versi skema).

Keputusan penting (lihat `docs/02-system-design.md`):

| ADR | Isi |
|-----|-----|
| ADR-02 | Transaksi **tidak pernah dihapus fisik** — `status` ACTIVE/VOID |
| ADR-03 | Saldo **selalu** diturunkan dari transaksi + saldo awal |
| ADR-04 | Nominal = integer Rupiah, check constraint `>= 0` |
| ADR-07 | Kode transaksi `IN/EXP-YYYYMMDD-XXXX` |

## 4. Konvensi Kode

- Gaya SQLAlchemy 2.x: `select(...)` + `db.execute(stmt).scalars()`.
- Exception bisnis dari `core/exceptions.py` (`ValidationError`,
  `NotFoundError`, `ConflictError`, `InsufficientBalanceError`,
  `BusinessRuleError`, `PermissionDeniedError`) — semua punya
  `user_message` ramah pengguna; jangan pernah menampilkan traceback
  ke pengguna.
- Logging: `get_logger(__name__)` dari `core/logging_config` —
  jangan `print`.
- UI: warna dari design tokens (hijau tua `#14532D` primer), setiap
  status selalu punya **label teks**, bukan warna saja.
- Jendela utama boleh diperbesar/dimaksimalkan, tetapi ukuran awal di
  `theme.LAYOUT` menjadi batas minimum agar tata letak tetap utuh.
  Jendela login tetap berukuran tetap.
- Profil akun berada di bawah sidebar; menu Ganti Password dan Logout
  terbuka ke atas, selebar profil, dengan animasi panah dan menu. Logout
  tetap memakai dialog konfirmasi.

## 5. Jebakan yang Pernah Terjadi (baca dulu!)

1. **`expunge` membuang perubahan yang belum `flush`.**
   Pola aman mengembalikan objek dari service:
   ```python
   with session_scope() as db:
       obj = db.get(...)
       obj.field = baru          # modifikasi
       audit_service.log_action(db, ...)   # audit
       db.flush()                # ← WAJIB sebelum expunge
       db.expunge(obj)
       return obj
   ```
   Tanpa `flush`, perubahan hilang diam-diam saat commit.
2. **Akses relasi setelah session tutup** → `DetachedInstanceError`.
   Solusi: `lazy="selectin"` pada relasi yang sering diakses, atau
   `joinedload` saat query, atau set relasi eksplisit saat objek baru
   dibuat.
3. **`initialize_database(path)`** — panggilan tanpa argumen selalu
   memakai path default. Saat engine menunjuk DB khusus (tes/restore),
   teruskan path-nya.
4. **Anchor ttk** hanya `n/ne/e/se/s/sw/w/nw/center` — bukan
   `left`/`right`.
5. **Pesan error spesifik tidak tampil** bila exception hanya mewarisi
   `user_message` dari kelas dasar. UI selalu menampilkan
   `exc.user_message`, jadi `BusinessRuleError("pesan ...")` dulu diam-diam
   jatuh ke pesan generik. `BusinessRuleError` kini punya `__init__`
   (sama seperti `ValidationError`) yang menyalin pesan ke `user_message`;
   pengecualian baru yang membawa pesan ramah harus melakukan hal yang sama.
6. **Gerbang onboarding** — kriteria "data desa + saldo awal lengkap" ada
   di satu tempat: `settings_service.is_onboarding_complete()` /
   `missing_setup_items()`. Ubah kriteria di situ saja; service
   (`transaction_service.create_transaction`) dan UI (`sidebar.set_gated`,
   banner `transaction_view`, `MainView.refresh_gate`) tinggal mengikuti.

## 6. Menambah Fitur Baru

1. **Service dulu** — tulis logika + validasi + audit di `services/`.
2. **Tes** di `tests/` (fixture: set `KAS_DESA_DATA_DIR` ke `tmp_path`,
   `initialize_database`, buat admin, `dispose_engine` di akhir).
3. **View** di `views/` + daftarkan di `main_view._create_page` dan
   `sidebar.MENU_ITEMS` (lengkapi dengan permission).
4. **Dokumentasikan** di `USER_GUIDE.md` dan `CHANGELOG.md`.
5. Jalankan `.venv\Scripts\python.exe -m pytest -q` — harus lulus
   seluruhnya.

## 7. Menjalankan & Menguji

```powershell
# Seluruh tes (DB produksi TIDAK tersentuh — pakai tmp per tes)
.venv\Scripts\python.exe -m pytest -q

# Satu file
.venv\Scripts\python.exe -m pytest tests/test_transactions.py -q

# Aplikasi
.venv\Scripts\python.exe main.py

# QA tanpa GUI (untuk CI/build)
.venv\Scripts\python.exe main.py --smoke-test
```

Detail strategi tes ada di `TESTING.md`.

## 8. Database & Migrasi

- Skema dijaga `app_meta.schema_version`; penambahan kolom/tabel lama
  dilakukan di `database/migrations/` via `run_migrations()`
  (dipanggil `bootstrap()` saat start).
- Seeder (role, kategori default, settings) idempoten — aman dijalankan
  berulang.
- Jangan pernah menulis SQL ad-hoc di `views/` — lewat service.
