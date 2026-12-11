# PROGRESS — Sistem Informasi Keuangan Kas Desa

Dokumen pelacak progres pengerjaan **Master Prompt End-to-End** (`Master_Prompt_Kas_Desa_End_to_End.md`).

- **Lokasi proyek:** `C:\laragon\www\desktop-kas-desa`
- **Python:** 3.12.4 (`.venv` lokal) — master prompt mensyaratkan 3.11+
- **Status total:** ✅ Selesai (Phase 1–12, 112 tes lulus, build executable teruji, refactor UI mengikuti acuan `contoh-aplikasi`, gerbang onboarding, halaman transaksi gabungan + perbaikan laporan)
- **Terakhir diperbarui:** 11/12/2026 — Pemasukan & Pengeluaran digabung jadi satu halaman/form Transaksi + ralat laporan (UnboundLocalError) diperbaiki (112 tes + smoke test lulus)

## Ringkasan Fase

| Fase | Nama | Status | Catatan |
|------|------|--------|---------|
| 1 | Requirement Analysis | ✅ Selesai | `docs/01-requirement-analysis.md` |
| 2 | System Design & Database Design | ✅ Selesai | `docs/02-system-design.md`, `docs/03-database-design.md` |
| 3 | Project Setup & Dev Environment | ✅ Selesai | venv + dependensi + smoke test 4/4 lulus |
| 4 | Database Implementation | ✅ Selesai | 6 tabel + seeder; `tests/test_database.py` 11 lulus |
| 5 | Authentication & Authorization | ✅ Selesai | Argon2 + permission service layer; `test_auth` + `test_permissions` |
| 6 | Main Window & Dashboard UI | ✅ Selesai | Sidebar/topbar/10 halaman; `test_ui_smoke` (bangun jendela + navigasi) |
| 7 | Transaction Management | ✅ Selesai | CRUD + void/restore + cek saldo; `test_transactions.py` |
| 8 | Category & Balance Management | ✅ Selesai | Kategori terpakai tak dihapus; `test_balance_reports.py` |
| 9 | Financial Reports & Export | ✅ Selesai | 7 jenis laporan + PDF (ReportLab) + Excel (OpenPyXL) |
| 10 | User Management, Audit Log & Settings | ✅ Selesai | Halaman pengguna/audit/pengaturan terpasang & teruji |
| 11 | Backup, Restore, Security & Error Handling | ✅ Selesai | `test_backup_restore.py`; restore + safety net teruji |
| 12 | QA, Deployment & Documentation | ✅ Selesai | 14 skenario penerimaan + build `KasDesa.exe` teruji + 6 dokumen |
| — | Refactor UI mengikuti `contoh-aplikasi` | ✅ Selesai | `theme.py` + 10 halaman & 2 layar login disamakan dengan acuan; 104 tes lulus |
| — | Gerbang onboarding (fitur transaksi terkunci) | ✅ Selesai | Pemasukan & Pengeluaran nonaktif sampai data desa + saldo awal lengkap; 110 tes lulus |
| — | Satu halaman Transaksi (Pemasukan + Pengeluaran) & ralat laporan | ✅ Selesai | Menu sidebar jadi satu item "Transaksi" (tipe dipilih di form); filter & ekspor laporan berfungsi; 112 tes lulus |
| — | Ekspor laporan: pilih lokasi simpan + buka File Explorer | ✅ Selesai | Dialog "Simpan sebagai…" (default `exports\`) lalu Explorer terbuka menunjuk file; 112 tes lulus |

---

## Log Progres

### Phase 1 — Requirement Analysis ✅

1. **Tujuan fase:** Menetapkan kebutuhan, aktor, aturan bisnis, dan kriteria penerimaan sebelum coding.
2. **Keputusan teknis:** Scope = aplikasi pencatatan kas sederhana (bukan sistem resmi APBDes/Siskeudes); 2 aktor (Admin, Bendahara); hak akses dicek di service layer.
3. **File yang dibuat:** `docs/01-requirement-analysis.md`.
4. **Implementasi:** Deskripsi sistem, masalah/tujuan, matriks hak akses, FR (10 kelompok: FR-A…FR-J), NFR (15 butir), 7 use case, Use Case Diagram Mermaid, 4 Activity Diagram Mermaid (login, pemasukan, pengeluaran, laporan), 15 business rules, asumsi/batasan, acceptance criteria fitur utama.
5. **Perintah:** — (dokumen).
6. **Hasil pengujian:** Dokumen dicek ulang: seluruh aktor & fitur terdefinisi, tidak ada fitur inti ambigu.
7. **Masalah:** Tidak ada.
8. **Perbaikan:** Tidak ada.
9. **Acceptance criteria:** **LULUS** — semua aktor, fitur, batasan, aturan bisnis terdefinisi.
10. **Langkah berikutnya:** Phase 2.

### Phase 2 — System Design & Database Design ✅

1. **Tujuan fase:** Merancang arsitektur, alur, dan skema database.
2. **Keputusan teknis (ADR):**
   - ADR-01 SQLite + SQLAlchemy 2.x
   - ADR-02 **Void/soft-status** untuk transaksi (`status` ACTIVE/VOID) — histori terjaga
   - ADR-03 Saldo selalu diturunkan dari transaksi (bukan angka simpanan)
   - ADR-04 Integer Rupiah (bukan float)
   - ADR-05 Permission check di service layer
   - ADR-06 Data runtime di `%LOCALAPPDATA%\KasDesa` (bukan folder instalasi)
   - ADR-07 Kode transaksi unik `IN/EXP-YYYYMMDD-XXXX`
3. **File yang dibuat:** `docs/02-system-design.md`, `docs/03-database-design.md`.
4. **Implementasi:** Diagram arsitektur lapisan, struktur proyek, sequence auth, alur CRUD transaksi, strategi saldo/periode, wireframe 7 halaman (Mermaid), design tokens, 7 ADR; ERD Mermaid, 6 tabel lengkap dengan kolom/constraint, index, relasi (RESTRICT/SET NULL), check constraint, kategori default seeder, strategi inisialisasi/migrasi.
5. **Perintah:** — (dokumen).
6. **Hasil pengujian:** ERD konsisten dengan FR; setiap FR terpetakan ke tabel/aturan desain.
7. **Masalah:** Tidak ada.
8. **Perbaikan:** Tidak ada.
9. **Acceptance criteria:** **LULUS** — skema menjamin integritas relasi; seluruh halaman terancang.
10. **Langkah berikutnya:** Phase 3.

### Phase 3 — Project Setup & Development Environment ✅

1. **Tujuan fase:** Proyek Python yang konsisten dan dapat dijalankan.
2. **Keputusan teknis:** Python 3.12.4 (3.11+ terpenuhi); `py` launcher tidak tersedia → pakai `python` langsung; dependensi dipin di `requirements.txt`; logging rotatif + filter sensor data sensitif; helper path menuju `%LOCALAPPDATA%\KasDesa`.
3. **File yang dibuat:**
   - `config.py`, `main.py`, `requirements.txt`, `.gitignore`, `.env.example`, `README.md`
   - `core/logging_config.py`
   - `utils/paths.py`, `utils/currency.py`, `utils/date_format.py`
   - `__init__.py` pada paket: `database/`, `core/`, `services/`, `views/`, `components/`, `utils/`, `database/migrations/`
   - `tests/conftest.py`, `tests/test_phase3_smoke.py`
4. **Implementasi:** venv `.venv` + install 8 dependensi utama; entry point `main.py` dengan bootstrap logging + jendela aplikasi; utilitas Rupiah (format/parse), tanggal Indonesia, path data pengguna; logging dengan `SensitiveDataFilter` (password/hash disensor).
5. **Perintah yang dijalankan:**
   ```powershell
   python -m venv .venv
   .venv\Scripts\python.exe -m pip install --upgrade pip
   .venv\Scripts\python.exe -m pip install -r requirements.txt
   .venv\Scripts\python.exe -m pytest tests -q
   ```
6. **Hasil pengujian aktual:** `4 passed in 0.72s`
   - import modul OK · utilitas Rupiah/tanggal OK · folder data terbuat OK · jendela CTk berhasil dibuka/ditutup.
7. **Masalah:** Perintah `python -c "..."` dengan kutip ganda gagal di cmd (pemotongan kutip) → diubah menjadi file tes pytest.
8. **Perbaikan:** Smoke test dipindah ke `tests/test_phase3_smoke.py`.
9. **Acceptance criteria:** **LULUS** — aplikasi jalan dari venv tanpa error import dan jendela awal tampil.
10. **Langkah berikutnya:** Phase 4 (Database Implementation).

### Phase 4 — Database Implementation ✅

1. **Tujuan fase:** Skema SQLite nyata + model ORM + seed data sesuai desain.
2. **Keputusan teknis:** SQLAlchemy 2.x (`select()` gaya baru); `session_scope()` commit/rollback otomatis; PRAGMA `foreign_keys=ON` + WAL; kategori default di-seed sekali; skema dijaga `app_meta.schema_version`.
3. **File yang dibuat:** `database/connection.py`, `database/models.py`, `database/initialization.py`, `database/seeders.py`, `database/migrations/__init__.py`, `core/exceptions.py`, `tests/test_database.py`.
4. **Implementasi:** 6 tabel (`users`, `roles`, `categories`, `transactions`, `audit_logs`, `village_settings` + `app_meta`), relasi RESTRICT/SET NULL, index, integer Rupiah dengan check constraint, seeder role + kategori default, inisialisasi idempoten.
5. **Perintah:** `.venv\Scripts\python.exe -m pytest tests/test_database.py -q`
6. **Hasil pengujian aktual:** `11 passed` (inisialisasi, foreign key, seeder, constraints, path DB).
7. **Masalah:** `select(Role).first()` mengembalikan `Row` (bukan Role) → `AttributeError: id`.
8. **Perbaikan:** Diganti `.scalars().first()`.
9. **Acceptance criteria:** **LULUS** — skema sesuai ERD; DB bisa dibuat, dibaca, dan divalidasi otomatis.
10. **Langkah berikutnya:** Phase 5.

### Phase 5 — Authentication & Authorization ✅

1. **Tujuan fase:** Login/logout aman + hak akses yang tegas di service layer.
2. **Keputusan teknis:** Hash **Argon2** (argon2-cffi); tidak ada akun default permanen (Admin pertama via `create_first_admin` saat tabel kosong); permission dicek `perms.require()` di **service**, UI hanya menyembunyikan menu; sesi global (`core.auth.Session`); audit login gagal ditulis di transaksi terpisah agar tidak ikut rollback.
3. **File yang dibuat:** `core/auth.py`, `core/permissions.py`, `core/validators.py`, `services/auth_service.py`, `services/audit_service.py`, `services/user_service.py`, `services/category_service.py`, `services/settings_service.py`, `services/backup_service.py`, `views/login_view.py`, `tests/test_auth.py`, `tests/test_permissions.py`.
4. **Implementasi:** Validasi password panjang/kompleks/tak sama username; role Admin/Bendahara dengan 16 permission; audit log untuk semua aksi auth; setup layar awal saat belum ada pengguna.
5. **Perintah:** `.venv\Scripts\python.exe -m pytest tests/test_auth.py tests/test_permissions.py -q`
6. **Hasil pengujian aktual:** `47 passed` (gabungan suite saat Phase 5+UI awal selesai) — login sukses/gagal, lockout, hash Argon2, permission tiap role, kategori tak bisa dihapus saat terpakai.
7. **Masalah:** (a) `DetachedInstanceError` saat akses `user.role` setelah session tutup; (b) audit login gagal ikut ter-rollback saat login melempar error.
8. **Perbaikan:** (a) `User.role` → `lazy="selectin"` + relasi di-set eksplisit saat pembuatan user; (b) audit gagal dipindah ke sesi terpisah.
9. **Acceptance criteria:** **LULUS** — tak ada jalan pintas melewati service layer; password tidak pernah ter-log.
10. **Langkah berikutnya:** Phase 6.

### Phase 6 — Main Window & Dashboard UI ✅

1. **Tujuan fase:** Jendela utama (sidebar + topbar + konten) dan dashboard berbasis data nyata.
2. **Keputusan teknis:** Navigasi antar-halaman dengan show/hide frame (bukan jendela baru); komponen reusable di `components/`; grafik Matplotlib ter-embed (`FigureCanvasTkAgg`); semua angka dashboard dari query SQLite (tanpa hardcoded).
3. **File yang dibuat:** `components/sidebar.py`, `topbar.py`, `stat_card.py`, `data_table.py`, `form_dialog.py`, `confirm_dialog.py`, `notification.py`; `views/main_view.py`, `views/dashboard_view.py`; `services/dashboard_service.py`, `services/balance_service.py`.
4. **Implementasi:** Sidebar menyesuaikan role; topbar dengan menu akun (ganti password); kartu saldo/pemasukan/pengeluaran/jumlah transaksi; grafik batang bulanan + pie kategori; tabel transaksi terbaru; filter periode; toast notifikasi berlabel teks (bukan warna saja).
5. **Perintah:** `.venv\Scripts\python.exe -m pytest tests/test_ui_smoke.py -q`
6. **Hasil pengujian aktual:** smoke test membangun `MainView` sungguhan (DB sementara) lalu `navigate()` ke 10 halaman — **lulus**; suite saat itu `49 passed`.
7. **Masalah:** (a) ttk menolak `anchor="right"` (harus `e`/`w`/`center`); (b) bug render ulang tabel laporan di `report_view`; (c) baris tidak valid di `balance_service._aggregate`.
8. **Perbaikan:** (a) anchor dikoreksi di semua kolom; (b) tabel lama di-destroy dulu lalu dibuat baru; (c) query agregat disederhanakan.
9. **Acceptance criteria:** **LULUS** — jendela utama tampil, navigasi 10 halaman tanpa error, dashboard menampilkan angka dari DB.
10. **Langkah berikutnya:** Phase 7.

### Phase 7 — Transaction Management ✅

1. **Tujuan fase:** CRUD pemasukan/pengeluaran lengkap dengan seluruh aturan bisnis.
2. **Keputusan teknis:** Kode transaksi `IN/EXP-YYYYMMDD-XXXX` unik per hari; hapus = **VOID** (soft, ADR-02); pengeluaran ditolak bila membuat saldo negatif; operasi atomik satu `session_scope`; audit di setiap perubahan; hanya Admin boleh hapus fisik (khusus VOID).
3. **File yang dibuat:** `services/transaction_service.py`, `views/transaction_view.py`, `tests/test_transactions.py`.
4. **Implementasi:** Validasi nominal > 0, tanggal tak boleh masa depan, kategori wajib cocok tipe & aktif; list + filter tanggal/kategori/status + pencarian + pagination; ubah/batalkan/aktifkan/hapus dengan konfirmasi.
5. **Perintah:** `.venv\Scripts\python.exe -m pytest tests/test_transactions.py -q`
6. **Hasil pengujian aktual:** 22 tes inti lulus (create, validasi, saldo negatif, void/restore, filter, pagination, audit).
7. **Masalah:** **Bug serius** — perubahan objek hilang saat objek di-`expunge` dari session sebelum sempat `flush` (update transaksi & toggle kategori tidak pernah tersimpan); 1 tes gagal karena saldo awal default 0.
8. **Perbaikan:** `db.flush()` ditambahkan sebelum `db.expunge()` di 5 titik yang memodifikasi data; fixture tes menyetel saldo awal.
9. **Acceptance criteria:** **LULUS** — semua aturan bisnis (integer, saldo, void, kategori, audit) terbukti lewat tes.
10. **Langkah berikutnya:** Phase 8.

### Phase 8 — Category & Balance Management ✅

1. **Tujuan fase:** Kategori terkelola + halaman saldo yang rekonsiliable.
2. **Keputusan teknis:** Kategori terpakai **tidak dihapus fisik** (aktif/nonaktif saja); saldo selalu diturunkan dari transaksi (ADR-03); saldo awal hanya diubah Admin + diaudit.
3. **File yang dibuat/diubah:** `views/category_view.py`, `views/balance_view.py`; service saldo sudah dibuat di Phase 6 (`balance_service.py`).
4. **Implementasi:** Kategori: tambah/ubah/aktif/nonaktif + indikator "dipakai berapa kali"; Saldo: kartu saldo awal desa/awal periode/pemasukan/pengeluaran/akhir periode, filter periode, tabel histori pembentuk saldo, dialog ubah saldo awal.
5. **Perintah:** `.venv\Scripts\python.exe -m pytest tests/test_balance_reports.py -q`
6. **Hasil pengujian aktual:** 8 tes saldo lulus (formula, abaikan VOID, tak negatif, konsistensi periode, rentang salah ditolak, breakdown hanya ACTIVE, Bendahara boleh lihat/tak boleh ubah).
7. **Masalah:** Tidak ada (bug flush sudah diperbaiki di Phase 7 dan langsung teruji di sini).
8. **Perbaikan:** Tidak ada.
9. **Acceptance criteria:** **LULUS** — saldo = saldo awal + pemasukan − pengeluaran, tidak pernah negatif, kategori terpakai tetap utuh.
10. **Langkah berikutnya:** Phase 9.

### Phase 9 — Financial Reports & Export ✅

1. **Tujuan fase:** Laporan keuangan per periode + ekspor PDF & Excel yang identik dengan tampilan.
2. **Keputusan teknis:** Satu sumber kebenaran (`report_service.build_report`) dipakai layar & ekspor; PDF via ReportLab (landscape A4, kepala identitas desa, area tanda tangan = **ruang pengesahan**, bukan tanda tangan digital); Excel via OpenPyXL (tanggal sebagai tipe tanggal, format `Rp #,##0`, freeze pane); ekspor diaudit (`EXPORT_PDF`/`EXPORT_EXCEL`).
3. **File yang dibuat:** `services/report_service.py`, `services/export_service.py`, `views/report_view.py`, `tests/test_balance_reports.py` (bagian laporan/ekspor).
4. **Implementasi:** 7 jenis laporan (income, expense, cashflow, category, monthly, yearly, balance); preview tabel dinamis + kartu ringkasan; tombol ekspor aktif setelah laporan dibuat.
5. **Perintah:** `.venv\Scripts\python.exe -m pytest tests/test_balance_reports.py -q`
6. **Hasil pengujian aktual:** 15 tes lulus — semua jenis laporan terbangun, total konsisten dengan data mentah, saldo berjalan cashflow benar, PDF valid (`%PDF-`), Excel terbaca OpenPyXL & memuat data, audit ekspor tercatat, Bendahara boleh ekspor.
7. **Masalah:** Laporan pengeluaran selalu kosong — `_report_income` mengabaikan parameter `tx_type` (hardcode `TX_INCOME`).
8. **Perbaikan:** Parameter `tx_type` dipakai (`tx_type or TX_INCOME`); diverifikasi via diagnostik isi file Excel.
9. **Acceptance criteria:** **LULUS** — angka laporan = angka dashboard; ekspor terbuka normal di pembaca PDF/Excel.
10. **Langkah berikutnya:** Phase 10.

### Phase 10 — User Management, Audit Log & Settings ✅

1. **Tujuan fase:** Halaman admin pengguna, log audit, dan pengaturan desa.
2. **Keputusan teknis:** Akun tidak dihapus fisik (nonaktif saja) agar histori tetap utuh; tak bisa menonaktifkan diri sendiri/Admin terakhir; reset password menghasilkan password sementara (tampil sekali, tak masuk audit); audit log read-only; pengaturan desa + saldo awal diaudit.
3. **File yang dibuat:** `views/user_view.py`, `views/audit_view.py`, `views/settings_view.py`.
4. **Implementasi:** Pengguna: daftar/tambah/ubah nama & peran/aktif-nonaktif/reset password; Audit: filter per aksi, 200 entri terakhir, tanpa aksi tulis; Pengaturan: identitas desa (kepala laporan) + saldo awal, hanya Admin mengubah.
5. **Perintah:** `.venv\Scripts\python.exe -m pytest tests/test_ui_smoke.py tests/test_permissions.py -q`
6. **Hasil pengujian aktual:** Navigasi ke halaman `user`, `audit`, `settings` lulus di smoke test; service user/audit/settings teruji di `test_permissions` (permission Bendahara ditolak, dll).
7. **Masalah:** Tidak ada (beberapa bug terkait sudah tertangani di Phase 4–7).
8. **Perbaikan:** Tidak ada.
9. **Acceptance criteria:** **LULUS** — tiga halaman admin tampil, permission teruji, tak ada jalan edit/hapus audit.
10. **Langkah berikutnya:** Phase 11.

### Phase 11 — Backup, Restore, Security & Error Handling ✅

1. **Tujuan fase:** Backup/restore andal + penanganan error ke seluruh aplikasi.
2. **Keputusan teknis:** Backup pakai `sqlite3` backup API (aman terhadap WAL); file divalidasi (integrity check + kelengkapan skema) sebelum dipakai; restore = validasi → safety net → buang WAL lama → salin → reconnect → verifikasi → audit; gagal di tengah → otomatis kembali ke kondisi semula; pesan error ramah pengguna (`AppError.user_message`), rahasia tak pernah tampil.
3. **File yang diubah/dibuat:** `services/backup_service.py` (diperbaiki), `views/backup_view.py`, `tests/test_backup_restore.py`.
4. **Implementasi:** Buat backup (pilih lokasi), daftar backup + status valid, restore dengan konfirmasi ganda, muat-ulang aplikasi setelah restore, semua aksi diaudit (`BACKUP`/`RESTORE`).
5. **Perintah:** `.venv\Scripts\python.exe -m pytest tests/test_backup_restore.py -q`
6. **Hasil pengujian aktual:** 9 tes lulus — backup valid & memuat data, inspect menyebut versi skema, file non-SQLite/ hilang ditolak, Bendahara ditolak, restore mengembalikan kondisi backup (transaksi pasca-backup hilang), file sambilan dibersihkan, file rusak ditolak tanpa menyentuh DB, audit `BACKUP`+`RESTORE` tercatat.
7. **Masalah:** (a) `create_backup` membaca path DB **default**, bukan DB aktif (beda dengan restore); (b) setelah restore, `initialize_database()` dipanggil tanpa path → reconnect ke DB default sehingga data "hilang" (login gagal, audit kosong).
8. **Perbaikan:** (a) `create_backup` memakai `get_current_db_path() or get_database_path()`; (b) semua `initialize_database()` di `restore_backup` diberi argumen `db_path`.
9. **Acceptance criteria:** **LULUS** — backup jalan, restore jalan dua arah dengan verifikasi, DB produksi tak tersentuh tes (semua pakai `KAS_DESA_DATA_DIR` sementara).
10. **Langkah berikutnya:** Phase 12 (QA, PyInstaller, dokumentasi akhir).

### Phase 12 — QA, Deployment & Documentation ✅

1. **Tujuan fase:** Pengujian penerimaan menyeluruh, packaging Windows, dan dokumentasi akhir.
2. **Keputusan teknis:** 14 skenario penerimaan dijalankan sebagai satu alur end-to-end di `tests/test_acceptance.py` (DB sementara, produksi tak tersentuh); mode QA `main.py --smoke-test` (inisialisasi + impor 38 modul tanpa GUI) untuk menguji build; PyInstaller **onedir windowed** via `KasDesa.spec` dengan `collect_data_files` untuk aset CustomTkinter/Matplotlib/ReportLab; dokumentasi 6 dokumen (USER_GUIDE, INSTALLATION, DEVELOPER_GUIDE, DATABASE_BACKUP_RESTORE, TESTING + CHANGELOG).
3. **File yang dibuat/diubah:** `tests/test_acceptance.py`, `KasDesa.spec`, `CHANGELOG.md`, `docs/USER_GUIDE.md`, `docs/INSTALLATION.md`, `docs/DEVELOPER_GUIDE.md`, `docs/DATABASE_BACKUP_RESTORE.md`, `docs/TESTING.md`; `main.py` (mode `--smoke-test`); `README.md` (bagian build + tabel dokumentasi).
4. **Implementasi:** Skenario penerimaan 1–14 (login → CRUD → dashboard → filter → ekspor → audit → backup → restore → proteksi role → restart tanpa kehilangan data) + uji GUI membangun `MainView` untuk Admin & Bendahara (menu Bendahara tidak memuat halaman Admin); build PyInstaller; uji executable (`--smoke-test` exit 0 + startup GUI stabil 8 detik tanpa crash).
5. **Perintah:** `.venv\Scripts\python.exe -m pytest tests -q` · `.venv\Scripts\python.exe -m PyInstaller --noconfirm KasDesa.spec` · `dist\KasDesa\KasDesa.exe --smoke-test`
6. **Hasil pengujian aktual:** **103 passed** (seluruh suite); executable **exit code 0** dengan `SMOKE TEST OK (38 modul, v1.0.0)`; startup GUI proses stabil dan terminate bersih.
7. **Masalah:** (a) `collect_submodules` ditaruh di `datas` di spec PyInstaller → `TypeError` (fungsinya untuk `hiddenimports`); (b) skenario 14 memanggil `initialize_database()` tanpa path → reconnect ke DB default, login "username tidak ditemukan"; (c) ekspektasi tes audit keliru — `BACKUP` ditulis setelah file jadi sehingga tidak ikut terbackup.
8. **Perbaikan:** (a) dipindah ke `hiddenimports`; (b) pakai `get_current_db_path()` sebagai argumen; (c) tes dipecah dua tahap (cek `BACKUP` di DB aktif sebelum restore, `RESTORE` di DB hasil restore).
9. **Acceptance criteria:** **LULUS** — 14 skenario penerimaan lulus, build executable teruji (smoke + GUI), dokumentasi tersedia, tidak ada placeholder.
10. **Langkah berikutnya:** Proyek selesai — serahkan ke pengguna (lihat `docs/USER_GUIDE.md`) / iterasi bila ada masukan.

### Iterasi UI — Responsif & Perapian Visual ✅

1. **Tujuan fase:** Tampilan responsif terhadap resize jendela dan perapian visual menyeluruh (permintaan pengguna: "masih jelek, benerin lagi").
2. **Keputusan teknis:** Verifikasi **visual nyata lewat screenshot** (`PrintWindow`, karena screen capture diblokir game full-screen) + probe tata letak (bandingkan `winfo_height` vs `winfo_reqheight`) — bukan menebak. Tema selalu `light` agar tidak mengikuti tema gelap Windows.
3. **File yang diubah:** `main.py`, `components/stat_card.py`, `components/sidebar.py`, `components/data_table.py`, `views/dashboard_view.py`, `views/transaction_view.py`, `views/report_view.py`, `views/balance_view.py`, `views/audit_view.py`, `views/main_view.py`.
4. **Implementasi:** (a) `set_appearance_mode("light")`; (b) semua `CTkOptionMenu` diberi `corner_radius=6`; (c) filter dashboard/saldo dipindah ke panel putih konsisten; filter transaksi & laporan jadi grid 2 baris; (d) `DataTable` auto-height via `<Configure>` + debounce 120ms; (e) grafik redraw saat lebar panel berubah >20px (debounce 250ms); (f) `minsize(1024, 600)`; (g) kartu dashboard dipadatkan 96px.
5. **Perintah:** `.venv\Scripts\python.exe -m pytest tests -q` · `.venv\Scripts\python.exe _ui_shot.py <halaman> <w> <h>` (skrip screenshot sementara, DB tmp).
6. **Hasil pengujian aktual:** **104 passed**; screenshot 6 halaman kunci diperiksa dan diperbaiki berdasar gambar nyata (Dashboard, Pemasukan, Pengeluaran, Laporan, Saldo, Kategori/Pengaturan).
7. **Masalah:** (a) entry filter gelap (tema gelap Windows bocor); (b) `CTkFrame` default `height=200` → frame kosong menuntut 250px: kartu dashboard menggembung 276px, ruang mati 250px di Laporan, spacer sidebar mendorong info user & Logout keluar layar, **5 kartu halaman Saldo tak pernah di-`grid()` sehingga tidak tampil**; (c) `DataTable._fit_height` tak menghitung header (28px) → pagination terkompres; (d) `border_width`/`button_width` tak didukung `CTkOptionMenu` 5.2.2 → halaman Laporan gagal load; (e) filter 1 baris tumpah di jendela sempit.
8. **Perbaikan:** (a) mode `light` global; (b) frame kosong `height=0` + kartu Saldo di-grid 5 kolom + spacer sidebar `height=0`; (c) rumus `(avail − 16 − 28 − 6) // 28`; (d) parameter tak didukung dihapus, diganti `corner_radius=6`; (e) filter 2 baris (grid, kolom elastis).
9. **Acceptance criteria:** **LULUS** — 104 tes lulus; semua halaman `req ≤ tinggi halaman` (tak ada overflow); screenshot terverifikasi visual.
10. **Langkah berikutnya:** Minta pengguna menguji resize jendela & halaman; iterasi lagi bila ada bagian yang masih kurang rapi.

---

### Refactor UI — Mengikuti Acuan `contoh-aplikasi` ✅

1. **Tujuan fase:** Permintaan pengguna — *"refactor aplikasi yang lama dengan contoh-aplikasi yang telah aku lampirkan"*: samakan tampilan dengan folder acuan (`contoh-aplikasi/src` React/Tailwind + `contoh-aplikasi/python_app` referensi Python), **tanpa mengubah fungsionalitas**.
2. **Keputusan teknis:** Palet/layout disentralisasi ke modul baru `theme.py` (`COLORS`/`LAYOUT`/`FONTS` + `panel()` + `create_emblem_image()`); lambang desa asli dari acuan disalin ke `assets/emblem.jpg` (192×192, 10.785 byte) dan dikemas lewat `KasDesa.spec`; `CTkImage` **tidak** di-cache lintas jendela (PhotoImage-nya terikat root Tk). Tanpa tombol lonceng/tab APBDes baru (akan jadi fitur mati — dilarang).
3. **File yang diubah:** `theme.py` (baru), `components/sidebar.py`, `components/topbar.py`, `components/stat_card.py`, `components/data_table.py`, `views/login_view.py`, `views/dashboard_view.py`, `views/balance_view.py`, `views/report_view.py`, `views/user_view.py`, `views/main_view.py`, `main.py`, `tests/test_ui_smoke.py`, `KasDesa.spec`, `_ui_shot.py`.
4. **Implementasi:** (a) **sidebar** — emblem 40px + "KAS DESA" + subtitle `Desa X · TA tahun`, divider hijau tua, menu tinggi 38px berikon Unicode, item aktif `#1E6B3B` teks putih, Logout transparan `#FECACA`; kartu info user dihapus (identitas pindah ke profile box topbar); (b) **topbar** 58px — judul kiri, kanan tanggal + profile box berbingkai (klik → Ganti Password / Logout); (c) **login** — kartu maks 410px dipusatkan vertikal, pita hijau `#14532D` berlambang emas `#D4A017`, form berlabel tebal, jendela `460×720`; (d) **dashboard** — 4 KPI berlencana ikon + nilai berwarna (primer/secondary/danger/emas), panel grafik tinggi tetap 215px, baris bawah grid 3:1 → "Transaksi Terbaru" + "Ringkasan Saldo Kas"; (e) header `Treeview` jadi terang `#F1F5F9`/`#475569`; (f) geometry utama `1366×768`.
5. **Perintah:** `.venv\Scripts\python.exe -m pytest tests -q` · `.venv\Scripts\python.exe main.py --smoke-test` · `.venv\Scripts\python.exe _ui_shot.py <halaman>` / `_shot_all.py` (12 halaman, DB sementara).
6. **Hasil pengujian aktual:** **104 passed**; smoke test **39 modul OK**; 12 screenshot final tersimpan di `_shots/` — DIAG tiap run membuktikan halaman yang tertangkap = halaman yang diminta (`_current`, judul topbar, menu sidebar aktif).
7. **Masalah:** (a) cache `CTkImage` lintas root Tk → `TclError: image "pyimageN" doesn't exist` saat tes GUI membangun jendela login (muncul belakangan, lolos tes unit); (b) kartu login terpotong di mode "Buat Admin Awal" (4 field) dan menyisakan ruang mati di mode normal; (c) combo laporan melebar (argumen `width` tak berpengaruh, `sticky="ew"` menarik lebar penuh); (d) warna biru `#0EA5E9` di luar palet desain; (e) pewarnaan seluruh baris tabel dashboard terlalu "berisik" dibanding acuan.
8. **Perbaikan:** (a) cache hanya citra PIL (bebas Tk), `CTkImage` dibuat segar tiap pemakaian; (b) geometry `460×720` + kartu dipusatkan vertikal (`expand` tanpa `fill="y"`) + label error hanya dipasang saat ada pesan; (c) combo tanpa `width` + `sticky="w"`; (d) biru → slate netral `#475569`; (e) baris tabel netral (zebra) — pembeda hanya kolom Nominal, sesuai acuan.
9. **Acceptance criteria:** **LULUS** — 104 tes lulus, smoke test lulus, 10 halaman + 2 layar login terbangun & terverifikasi screenshot, fungsionalitas & kontrak tes (`view.sidebar._buttons`, `entry_username`/`entry_password`, navigasi 10 halaman) tidak berubah, tanpa fitur mati.
10. **Langkah berikutnya:** demo ke pengguna; iterasi bila ada bagian yang masih kurang sesuai acuan.

---

### Gerbang Onboarding — Pemasukan & Pengeluaran Terkunci ✅

1. **Tujuan fase:** Ralat pengguna — *"ketika user baru pertama kali memakai aplikasi ini, maka disable-kan fitur pengeluaran dan pemasukan, dengan notif peringatan agar user melengkapi data desa terlebih dahulu dan memasukkan saldo awal. Jika user telah melengkapi data desa dan saldo awal, maka aktifkan fitur pengeluaran dan pemasukan."*
2. **Keputusan teknis:** Kriteria "lengkap" = `village_name` terisi (non-kosong) **DAN** `starting_balance > 0` — keduanya adalah nilai awal seed (`""` / `0`), sehingga DB baru selalu dianggap belum lengkap, sedangkan data lama (sudah terisi) tidak pernah terkunci. Enforcement **berlapis**: service layer menolak (`BusinessRuleError`) dan UI menonaktifkan menu + menampilkan peringatan; halaman transaksi tetap bisa *dibangun* saat navigasi programatik (kontrak tes tidak boleh rusak). `BusinessRuleError` diberi `__init__` seperti `ValidationError` supaya pesan spesifik tampil di toast (selama ini `user_message` selalu jatuh ke pesan generik kelas).
3. **File yang diubah:** `services/settings_service.py` (baru: `ONBOARDING_HINT`, `missing_setup_items()`, `is_onboarding_complete()`), `services/transaction_service.py` (cek gerbang di `create_transaction`), `core/exceptions.py` (`BusinessRuleError.__init__`), `components/sidebar.py` (`GATED_MENU_KEYS`, `set_gated()`, `_style_buttons()`, callback `on_gated`), `views/main_view.py` (`_on_gated_menu()`, `refresh_gate()`, wiring callback), `views/transaction_view.py` (banner peringatan + kunci tombol aksi), `views/settings_view.py` & `views/balance_view.py` (callback `on_settings_changed` setelah simpan), `_ui_shot.py` (mode `gate`), `tests/*` (fixture melengkapi data desa), `tests/test_onboarding_gate.py` (baru, 6 tes).
4. **Implementasi:** (a) `settings_service.is_onboarding_complete()` = `nama desa terisi` ∧ `saldo awal > 0`; (b) `create_transaction` melempar `BusinessRuleError(ONBOARDING_HINT)` sebelum validasi; (c) sidebar meredupkan menu transaksi (`set_gated` — kini hanya satu menu `transaction` setelah penggabungan; saat fase ini masih `income`/`expense`) dan kliknya memicu toast `warning` lalu diarahkan ke halaman Pengaturan Desa; (d) halaman transaksi menampilkan banner kuning "Fitur … belum aktif" + daftar komponen yang kurang + tombol "Buka Pengaturan Desa", tombol **Tambah** jadi abu-abu `disabled`, dan seluruh tombol aksi ikut terkunci; (e) setelah pengaturan/saldo awal disimpan, `refresh_gate()` menghitung ulang → menu aktif kembali + toast sukses "Data desa lengkap — fitur Pemasukan & Pengeluaran aktif."
5. **Perintah:** `.venv\Scripts\python.exe -m pytest tests -q` · `.venv\Scripts\python.exe main.py --smoke-test` · `.venv\Scripts\python.exe _ui_shot.py <halaman> 1366 768 gate` (screenshot mode gerbang, DB sementara) · `pyinstaller --noconfirm KasDesa.spec`.
6. **Hasil pengujian aktual:** **110 passed** (104 lama + 6 baru); smoke test **39 modul OK**; rebuild `dist\KasDesa\KasDesa.exe` → `--smoke-test` **exit 0**.
7. **Masalah:** (a) fixture tes hanya mengisi `starting_balance` → gerbang mengunci hampir semua tes transaksi; (b) skenario penerimaan membuat transaksi **sebelum** pengaturan diisi (baris 78 vs 92) — urutan langkah bertabrakan dengan aturan baru; (c) banner peringatan terpakai **setelah** seluruh widget dibangun sehingga muncul di bawah halaman, bukan di bawah header; (d) tombol **Tambah** `state="disabled"` tetap terlihat hijau/merah segar (CTkButton tidak mengaburkan latar) sehingga pengguna tak bisa melihat bahwa fitur mati; (e) `BusinessRuleError("pesan spesifik")` tidak pernah tampil — `user_message` tetap pesan generik kelas.
8. **Perbaikan:** (a) fixture `test_transactions`/`test_balance_reports`/`test_backup_restore` mengisi `village_name="Desa Uji"`; (b) skenario penerimaan menyelesaikan data desa + saldo awal tepat setelah login Bendahara (sebelum transaksi pertama) + asersi `is_onboarding_complete()`; (c) banner dipasang dengan `pack(..., before=self.filter_panel)` agar selalu di bawah header; (d) tombol Tambah diberi `fg_color="#94A3B8"` saat terkunci dan dikembalikan ke warna aslinya saat aktif; (e) `BusinessRuleError.__init__` menyalin pesan ke `user_message`.
9. **Acceptance criteria:** **LULUS** — DB baru → menu Pemasukan/Pengeluaran meredup, klik → notif peringatan + halaman Pengaturan, `create_transaction` ditolak pesan ramah; setelah nama desa + saldo awal terisi → menu aktif, banner hilang, tombol Tambah normal, transaksi bisa dibuat; data lama yang sudah lengkap tidak terkunci; 110 tes + smoke test lulus; 3 screenshot mode gerbang (`settings_gate` + `income_gate`/`expense_gate` — dua yang terakhir kemudian digantikan `transaction_gate` setelah menu digabung) terverifikasi visual.
10. **Langkah berikutnya:** demo gerbang ke pengguna (DB produksi `Umbulharjo` sudah lengkap → tidak terpengaruh); bila ada permintaan lain, iterasi lagi.

---

### Satu Halaman Transaksi (Pemasukan + Pengeluaran) + Ralat Laporan ✅

1. **Tujuan fase:** Ralat pengguna ganda — *(1) "gabungkan fitur Pengeluaran & Pemasukan ke dalam satu form tambah transaksi, alih-alih memenuhi sidebar"; (2) "perbaiki laporan yang belum berfungsi — filter tab laporan dan fitur export tidak bekerja".*
2. **Keputusan teknis:** Menu sidebar `income` + `expense` diganti **satu** menu `transaction` ("Transaksi", ikon `⇄`) — `GATED_MENU_KEYS` ikut jadi satu elemen sehingga gerbang onboarding tetap bekerja tanpa perubahan aturan. `TransactionPage(transaction_type=None)` = mode gabungan: filter **Tipe** (Semua/Pemasukan/Pengeluaran), kolom **Tipe** di tabel, ringkasan dua arah, dan **field `tipe` di form tambah** yang mengganti daftar kategori + label "Sumber / Penerima" secara dinamis lewat callback `on_change` pada `FormDialog`. Saat **mengubah**, tipe dikunci (hanya satu nilai) karena `update_transaction` tidak mengubah tipe. `list_transactions` menerima `"ALL"` (tanpa filter tipe) untuk mode gabungan. Halaman bertipe tunggal (`transaction_type="INCOME"/"EXPENSE"`) masih didukung penuh oleh class yang sama.
3. **File yang diubah:** `components/sidebar.py` (`MENU_ITEMS`, `GATED_MENU_KEYS`), `views/main_view.py` (`PAGE_TITLES`, `_create_page`, pesan gerbang), `views/dashboard_view.py` (tombol cepat → `transaction`), `views/transaction_view.py` (mode gabungan: filter tipe, kolom tipe, form bertipe, ringkasan), `components/form_dialog.py` (`_labels` + `on_change` per combo), `services/transaction_service.py` (`list_transactions` menerima `"ALL"`), `views/report_view.py` (ralat render + filter jenis/kategori), `tests/*` (navigasi `transaction`), `tests/test_merged_ui.py` (baru, 4 tes), `_ui_shot.py` & `_shot_all.py` (halaman `transaction`, render laporan otomatis).
4. **Implementasi laporan:** akar masalah = `key, val = c["key"], row.get(key, "")` di `ReportView._render` membuat `key` jadi **variabel lokal fungsi** → `UnboundLocalError` pada pembacaan pertama → tabel tak pernah terisi → tombol ekspor tak pernah menyala (filter jenis sebenarnya memanggil `build_report`, tapi hasilnya dibuang). Diperbaiki dengan `col_key` terpisah + guard `_render` (render gagal → laporan dianggap gagal, ekspor tetap mati). Filter jenis kini punya handler `_on_type_change` (menyesuaikan daftar kategori: pemasukan→kategori INCOME, pengeluaran→kategori EXPENSE, "Ringkasan Saldo" menonaktifkan filter kategori karena memang diabaikan), dan kategori yang dipilih benar-benar diteruskan sebagai `category_id`.
5. **Perintah:** `.venv\Scripts\python.exe -m pytest tests -q` · `.venv\Scripts\python.exe main.py --smoke-test` · `.venv\Scripts\python.exe _ui_shot.py transaction 1366 768` (+ `gate`) · `.venv\Scripts\python.exe _ui_shot.py report 1366 768`.
6. **Hasil pengujian aktual:** **112 passed** (110 lama + 2 baru di `tests/test_merged_ui.py` — pemeriksaan transaksi digabung jadi satu tes agar jumlah root Tk berkurang: sidebar satu menu + satu form dua tipe + filter tipe dalam satu jendela; filter + ekspor laporan dalam tes kedua); smoke test **39 modul OK**; screenshot `transaction_1726x1007.png`, `transaction_gate_1726x1007.png`, `report_1726x1007.png` terverifikasi visual (judul halaman cocok, ringkasan 4 kartu + tabel laporan terisi, tombol ekspor menyala).
7. **Masalah:** (a) `_render` laporan melempar `UnboundLocalError: key` → seluruh fitur laporan tampak mati; (b) filter jenis laporan tak punya handler (combo tak mengubah apa pun saat dipanggil programatis) dan daftar kategori memuat kategori kedua tipe + kategori nonaktif; (c) penggabungan menu membuat kontrak tes (`sidebar._buttons`, navigasi 10 halaman, gerbang) menunjuk key `income`/`expense` yang sudah tidak ada.
8. **Perbaikan:** (a) pemisahan `col_key` + guard render; (b) `_on_type_change` → `_reload_categories()` (aktif saja, per tipe, filter kategori nonaktif untuk "Ringkasan Saldo"); (c) semua kontrak diperbarui ke key `transaction` (`test_ui_smoke`, `test_acceptance`, `test_onboarding_gate`, `_shot_all.py`).
9. **Acceptance criteria:** **LULUS** — sidebar hanya menampilkan menu **Transaksi** (tanpa Pemasukan/Pengeluaran terpisah); satu form bisa menyimpan INCOME (`IN-…`) dan EXPENSE (`EXP-…`) sekaligus; ganti tipe di form memindahkan daftar kategori; filter Tipe menyaring tabel & kategori; ke-7 jenis laporan menghasilkan laporan valid dengan toast sukses, tombol **Ekspor PDF/Excel** menyala, ekspor menulis berkas `.pdf`/`.xlsx` non-kosong; tanggal salah ditolak tanpa merusak laporan tampilan; 112 tes + smoke test 39 modul lulus; 3 screenshot terverifikasi visual.
10. **Langkah berikutnya:** commit & push oleh pengguna (git tidak tersedia di PATH sesi ini).

---

### Ekspor Laporan: Pilih Lokasi Simpan + Buka File Explorer ✅

1. **Tujuan fase:** Permintaan pengguna — *"hasil ekspor laporan (excel dan pdf) disimpan kemana? biar user yang memilih, buat ketika file diekspor langsung membuka tab file explorer agar user bisa bebas memilih mau menyimpan dimana dokumen tersebut."*
2. **Keputusan teknis:** Ekspor tetap di `export_service` (service layer + permission + audit); **pemilihan lokasi** adalah urusan view: `ReportView._ask_save_path(ext)` memanggil `filedialog.asksaveasfilename` dengan `initialdir` = folder `exports\` dan `initialfile` = `export_service.default_export_path(...)`. Pengembalian string kosong = batal (toast info, tidak ada file). Setelah sukses → `utils.paths.reveal_in_explorer(path)`: `explorer /select,<file>` (Windows), `open -R` (macOS), `xdg-open` folder induk (Linux); kegagalan hanya `logger.exception` + return `False` — **ekspor yang sudah berhasil tidak dianggap gagal**. Toast sukses menampilkan path lengkap.
3. **File yang diubah:** `utils/paths.py` (tambah `reveal_in_explorer` + import `logging`/`subprocess`), `views/report_view.py` (`_ask_save_path`, `_export_pdf`, `_export_excel`, import `Path`/`filedialog`/`reveal_in_explorer`), `tests/test_merged_ui.py` (patch `_ask_save_path` + `reveal_in_explorer` — tanpa jendela dialog/Explorer — plus tes pembatalan), dokumentasi (`README.md`, `CHANGELOG.md`, `docs/USER_GUIDE.md`, `docs/TESTING.md`, `docs/01-requirement-analysis.md` FR-F9, `docs/02-system-design.md` §7.6).
4. **Implementasi:** `export_pdf`/`export_excel` sudah menerima parameter `path` → view meneruskan pilihan pengguna; nama bawaan laporan tetap ditawarkan agar pengguna tinggal klik Simpan. Backup/restore **tidak** diubah (sudah memakai dialog sejak awal).
5. **Perintah:** `.venv\Scripts\python.exe -m pytest tests -q` · `.venv\Scripts\python.exe main.py --smoke-test`.
6. **Hasil pengujian aktual:** **112 passed**; smoke test **39 modul OK**. Tes ekspor memverifikasi: dialog dipanggil dengan ekstensi `pdf`/`xlsx`, file non-kosong tertulis ke path pilihan, `reveal_in_explorer` dipanggil 2×, dan membatalkan dialog → toast "dibatalkan" tanpa file baru.
7. **Masalah:** (a) ekspor sebelumnya selalu menulis otomatis ke `%LOCALAPPDATA%\KasDesa\exports\` — pengguna tidak bisa memilih & tidak tahu di mana file berada; (b) docstring berisi `\`` → `SyntaxWarning: invalid escape sequence`.
8. **Perbaikan:** (a) dialog "Simpan sebagai…" + buka Explorer; (b) docstring ditulis ulang tanpa backslash.
9. **Acceptance criteria:** **LULUS** — dialog muncul dengan folder default `exports\`; memilih lokasi menulis file di lokasi itu; setelah tersimpan Explorer terbuka menunjuk file; membatalkan tidak menulis file; 112 tes + smoke 39 modul lulus.
10. **Langkah berikutnya:** commit & push oleh pengguna.

---

## Masalah & Perbaikan

| # | Fase | Masalah | Perbaikan |
|---|------|---------|-----------|
| 1 | 3 | Kutip ganda `python -c` rusak di cmd Windows | Pindah ke file tes pytest |
| 2 | 4 | `select(Role).first()` mengembalikan `Row`, bukan objek Role | `.scalars().first()` |
| 3 | 5 | `DetachedInstanceError` akses `user.role` setelah session tutup | `lazy="selectin"` + set relasi eksplisit |
| 4 | 5 | Audit login gagal ikut ter-rollback | Audit ditulis di transaksi terpisah |
| 5 | 6 | ttk menolak `anchor="right"` | Diganti `e` (east) |
| 6 | 6 | Tabel laporan rusak saat render ulang | Tabel lama di-destroy, baru dibuat |
| 7 | 7 | **Perubahan data hilang**: objek di-`expunge` sebelum `flush` (5 titik) | `db.flush()` sebelum `db.expunge()` |
| 8 | 7 | Tes pengeluaran gagal karena saldo awal default 0 | Fixture menyetel saldo awal |
| 9 | 9 | Laporan pengeluaran selalu kosong (`TX_INCOME` hardcode) | Pakai parameter `tx_type` |
| 10 | 11 | `create_backup` membaca path DB default, bukan DB aktif | Pakai `get_current_db_path() or get_database_path()` |
| 11 | 11 | Setelah restore, `initialize_database()` tanpa path → DB "kosong" | Semua panggilan diberi `db_path` |
| 12 | 12 | `collect_submodules` di `datas` (KasDesa.spec) → `TypeError` | Pindah ke `hiddenimports` |
| 13 | 12 | Skenario 14 tanpa path → reconnect ke DB default | Pakai `get_current_db_path()` |
| 14 | 12 | `LoginWindow` crash saat runtime: `pack(**PAD, pady=...)` → `pady` ganda (lolos tes — tak ada tes yang membangun jendela login) | Dipolakan `pack(**{**PAD, "pady": ...})` + tes regresi `test_login_window_builds` (mode setup & login) |
| 15 | UI | Tema gelap Windows bocor ke entry/filter (tampilan "acak-acakan") | `ctk.set_appearance_mode("light")` di `main.py` (dan skrip screenshot) |
| 16 | UI | `CTkFrame` default `height=200` → frame kosong menuntut 250px: kartu dashboard menggembung 276px, ruang mati 250px di Laporan, spacer sidebar mendorong info user & Logout keluar layar, **5 kartu halaman Saldo tidak pernah di-`grid()` sehingga tak tampil sama sekali** | Frame kosong diberi `height=0`; kartu Saldo di-grid (5 kolom); spacer sidebar `height=0` |
| 17 | UI | `DataTable._fit_height` tidak menghitung tinggi header tabel (28px) → permintaan tinggi melebihi ruang, pagination & baris bawah terkompres | Rumus `(avail − 16 − 28 − 6) // 28` + margin aman |
| 18 | UI | Filter transaksi/laporan 1 baris tumpah di jendela sempit; filter dashboard/saldo nyampur di dalam judul; combo tanpa bingkai | Filter 2 baris (grid), panel filter putih konsisten di semua halaman, `corner_radius=6` pada semua `CTkOptionMenu` |
| 19 | Refactor | Cache `CTkImage` lintas root Tk → `TclError: image "pyimageN" doesn't exist` (lolos tes unit, muncul saat tes GUI membangun jendela login) | Cache hanya citra PIL; `CTkImage` dibuat segar per pemakaian |
| 20 | Refactor | Kartu login terpotong di mode "Buat Admin Awal" (4 field) & menyisakan ruang mati besar di mode normal | Jendela `460×720`, kartu dipusatkan vertikal, label error hanya dipasang saat ada pesan |
| 21 | Refactor | Combo laporan melebar (`sticky="ew"` + `width` tak berpengaruh) & warna biru `#0EA5E9` di luar palet | `sticky="w"` tanpa `width`; biru → slate netral `#475569` |
| 22 | Gerbang | Fixture tes hanya mengisi `starting_balance` → gerbang onboarding mengunci hampir semua tes transaksi | Fixture `test_transactions`/`test_balance_reports`/`test_backup_restore` juga mengisi `village_name` |
| 23 | Gerbang | Skenario penerimaan membuat transaksi sebelum pengaturan desa diisi | Langkah pelengkapan data desa + saldo awal dipindah ke awal (setelah login Bendahara) + asersi gerbang |
| 24 | Gerbang | Banner peringatan terpasang setelah seluruh widget → muncul di bawah halaman; tombol **Tambah** tetap terlihat aktif saat `state="disabled"`; pesan spesifik `BusinessRuleError` tidak tampil di toast | `pack(before=self.filter_panel)`; warna tombol diganti `#94A3B8` saat terkunci; `BusinessRuleError.__init__` menyalin pesan ke `user_message` |
| 25 | Laporan | `ReportView._render` memakai penugasan gabungan `key, val = c["key"], …` → `key` jadi variabel lokal fungsi → `UnboundLocalError` saat render baris pertama → tabel laporan tak pernah tampil & tombol ekspor tak pernah aktif (filter & ekspor dianggap "tidak berfungsi") | Pisahkan `col_key`; bila render gagal laporan dianggap gagal (`_report = None`) sehingga ekspor tidak pernah menyala untuk laporan yang tak tampil |
| 26 | Laporan | Combo **Jenis Laporan** tak punya handler (nilai berubah tapi tak ada efek saat dipanggil programatis) dan daftar kategori memuat kategori kedua tipe + kategori nonaktif; "Ringkasan Saldo" menawarkan filter kategori yang diabaikan | `command=_on_type_change` → `_reload_categories()` (hanya kategori aktif, mengikuti tipe); filter kategori dinonaktifkan untuk "Ringkasan Saldo" |
| 27 | Transaksi | Sidebar dipenuhi dua menu (Pemasukan & Pengeluaran) sehingga form juga terpisah per tipe | Satu menu **Transaksi** + satu form bertipe (`tipe` combo → kategori & label sumber ikut berubah); `list_transactions("ALL")` untuk mode gabungan; kontrak tes dipindah ke key `transaction` |
| 28 | Testing | Pembuatan root Tk berulang di Windows bisa gagal membaca berkas Tcl (`RuntimeError: Can't find a usable tk.tcl` / `TclError: invalid command name "tcl_findLibrary"`, matplotlib#29119) secara intermiten sebagai tes acak yang gagal | (a) pemeriksaan UI transaksi digabung ke **satu jendela per tes** + `_destroy()` memberi jeda 0,15 dtk; (b) `tests/conftest.py` me-retry singkat pembuatan interpreter Tcl hanya untuk kegagalan inisialisasi yang dikenal — kegagalan lain tetap melempar; lingkungan, bukan aplikasi |

## Checklist Definition of Done

- [x] Fase 1–12 selesai
- [x] Requirement & business rules terdokumentasi
- [x] ERD & skema database tersedia
- [x] Struktur modular
- [x] Login/logout, hash password, hak akses teruji
- [x] CRUD pemasukan/pengeluaran/kategori
- [x] Saldo benar & rekonsiliable
- [x] Dashboard data-database, filter berfungsi
- [x] Laporan PDF & Excel
- [x] Manajemen pengguna, audit log, pengaturan desa
- [x] Backup/restore teruji
- [x] Unit & integration tests lulus (**112 passed**)
- [x] Skenario GUI diuji (otomatis: smoke test + acceptance per role)
- [x] Dokumentasi tersedia (README + 5 dokumen `docs/` + CHANGELOG)
- [x] Build executable diuji (`--smoke-test` exit 0 + startup GUI stabil)
- [x] Tidak ada placeholder
- [x] Refactor UI mengikuti acuan `contoh-aplikasi` (104 tes + smoke test
      39 modul + 12 screenshot final terverifikasi)
- [x] Gerbang onboarding: Pemasukan & Pengeluaran terkunci sampai data
      desa + saldo awal lengkap, lalu aktif kembali (110 tes + smoke test
      39 modul + 3 screenshot mode gerbang)
- [x] Satu halaman & satu form Transaksi (Pemasukan + Pengeluaran) —
      sidebar tak lagi dipenuhi menu tipe; filter & ekspor laporan
      berfungsi (112 tes + smoke test 39 modul + 3 screenshot)

> **Catatan jujur:** sebagian besar uji GUI dilakukan otomatis (smoke
> test + acceptance per role). Uji interaktif pertama di mesin ini
> **sudah dijalankan**: layar setup Admin (`coba_admin`) → login →
> MainView → tutup normal, tanpa error (log 07/12/2026 13:10–13:14).
> Setelah refactor UI, screenshot 12 tampilan (10 halaman + 2 layar
> login) dijalankan lewat `_ui_shot.py`/`_shot_all.py` dengan DB
> sementara; DIAG tiap run memastikan halaman yang tertangkap sama
> dengan halaman yang diminta. Checklist lengkap di `docs/TESTING.md`
> bagian 4 (form, dialog, ekspor, backup/restore, resize) tetap
> disarankan sebelum dipakai produksi.
