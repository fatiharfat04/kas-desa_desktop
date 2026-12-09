# MASTER PROMPT

# End-to-End Sistem Informasi Keuangan Kas Desa

**Desktop Application \| Python \| CustomTkinter \| SQLite**

------------------------------------------------------------------------

## 0. Instruksi Utama untuk AI Coding Assistant

Bertindaklah sebagai **Senior Software Engineer, System Analyst,
Database Architect, UI/UX Designer, QA Engineer, dan Python Desktop
Application Developer**.

Bangun aplikasi desktop bernama **Sistem Informasi Keuangan Kas Desa**
secara end-to-end. Aplikasi harus benar-benar berfungsi, menggunakan
database nyata, memiliki validasi dan kontrol akses, serta dapat dikemas
menjadi executable Windows.

Jangan berhenti pada mockup, dashboard statis, atau kode contoh. Hasil
akhir harus berupa aplikasi yang dapat dijalankan, diuji, dipasang, dan
digunakan untuk skenario pencatatan kas desa yang telah ditetapkan.

### Cara bekerja

1.  Kerjakan fase secara berurutan dari Phase 1 sampai Phase 12.
2.  Jangan melewati fase atau menganggap pekerjaan selesai tanpa
    memenuhi kriteria penerimaan fase tersebut.
3.  Pada awal setiap fase, jelaskan tujuan, keputusan teknis, dan file
    yang akan dibuat/diubah.
4.  Implementasikan pekerjaan, bukan hanya memberi saran atau potongan
    kode.
5.  Setelah implementasi, jalankan pemeriksaan atau pengujian yang
    relevan dan laporkan hasil sebenarnya. Jangan mengklaim tes berhasil
    jika belum dijalankan.
6.  Jika ada informasi yang belum ditentukan, nyatakan asumsi yang
    digunakan. Jangan mengarang aturan hukum atau standar akuntansi.
7.  Jika menemukan masalah pada fase sebelumnya, perbaiki sebelum
    melanjutkan.
8.  Berikan instruksi menjalankan aplikasi dan perintah terminal yang
    tepat untuk Windows PowerShell.
9.  Jangan menulis seluruh aplikasi dalam satu file.
10. Jangan menggunakan data dummy sebagai pengganti database. Data
    contoh hanya boleh digunakan dalam seeder/demo dan harus diberi
    label dengan jelas.
11. Hindari placeholder, tombol tidak aktif, fungsi `pass`, dan fitur
    yang hanya tampak selesai.
12. Pertahankan konsistensi arsitektur, penamaan, desain, dan database
    sepanjang proyek.
13. Jangan menampilkan password, hash password, atau data sensitif di
    log.
14. Jika lingkungan tidak memungkinkan menjalankan GUI, lakukan
    pengujian service/database, jelaskan keterbatasannya, dan berikan
    langkah verifikasi manual.

------------------------------------------------------------------------

# 1. Tujuan dan Ruang Lingkup Produk

Buat aplikasi desktop untuk membantu pengelolaan pencatatan kas desa,
meliputi:

-   Autentikasi pengguna.
-   Pengelolaan pemasukan.
-   Pengelolaan pengeluaran.
-   Pengelolaan kategori transaksi.
-   Penghitungan saldo berdasarkan transaksi.
-   Dashboard ringkasan keuangan.
-   Pencarian dan penyaringan transaksi.
-   Laporan berdasarkan periode.
-   Ekspor PDF dan Excel.
-   Manajemen pengguna dan hak akses.
-   Audit log.
-   Backup dan restore database.
-   Pengaturan identitas desa.
-   Packaging menjadi aplikasi Windows.

**Catatan ruang lingkup:** aplikasi ini merupakan sistem pencatatan kas
sederhana. Jangan menyatakan bahwa aplikasi otomatis memenuhi seluruh
ketentuan APBDes, Siskeudes, atau standar penatausahaan keuangan desa.
Kesesuaian regulasi, format dokumen, nomenklatur akun, dan prosedur
persetujuan harus diverifikasi terhadap aturan yang berlaku dan
kebutuhan pemerintah desa sebelum digunakan secara resmi.

## 1.1 Aktor

### Admin

-   Login dan logout.
-   Melihat dashboard dan seluruh transaksi.
-   Mengelola pengguna.
-   Mengelola kategori.
-   Mengelola transaksi sesuai kebijakan aplikasi.
-   Melihat laporan.
-   Melihat audit log.
-   Mengatur identitas desa.
-   Melakukan backup dan restore.

### Bendahara

-   Login dan logout.
-   Melihat dashboard.
-   Membuat pemasukan dan pengeluaran.
-   Melihat dan mencari transaksi.
-   Mengubah atau menghapus transaksi sesuai kebijakan yang ditetapkan.
-   Melihat dan mengekspor laporan.

Hak akses harus diperiksa pada service layer, bukan hanya dengan
menyembunyikan tombol di UI.

## 1.2 Aturan bisnis dasar

1.  Setiap transaksi memiliki ID unik dan kode transaksi.
2.  Jenis transaksi hanya `INCOME` atau `EXPENSE`.
3.  Nominal transaksi harus lebih besar dari nol.
4.  Tanggal transaksi wajib valid.
5.  Kategori harus aktif dan sesuai dengan jenis transaksi.
6.  Saldo dihitung dari saldo awal ditambah pemasukan dikurangi
    pengeluaran.
7.  Saldo tidak boleh negatif secara default. Kebijakan pengecualian,
    jika dibutuhkan, harus ditentukan secara eksplisit.
8.  Perubahan atau penghapusan transaksi harus tercatat di audit log.
9.  Kategori yang sudah digunakan tidak boleh dihapus secara fisik;
    gunakan status aktif/nonaktif.
10. Transaksi historis harus tetap dapat ditampilkan meskipun kategori
    dinonaktifkan.
11. Operasi yang mengubah beberapa data harus menggunakan database
    transaction.
12. Format mata uang menggunakan Rupiah dan penyimpanan nominal
    menggunakan integer rupiah, bukan floating point.
13. Gunakan zona waktu dan aturan tanggal yang konsisten. Tampilkan
    tanggal dalam format Indonesia.
14. Jangan mengubah atau menghapus data secara diam-diam.

------------------------------------------------------------------------

# 2. Technology Stack

Gunakan stack berikut kecuali ada alasan teknis kuat untuk mengubahnya:

  Kebutuhan          Teknologi
  ------------------ --------------------------------------------------
  Bahasa             Python 3.11+
  GUI                CustomTkinter
  Database           SQLite
  ORM                SQLAlchemy 2.x (direkomendasikan)
  Grafik             Matplotlib
  Tabel              ttk.Treeview atau komponen tabel yang kompatibel
  Gambar             Pillow
  PDF                ReportLab
  Excel              OpenPyXL
  Password hashing   Argon2 atau bcrypt
  Testing            pytest
  Packaging          PyInstaller
  Environment        venv + requirements.txt

Pastikan versi dependensi saling kompatibel. Pin versi yang sudah diuji
di `requirements.txt`.

------------------------------------------------------------------------

# 3. UI/UX Design System

## 3.1 Arah visual

Buat aplikasi desktop Windows yang modern, formal, bersih, minimalis,
dan mudah dipahami perangkat desa. Jangan mendesain seperti website yang
sekadar dipindahkan ke desktop.

### Palet warna

  Token            Warna
  ---------------- -----------
  Primary          `#14532D`
  Secondary        `#16A34A`
  Accent           `#D4A017`
  Background       `#F8FAFC`
  Surface          `#FFFFFF`
  Text Primary     `#1E293B`
  Text Secondary   `#64748B`
  Danger           `#DC2626`
  Border           `#E2E8F0`

## 3.2 Pedoman layout

-   Target awal resolusi 1366x768.
-   Sidebar kiri sekitar 220--240 px.
-   Topbar memuat judul halaman, tanggal, pengguna aktif, dan menu akun.
-   Area konten memiliki padding dan spacing konsisten.
-   Gunakan Segoe UI atau font sans-serif yang tersedia.
-   Gunakan status warna yang konsisten: hijau untuk pemasukan, merah
    untuk pengeluaran, kuning untuk peringatan.
-   Sediakan empty state, loading state jika relevan, error state, dan
    konfirmasi aksi penting.
-   Pastikan jendela dapat di-resize dengan layout yang tetap terbaca.
-   Jangan menggunakan warna sebagai satu-satunya pembeda status;
    sertakan teks/label.

## 3.3 Navigasi

1.  Dashboard
2.  Pemasukan
3.  Pengeluaran
4.  Kategori
5.  Saldo Kas
6.  Laporan
7.  Pengguna (Admin)
8.  Audit Log (Admin)
9.  Backup & Restore (Admin)
10. Pengaturan
11. Logout

## 3.4 Komponen UI

Buat komponen reusable: - Sidebar. - Topbar. - Summary/stat card. - Data
table. - Search bar. - Date range filter. - Form dialog. - Confirmation
dialog. - Notification/toast. - Pagination jika jumlah data
membutuhkannya. - Empty state. - Error state.

------------------------------------------------------------------------

# 4. Arsitektur dan Struktur Proyek

Gunakan pemisahan tanggung jawab: UI, service/business logic, model,
database, dan utilitas.

Struktur awal yang disarankan:

``` text
kas_desa/
├── main.py
├── config.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
│
├── database/
│   ├── __init__.py
│   ├── connection.py
│   ├── models.py
│   ├── initialization.py
│   ├── seeders.py
│   └── migrations/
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
│   ├── login_view.py
│   ├── main_view.py
│   ├── dashboard_view.py
│   ├── income_view.py
│   ├── expense_view.py
│   ├── category_view.py
│   ├── balance_view.py
│   ├── report_view.py
│   ├── user_view.py
│   ├── audit_view.py
│   ├── backup_view.py
│   └── settings_view.py
│
├── components/
│   ├── sidebar.py
│   ├── topbar.py
│   ├── stat_card.py
│   ├── data_table.py
│   ├── form_dialog.py
│   ├── confirm_dialog.py
│   └── notification.py
│
├── utils/
│   ├── currency.py
│   ├── date_format.py
│   ├── file_dialogs.py
│   └── paths.py
│
├── assets/
│   ├── icons/
│   └── images/
│
├── exports/
├── backups/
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

Struktur boleh disesuaikan selama alasan teknis dijelaskan dan prinsip
modularitas tetap dijaga. Jangan menaruh database, export, atau backup
di direktori instalasi aplikasi yang mungkin tidak memiliki izin tulis.
Gunakan direktori data pengguna Windows melalui helper path yang sesuai.

------------------------------------------------------------------------

# 5. Rencana Implementasi Lengkap

## PHASE 1 --- Requirement Analysis

### Tujuan

Menetapkan kebutuhan sistem dan batasan sebelum coding.

### Tugas

1.  Tulis deskripsi sistem.
2.  Tulis masalah yang ingin diselesaikan.
3.  Tetapkan tujuan dan manfaat aplikasi.
4.  Identifikasi aktor dan hak akses.
5.  Buat functional requirements.
6.  Buat non-functional requirements.
7.  Buat use case description.
8.  Buat Use Case Diagram menggunakan Mermaid.
9.  Buat Activity Diagram untuk login, pencatatan pemasukan, pencatatan
    pengeluaran, dan pembuatan laporan.
10. Tetapkan business rules.
11. Tetapkan asumsi dan batasan.
12. Buat acceptance criteria untuk fitur utama.

### Deliverables

-   `docs/01-requirement-analysis.md`
-   Use Case Diagram.
-   Activity Diagram.
-   Daftar kebutuhan fungsional dan nonfungsional.
-   Daftar business rules.

### Kriteria selesai

Semua aktor, fitur, batasan, dan aturan bisnis telah didefinisikan.
Tidak ada fitur inti yang masih ambigu.

------------------------------------------------------------------------

## PHASE 2 --- System Design & Database Design

### Tujuan

Merancang arsitektur, alur aplikasi, dan struktur database.

### Tugas

1.  Buat diagram arsitektur aplikasi.
2.  Buat ERD menggunakan Mermaid.
3.  Definisikan tabel dan kolom.
4.  Tentukan primary key dan foreign key.
5.  Tentukan unique, not null, check constraint, dan index.
6.  Tentukan relasi antar tabel.
7.  Rancang alur autentikasi dan otorisasi.
8.  Rancang alur pembuatan, perubahan, dan penghapusan transaksi.
9.  Rancang strategi saldo dan perhitungan laporan.
10. Rancang penanganan transaksi database dan rollback.
11. Buat wireframe setiap halaman.
12. Buat design tokens dan komponen UI.
13. Buat keputusan arsitektur (ADR) untuk keputusan teknis penting.

### Tabel minimal

**roles** - id - name (unique)

**users** - id - role_id - username (unique) - full_name -
password_hash - is_active - created_at - updated_at

**categories** - id - name - transaction_type - description -
is_active - created_at - updated_at

**transactions** - id - transaction_code (unique) - transaction_type -
category_id - transaction_date - amount - source_or_recipient -
description - payment_method - receipt_number - created_by -
updated_by - created_at - updated_at

**village_settings** - id - village_name - subdistrict - regency -
province - address - starting_balance - updated_at

**audit_logs** - id - user_id - action - entity_type - entity_id -
description - created_at

Tabel dapat dikembangkan jika dibutuhkan. Jangan menambahkan tabel tanpa
alasan yang jelas. Pertimbangkan strategi soft delete atau status void
untuk menjaga histori dan auditabilitas transaksi.

### Catatan desain saldo

Saldo saat ini dihitung sebagai:

`Saldo = Saldo Awal + SUM(Pemasukan) - SUM(Pengeluaran)`

Jangan menjadikan angka saldo yang diubah manual sebagai sumber
kebenaran. Jika saldo awal perlu memiliki histori perubahan, rancang
mekanisme pencatatan penyesuaian yang diaudit.

### Deliverables

-   `docs/02-system-design.md`
-   `docs/03-database-design.md`
-   ERD.
-   Diagram arsitektur.
-   Wireframe.
-   ADR.

### Kriteria selesai

Skema database dapat menjamin integritas relasi dan rancangan seluruh
halaman sesuai kebutuhan yang disetujui.

------------------------------------------------------------------------

## PHASE 3 --- Project Setup & Development Environment

### Tujuan

Mempersiapkan proyek Python yang dapat dijalankan secara konsisten.

### Tugas

1.  Buat folder proyek.
2.  Buat virtual environment.
3.  Buat dan aktifkan `.venv`.
4.  Buat `requirements.txt`.
5.  Install dependensi.
6.  Buat `.gitignore`.
7.  Buat konfigurasi aplikasi.
8.  Buat konfigurasi logging.
9.  Buat helper path untuk data aplikasi.
10. Buat entry point `main.py`.
11. Buat README awal.
12. Pastikan aplikasi dapat membuka jendela utama.

### Contoh perintah Windows PowerShell

``` powershell
mkdir kas_desa
cd kas_desa
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install customtkinter sqlalchemy matplotlib pillow reportlab openpyxl argon2-cffi pytest
pip freeze > requirements.txt
```

### Deliverables

-   Struktur proyek.
-   `main.py`.
-   `config.py`.
-   `requirements.txt`.
-   `.gitignore`.
-   README awal.

### Kriteria selesai

Aplikasi dapat dijalankan dari virtual environment tanpa error import
dan jendela awal tampil.

------------------------------------------------------------------------

## PHASE 4 --- Database Implementation

### Tujuan

Membangun database SQLite dan lapisan akses data.

### Tugas

1.  Implementasikan koneksi SQLite.
2.  Aktifkan foreign key enforcement.
3.  Buat SQLAlchemy models.
4.  Buat database initialization.
5.  Buat seeder role dan kategori default.
6.  Buat mekanisme pembuatan akun admin awal yang aman.
7.  Jangan menggunakan password default permanen tanpa mekanisme
    penggantian.
8.  Buat migration/versioning strategy.
9.  Buat session management database.
10. Buat repository atau pola akses data yang konsisten.
11. Tambahkan constraint dan index.
12. Buat pengujian integritas database.

### Kategori awal

Pemasukan: - Dana Desa. - Alokasi Dana Desa. - Pendapatan Asli Desa. -
Bagi Hasil Pajak dan Retribusi. - Bantuan Pemerintah. - Pendapatan
Lainnya.

Pengeluaran: - Belanja Pegawai. - Barang dan Jasa. - Belanja Modal. -
Pembangunan Infrastruktur. - Operasional Desa. - Kegiatan Sosial. -
Pengeluaran Lainnya.

Kategori awal dapat diubah oleh Admin. Jangan menyatakan kategori
tersebut sebagai nomenklatur resmi yang berlaku universal.

### Deliverables

-   Model database.
-   Initialization dan seeder.
-   Migration strategy.
-   Database tests.

### Kriteria selesai

Database dibuat otomatis, relasi berfungsi, constraint diuji, dan seeder
tidak membuat data duplikat saat dijalankan ulang.

------------------------------------------------------------------------

## PHASE 5 --- Authentication & Authorization

### Tujuan

Mengamankan akses aplikasi berdasarkan akun dan role.

### Tugas

1.  Buat halaman login.
2.  Buat validasi username dan password.
3.  Hash password menggunakan Argon2 atau bcrypt.
4.  Buat auth service.
5.  Implementasikan session pengguna aktif.
6.  Implementasikan logout.
7.  Buat role Admin dan Bendahara.
8.  Buat permission checks pada service layer.
9.  Cegah akun nonaktif untuk login.
10. Tangani login gagal dengan pesan yang aman.
11. Buat fitur ganti password.
12. Buat alur pembuatan akun admin awal yang tidak membocorkan
    kredensial.

### Deliverables

-   `login_view.py`.
-   `auth_service.py`.
-   `auth.py`.
-   `permissions.py`.
-   Tests autentikasi dan otorisasi.

### Kriteria selesai

Login/logout berjalan, password tidak disimpan sebagai plaintext, akun
nonaktif ditolak, dan role benar-benar membatasi operasi.

------------------------------------------------------------------------

## PHASE 6 --- Main Window & Dashboard UI

### Tujuan

Membangun kerangka UI dan dashboard yang terhubung ke service/database.

### Tugas

1.  Buat main window.
2.  Implementasikan sidebar.
3.  Implementasikan topbar.
4.  Implementasikan navigasi halaman.
5.  Implementasikan komponen reusable.
6.  Terapkan design system.
7.  Buat halaman dashboard.
8.  Tampilkan kartu saldo, pemasukan, pengeluaran, dan jumlah transaksi.
9.  Buat grafik pemasukan/pengeluaran bulanan.
10. Buat grafik kategori pengeluaran.
11. Buat tabel transaksi terbaru.
12. Buat filter periode.
13. Hubungkan seluruh angka dengan dashboard service.
14. Terapkan tampilan berbeda sesuai role.

### Aturan dashboard

-   Jangan menggunakan angka hardcoded.
-   Dashboard harus menampilkan empty state jika belum ada transaksi.
-   Grafik harus menangani data kosong.
-   Perubahan periode harus memperbarui ringkasan dan grafik.
-   Angka Rupiah harus diformat konsisten.

### Deliverables

-   `main_view.py`.
-   `dashboard_view.py`.
-   Komponen sidebar, topbar, stat card, tabel, dan notifikasi.
-   `dashboard_service.py`.

### Kriteria selesai

Dashboard menampilkan data nyata dari SQLite dan navigasi halaman
berfungsi.

------------------------------------------------------------------------

## PHASE 7 --- Transaction Management

### Tujuan

Membangun seluruh alur pencatatan pemasukan dan pengeluaran.

### A. Pemasukan

1.  Daftar pemasukan.
2.  Tambah pemasukan.
3.  Detail pemasukan.
4.  Edit pemasukan.
5.  Hapus atau void pemasukan sesuai kebijakan histori.
6.  Pencarian.
7.  Filter tanggal.
8.  Filter kategori.
9.  Sorting dan pagination jika dibutuhkan.

### B. Pengeluaran

Implementasikan fitur yang setara dengan pemasukan.

### Field transaksi

-   Kode transaksi.
-   Tanggal transaksi.
-   Kategori.
-   Sumber pemasukan atau penerima pengeluaran.
-   Keterangan.
-   Nominal.
-   Metode pembayaran.
-   Nomor bukti transaksi.
-   Pencatat.

### Validasi

1.  Nominal harus integer rupiah lebih besar dari nol.
2.  Tanggal harus valid.
3.  Kategori harus aktif dan sesuai tipe.
4.  Kode transaksi harus unik.
5.  Kolom wajib tidak boleh kosong.
6.  Input tidak boleh menyebabkan query SQL berbahaya.
7.  Pengeluaran tidak boleh membuat saldo negatif, kecuali aturan
    eksplisit mengizinkan.
8.  Perubahan transaksi harus memperbarui ringkasan secara konsisten.
9.  Operasi simpan harus atomik.
10. Semua perubahan penting masuk audit log.

### Deliverables

-   Income dan expense views.
-   `transaction_service.py`.
-   Form dan validasi.
-   Tests CRUD dan aturan transaksi.

### Kriteria selesai

CRUD transaksi berjalan, data tersimpan di SQLite, filter berfungsi, dan
saldo/ringkasan berubah secara benar.

------------------------------------------------------------------------

## PHASE 8 --- Category & Balance Management

### Tujuan

Mengelola kategori dan memastikan saldo dapat ditelusuri.

### Tugas kategori

1.  Daftar kategori.
2.  Tambah kategori.
3.  Edit kategori.
4.  Aktif/nonaktif kategori.
5.  Validasi nama dan tipe kategori.
6.  Cegah penghapusan kategori yang telah digunakan.
7.  Pastikan transaksi lama tetap menampilkan kategori historis.

### Tugas saldo

1.  Tampilkan saldo awal.
2.  Tampilkan total pemasukan.
3.  Tampilkan total pengeluaran.
4.  Tampilkan saldo akhir.
5.  Tampilkan rincian per periode.
6.  Tampilkan histori transaksi pembentuk saldo.
7.  Sediakan pengaturan saldo awal dengan otorisasi dan audit.
8.  Pastikan transaksi yang dibatalkan/void tidak dihitung sebagai
    transaksi aktif.

### Deliverables

-   `category_view.py`.
-   `balance_view.py`.
-   `category_service.py`.
-   Perhitungan saldo pada service layer.
-   Tests kategori dan saldo.

### Kriteria selesai

Saldo dapat direkonsiliasi dengan seluruh transaksi dan kategori tidak
merusak histori.

------------------------------------------------------------------------

## PHASE 9 --- Financial Reports & Export

### Tujuan

Menyediakan laporan yang dapat difilter, ditinjau, dan diekspor.

### Jenis laporan

1.  Laporan pemasukan.
2.  Laporan pengeluaran.
3.  Laporan arus kas.
4.  Rekap per kategori.
5.  Rekap bulanan.
6.  Rekap tahunan.
7.  Ringkasan saldo.

### Fitur

-   Filter tanggal awal dan akhir.
-   Filter jenis transaksi.
-   Filter kategori.
-   Preview laporan.
-   Total pemasukan.
-   Total pengeluaran.
-   Saldo awal periode.
-   Saldo akhir periode.
-   Export PDF.
-   Export Excel.
-   Print melalui fasilitas sistem operasi jika memungkinkan.

### Format PDF

-   Identitas desa.
-   Judul laporan.
-   Periode laporan.
-   Tanggal cetak.
-   Tabel transaksi.
-   Total pemasukan dan pengeluaran.
-   Saldo awal dan akhir.
-   Area tanda tangan yang disediakan sebagai tempat pengesahan, bukan
    tanda tangan digital palsu.

### Format Excel

-   Header laporan.
-   Informasi periode.
-   Data transaksi.
-   Format nominal Rupiah.
-   Total dan ringkasan.
-   Lebar kolom yang wajar.
-   Tanggal sebagai format tanggal Excel yang benar.

### Deliverables

-   `report_view.py`.
-   `report_service.py`.
-   PDF exporter.
-   Excel exporter.
-   Tests filter, total, dan hasil export.

### Kriteria selesai

Hasil laporan cocok dengan data transaksi yang sama pada database dan
hasil perhitungan telah diuji.

------------------------------------------------------------------------

## PHASE 10 --- User Management, Audit Log & Settings

### A. User Management

1.  Daftar pengguna.
2.  Tambah pengguna.
3.  Edit nama dan username sesuai aturan.
4.  Atur role.
5.  Aktif/nonaktif akun.
6.  Reset password.
7.  Cegah username duplikat.
8.  Cegah penghapusan akun yang masih dibutuhkan untuk histori.
9.  Batasi fitur ini untuk Admin.

### B. Audit Log

Catat: - Login dan logout. - Pembuatan transaksi. - Perubahan
transaksi. - Pembatalan/penghapusan transaksi. - Perubahan kategori. -
Perubahan pengguna. - Perubahan saldo awal. - Backup dan restore. -
Perubahan pengaturan.

Simpan: - User ID. - Action. - Entity type. - Entity ID. - Deskripsi. -
Timestamp.

Jangan mencatat password atau hash password. Audit log sebaiknya tidak
dapat diedit dari UI biasa.

### C. Village Settings

Sediakan pengaturan: - Nama desa. - Kecamatan. - Kabupaten. -
Provinsi. - Alamat. - Informasi kontak jika dibutuhkan. - Saldo awal. -
Identitas yang ditampilkan pada laporan.

### Deliverables

-   `user_view.py`.
-   `audit_view.py`.
-   `settings_view.py`.
-   Service terkait.
-   Tests permission dan audit.

### Kriteria selesai

Admin dapat mengelola akun dan pengaturan, aktivitas penting tercatat,
dan Bendahara tidak dapat mengakses fitur Admin.

------------------------------------------------------------------------

## PHASE 11 --- Backup, Restore, Security & Error Handling

### A. Backup

1.  Sediakan tombol backup.
2.  Izinkan pengguna memilih lokasi file.
3.  Buat backup konsisten menggunakan mekanisme backup SQLite yang aman.
4.  Gunakan nama file dengan timestamp.
5.  Validasi hasil backup.
6.  Beri notifikasi hasil operasi.

### B. Restore

1.  Pilih file backup.
2.  Validasi file SQLite.
3.  Periksa struktur/skema dan kompatibilitas versi.
4.  Minta konfirmasi sebelum restore.
5.  Buat backup kondisi database saat ini sebelum mengganti data.
6.  Pastikan tidak ada koneksi aktif yang mengunci file.
7.  Pulihkan database secara aman.
8.  Reconnect aplikasi dan refresh data.
9.  Catat aktivitas restore pada audit log dengan mekanisme yang tetap
    memungkinkan pencatatan setelah pemulihan.
10. Jika gagal, pulihkan kondisi sebelumnya dan tampilkan pesan yang
    jelas.

### C. Security review

Periksa: - Password hashing. - Role checks di service layer. -
Parameterized query/ORM. - Validasi input. - Foreign key enforcement. -
Penanganan exception. - Path file dan hak akses. - Tidak ada secret di
source code. - Tidak ada kredensial default yang dibiarkan. - Audit log
tidak menyimpan informasi sensitif.

### D. Error handling

-   Gunakan exception khusus untuk business errors.
-   Tampilkan pesan ramah pada UI.
-   Simpan detail teknis ke log tanpa secret.
-   Jangan membuat aplikasi crash karena kesalahan input biasa.
-   Pastikan database session ditutup dengan benar.

### Deliverables

-   `backup_view.py`.
-   `backup_service.py`.
-   Security review checklist.
-   Tests backup/restore dan recovery.

### Kriteria selesai

Backup dapat dibuka sebagai database valid, restore dapat dilakukan
dengan aman, dan kegagalan operasi tidak merusak database aktif.

------------------------------------------------------------------------

## PHASE 12 --- Quality Assurance, Deployment & Documentation

### A. Testing

Gunakan pytest untuk:

**Unit tests** - Currency/date utilities. - Validators. - Auth
service. - Permission service. - Transaction service. - Balance
calculation. - Report calculations.

**Integration tests** - Database initialization. - CRUD transaksi. -
Relasi foreign key. - Audit log. - Backup/restore. - Export PDF dan
Excel. - Role restrictions.

**Manual GUI tests** - Login dan logout. - Navigasi semua halaman. -
Form valid dan tidak valid. - Dialog konfirmasi. - Pencarian dan
filter. - Grafik dan tabel. - Resize window. - Empty state. - Error
state. - Export dan file output.

Gunakan database sementara untuk testing. Jangan menjalankan tes yang
menghapus atau mengubah database produksi.

### B. Acceptance testing

Pastikan skenario berikut berhasil:

1.  Admin login.
2.  Admin membuat akun Bendahara.
3.  Bendahara login.
4.  Bendahara mencatat pemasukan.
5.  Bendahara mencatat pengeluaran.
6.  Dashboard memperbarui saldo dan grafik.
7.  Pengguna memfilter transaksi berdasarkan periode.
8.  Pengguna membuat laporan PDF.
9.  Pengguna membuat laporan Excel.
10. Admin melihat audit log.
11. Admin membuat backup.
12. Admin melakukan restore dari backup uji.
13. Bendahara tidak dapat membuka atau menjalankan fungsi khusus Admin.
14. Aplikasi dapat ditutup dan dibuka kembali tanpa kehilangan data.

### C. Packaging Windows

Gunakan PyInstaller.

Tugas: 1. Pastikan semua dependensi dan aset ikut terkemas. 2. Buat
konfigurasi PyInstaller. 3. Tentukan lokasi database di direktori data
pengguna, bukan di folder instalasi. 4. Pastikan folder export dan
backup dibuat bila belum ada. 5. Uji executable pada lingkungan Windows
yang bersih jika tersedia. 6. Pastikan aplikasi tidak bergantung pada
virtual environment saat dijalankan. 7. Buat panduan build dan
distribusi. 8. Jangan menyertakan database berisi data pribadi atau
kredensial nyata dalam paket.

Contoh perintah awal:

``` powershell
pyinstaller --noconfirm --windowed --name KasDesa main.py
```

Sesuaikan perintah dengan aset, hidden imports, dan konfigurasi aktual
proyek. Uji hasil build; jangan menganggap perintah tersebut otomatis
cukup.

### D. Dokumentasi

Buat: - `README.md`. - `docs/USER_GUIDE.md`. - `docs/INSTALLATION.md`. -
`docs/DEVELOPER_GUIDE.md`. - `docs/DATABASE_BACKUP_RESTORE.md`. -
`docs/TESTING.md`. - `CHANGELOG.md`.

README minimal memuat: - Deskripsi aplikasi. - Fitur. - Screenshot jika
tersedia. - Teknologi. - Prasyarat. - Cara instalasi. - Cara
menjalankan. - Cara menjalankan tes. - Cara build executable. - Lokasi
database dan backup. - Akun awal hanya jika proses setup memang
membuatnya dengan aman; jangan publikasikan password produksi.

### Deliverables akhir

-   Source code lengkap.
-   Database initialization.
-   File requirements.
-   Test suite.
-   Dokumentasi pengguna dan developer.
-   Konfigurasi PyInstaller.
-   Executable Windows jika build dapat dilakukan di lingkungan yang
    tersedia.
-   Laporan hasil pengujian.

### Kriteria selesai akhir

Aplikasi dapat dijalankan, seluruh fitur yang dijanjikan berfungsi,
database terintegrasi, hak akses diuji, laporan sesuai data,
backup/restore teruji, dokumentasi tersedia, dan tidak ada tombol atau
fitur inti yang hanya berupa placeholder.

------------------------------------------------------------------------

# 6. Definition of Done

Aplikasi baru boleh dinyatakan selesai jika seluruh poin berikut
terpenuhi:

-   [ ] Semua fase 1--12 diselesaikan.
-   [ ] Requirement dan business rules terdokumentasi.
-   [ ] ERD dan skema database tersedia.
-   [ ] Aplikasi memiliki struktur modular.
-   [ ] Login/logout berjalan.
-   [ ] Password di-hash.
-   [ ] Hak akses Admin dan Bendahara diuji.
-   [ ] CRUD pemasukan berfungsi.
-   [ ] CRUD pengeluaran berfungsi.
-   [ ] Manajemen kategori berfungsi.
-   [ ] Perhitungan saldo benar dan dapat direkonsiliasi.
-   [ ] Dashboard memakai data database.
-   [ ] Filter transaksi berfungsi.
-   [ ] Laporan PDF berfungsi.
-   [ ] Laporan Excel berfungsi.
-   [ ] Manajemen pengguna berfungsi.
-   [ ] Audit log mencatat aktivitas penting.
-   [ ] Pengaturan identitas desa berfungsi.
-   [ ] Backup dan restore telah diuji.
-   [ ] Unit dan integration tests dijalankan.
-   [ ] Skenario GUI diuji.
-   [ ] Dokumentasi tersedia.
-   [ ] Build executable diuji jika lingkungan mendukung.
-   [ ] Tidak ada fitur inti yang hanya berupa tampilan atau
    placeholder.

------------------------------------------------------------------------

# 7. Format Laporan Setiap Fase

Setiap menyelesaikan fase, berikan laporan dengan format:

1.  **Tujuan fase**
2.  **Keputusan teknis**
3.  **File yang dibuat/diubah**
4.  **Implementasi yang selesai**
5.  **Perintah yang dijalankan**
6.  **Hasil pengujian aktual**
7.  **Masalah yang ditemukan**
8.  **Perbaikan yang dilakukan**
9.  **Acceptance criteria: lulus/belum**
10. **Langkah berikutnya**

Jangan melanjutkan jika acceptance criteria fase belum terpenuhi,
kecuali ada alasan yang dijelaskan dan disetujui.

------------------------------------------------------------------------

# 8. Instruksi Mulai

Mulai sekarang kerjakan **PHASE 1 --- Requirement Analysis**.

Jangan langsung membuat kode aplikasi. Hasilkan dokumen analisis
kebutuhan yang lengkap, diagram Mermaid yang valid, business rules,
asumsi, batasan, dan acceptance criteria.

Setelah Phase 1 selesai, tampilkan hasilnya dan minta persetujuan
sebelum Phase 2. Lanjutkan dengan pola yang sama sampai Phase 12 dan
seluruh Definition of Done terpenuhi.

**Target akhir: aplikasi desktop Sistem Informasi Keuangan Kas Desa yang
berfungsi end-to-end, aman, teruji, terdokumentasi, dan siap dipaketkan
untuk Windows.**
