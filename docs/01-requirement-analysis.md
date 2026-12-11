# 01 — Requirement Analysis

**Proyek:** Sistem Informasi Keuangan Kas Desa
**Tipe:** Aplikasi Desktop (Python 3.11+, CustomTkinter, SQLite)
**Versi dokumen:** 1.0
**Status:** Disetujui untuk dikerjakan

---

## 1. Deskripsi Sistem

Sistem Informasi Keuangan Kas Desa adalah aplikasi desktop Windows yang
digunakan oleh pemerintah desa untuk mencatat seluruh pemasukan dan
pengeluaran kas desa secara digital, menghitung saldo secara otomatis,
menyajikan laporan keuangan per periode, serta menjamin jejak audit atas
setiap perubahan data.

Sistem berdiri sendiri (*standalone desktop*) dengan database SQLite lokal.
Tidak memerlukan server, koneksi internet, atau integrasi sistem eksternal.

### Ruang lingkup fitur

| No | Fitur | Keterangan |
|----|-------|------------|
| 1 | Autentikasi | Login/logout, ganti password, sesi pengguna |
| 2 | Transaksi (Pemasukan & Pengeluaran) | Satu halaman & satu form: CRUD, pencarian, filter tipe/tanggal/kategori |
| 3 | Kategori | CRUD, aktif/nonaktif, proteksi histori |
| 4 | Saldo Kas | Saldo awal, saldo akhir, rincian per periode |
| 5 | Dashboard | Kartu ringkasan, grafik bulanan, transaksi terbaru |
| 6 | Laporan | Pemasukan, pengeluaran, arus kas, rekap kategori/bulanan/tahunan |
| 7 | Ekspor | PDF (ReportLab) dan Excel (OpenPyXL) |
| 8 | Manajemen Pengguna | CRUD pengguna, role, aktif/nonaktif, reset password (Admin) |
| 9 | Audit Log | Pencatatan aktivitas penting (hanya Admin) |
| 10 | Backup & Restore | Backup/restore SQLite dengan validasi (Admin) |
| 11 | Pengaturan Desa | Identitas desa, saldo awal |
| 12 | Packaging | Executable Windows via PyInstaller |

### Batasan ruang lingkup (explicit non-goals)

- **Bukan** sistem penatausahaan keuangan desa resmi.
- **Tidak** otomatis memenuhi ketentuan APBDes, Siskeudes, atau standar
  penatausahaan keuangan desa.
- **Tidak** menyediakan e-signature, workflow persetujuan berjenjang,
  atau integrasi perbankan.
- **Tidak** menyediakan multi-cabang/multi-kantor atau akses jarak jauh.
- Kesesuaian regulasi, format dokumen, dan nomenklatur akun harus
  diverifikasi terhadap aturan yang berlaku sebelum digunakan resmi.

---

## 2. Masalah yang Ingin Dipecahkan

1. Pencatatan kas desa masih dilakukan manual di buku, sehingga rawan
   salah hitung, hilang, dan sulit ditelusuri.
2. Rekap saldo sering tidak cocok dengan rincian transaksi karena
   perhitungan manual.
3. Laporan periode membutuhkan waktu lama untuk disusun ulang.
4. Tidak ada jejak audit: perubahan data sulit diketahui dan siapa yang
   melakukannya.
5. Data mudah hilang tanpa mekanisme backup yang teratur.
6. Tidak ada pemisahan hak akses antara admin dan operator (bendahara).

---

## 3. Tujuan dan Manfaat

### Tujuan

1. Menyediakan pencatatan transaksi pemasukan dan pengeluaran yang valid
   dan tervalidasi.
2. Menghitung saldo secara otomatis dan konsisten dari transaksi.
3. Menyediakan laporan keuangan per periode yang dapat diekspor PDF/Excel.
4. Menjamin integritas data melalui constraint, transaksi database, dan
   audit log.
5. Mengamankan akses melalui autentikasi dan pembagian hak akses.
6. Menyediakan backup/restore untuk mitigasi kehilangan data.

### Manfaat

- Kecepatan penyusunan laporan meningkat (otomatis dari data transaksi).
- Saldo selalu dapat direkonsiliasi dengan rincian transaksi.
- Perubahan data tercatat dan dapat diaudit.
- Pengurangan risiko kehilangan data melalui backup terjadwal.

---

## 4. Aktor dan Hak Akses

### 4.1 Aktor Utama

#### Admin

| No | Kemampuan |
|----|-----------|
| A1 | Login dan logout |
| A2 | Melihat dashboard dan seluruh transaksi |
| A3 | Mengelola pengguna (tambah, ubah, role, aktif/nonaktif, reset password) |
| A4 | Mengelola kategori (tambah, ubah, aktif/nonaktif) |
| A5 | Mengelola transaksi (sesuai kebijakan aplikasi) |
| A6 | Melihat dan mengekspor laporan |
| A7 | Melihat audit log |
| A8 | Mengatur identitas desa dan saldo awal |
| A9 | Melakukan backup dan restore |

#### Bendahara

| No | Kemampuan |
|----|-----------|
| B1 | Login dan logout |
| B2 | Melihat dashboard |
| B3 | Membuat pemasukan dan pengeluaran |
| B4 | Melihat dan mencari transaksi |
| B5 | Mengubah atau menghapus transaksi sesuai kebijakan |
| B6 | Melihat dan mengekspor laporan |
| B7 | Mengubah password sendiri |

**Aturan otorisasi:** pemeriksaan hak akses dilakukan pada **service layer**,
bukan hanya dengan menyembunyikan tombol di UI.

### 4.2 Matriks Hak Akses

| Fitur | Admin | Bendahara |
|-------|:-----:|:---------:|
| Dashboard | ✅ | ✅ |
| Pemasukan (CRUD) | ✅ | ✅ |
| Pengeluaran (CRUD) | ✅ | ✅ |
| Kategori (lihat) | ✅ | ✅ |
| Kategori (tambah/ubah/aktif) | ✅ | ❌ |
| Saldo Kas (lihat) | ✅ | ✅ |
| Saldo Awal (ubah) | ✅ | ❌ |
| Laporan & ekspor | ✅ | ✅ |
| Pengguna (CRUD) | ✅ | ❌ |
| Audit Log | ✅ | ❌ |
| Backup & Restore | ✅ | ❌ |
| Pengaturan Desa | ✅ | ❌ |
| Ganti password sendiri | ✅ | ✅ |

---

## 5. Functional Requirements

### FR-A — Autentikasi

| ID | Requirement |
|----|-------------|
| FR-A1 | Sistem harus menyediakan halaman login dengan username dan password. |
| FR-A2 | Sistem harus memverifikasi kredensial terhadap database. |
| FR-A3 | Password harus disimpan sebagai hash (Argon2/bcrypt), tidak plaintext. |
| FR-A4 | Sistem harus menolak login untuk akun nonaktif. |
| FR-A5 | Pesan kegagalan login harus umum (tidak membocorkan username/password mana yang salah). |
| FR-A6 | Sistem harus menyediakan sesi pengguna aktif setelah login. |
| FR-A7 | Sistem harus menyediakan logout yang menghapus sesi. |
| FR-A8 | Pengguna harus dapat mengubah password sendiri (password lama wajib). |
| FR-A9 | Sistem harus membuat akun admin awal secara aman saat inisialisasi (tanpa password default permanen). |

### FR-B — Transaksi

| ID | Requirement |
|----|-------------|
| FR-B1 | Sistem harus mendukung tipe transaksi `INCOME` dan `EXPENSE` saja. |
| FR-B2 | Setiap transaksi memiliki ID unik dan kode transaksi unik. |
| FR-B3 | Nominal harus integer rupiah > 0. |
| FR-B4 | Tanggal transaksi wajib valid. |
| FR-B5 | Kategori harus aktif dan sesuai dengan tipe transaksi. |
| FR-B6 | Sistem harus menyimpan: kode, tanggal, kategori, sumber/penerima, keterangan, nominal, metode pembayaran, nomor bukti, pencatat. |
| FR-B7 | Pengeluaran tidak boleh membuat saldo negatif (default). |
| FR-B8 | Operasi simpan harus atomik (database transaction). |
| FR-B9 | Perubahan dan penghapusan transaksi harus tercatat di audit log. |
| FR-B10 | Sistem harus menyediakan pencarian, filter tanggal, filter kategori, dan sorting. |
| FR-B11 | Transaksi harus dapat diedit atau dihapus/dibatalkan (void) sesuai kebijakan histori. |
| FR-B12 | Input harus aman dari SQL injection (parameterized query/ORM). |
| FR-B13 | **Gerbang onboarding:** selama nama desa belum diisi atau saldo awal masih 0, fitur pemasukan & pengeluaran dinonaktifkan (menu meredup + notif peringatan) dan pembuatan transaksi ditolak di service layer; otomatis aktif kembali setelah data desa + saldo awal lengkap. |
| FR-B14 | **Satu halaman Transaksi:** pemasukan & pengeluaran dicatat lewat satu menu dan satu form tambah — tipe transaksi dipilih di dalam form (daftar kategori & label sumber/penerima menyesuaikan), bukan lewat menu sidebar terpisah. |

### FR-C — Kategori

| ID | Requirement |
|----|-------------|
| FR-C1 | Kategori memiliki nama, tipe transaksi, deskripsi, dan status aktif. |
| FR-C2 | Admin dapat menambah, mengubah, dan mengaktifkan/menonaktifkan kategori. |
| FR-C3 | Kategori yang sudah digunakan tidak boleh dihapus secara fisik. |
| FR-C4 | Transaksi historis tetap menampilkan kategori meski kategori dinonaktifkan. |
| FR-C5 | Kategori wajib unik per nama dan tipe. |
| FR-C6 | Seeder membuat kategori default tanpa duplikat saat dijalankan ulang. |

### FR-D — Saldo

| ID | Requirement |
|----|-------------|
| FR-D1 | `Saldo = Saldo Awal + SUM(INCOME) − SUM(EXPENSE)`. |
| FR-D2 | Saldo akhir dihitung dari transaksi aktif (tidak termasuk void). |
| FR-D3 | Saldo awal hanya dapat diubah oleh Admin dan tercatat di audit log. |
| FR-D4 | Saldo tidak boleh negatif secara default. |
| FR-D5 | Saldo harus dapat direkonsiliasi dengan histori transaksi pembentuknya. |
| FR-D6 | Angka saldo tidak boleh disimpan sebagai sumber kebenaran yang diubah manual di luar transaksi. |

### FR-E — Dashboard

| ID | Requirement |
|----|-------------|
| FR-E1 | Menampilkan kartu: saldo, total pemasukan, total pengeluaran, jumlah transaksi. |
| FR-E2 | Menampilkan grafik pemasukan/pengeluaran bulanan (Matplotlib). |
| FR-E3 | Menampilkan grafik kategori pengeluaran. |
| FR-E4 | Menampilkan tabel transaksi terbaru. |
| FR-E5 | Menyediakan filter periode yang memperbarui ringkasan dan grafik. |
| FR-E6 | Semua angka berasal dari database (tidak hardcoded). |
| FR-E7 | Menampilkan empty state saat belum ada transaksi. |
| FR-E8 | Tampilan menyesuaikan role. |

### FR-F — Laporan & Ekspor

| ID | Requirement |
|----|-------------|
| FR-F1 | Jenis laporan: pemasukan, pengeluaran, arus kas, rekap kategori, rekap bulanan, rekap tahunan, ringkasan saldo. |
| FR-F2 | Filter: tanggal awal–akhir, tipe transaksi, kategori. |
| FR-F3 | Preview laporan sebelum ekspor. |
| FR-F4 | Menampilkan total pemasukan, total pengeluaran, saldo awal periode, saldo akhir periode. |
| FR-F5 | Export PDF memuat identitas desa, judul, periode, tanggal cetak, tabel, total, saldo, area tanda tangan (bukan tanda tangan digital palsu). |
| FR-F6 | Export Excel memuat header, periode, data, format Rupiah, total, lebar kolom wajar, tanggal sebagai tipe tanggal Excel. |
| FR-F7 | Hasil laporan wajib sama dengan perhitungan atas data yang sama di database. |
| FR-F8 | **Filter & ekspor berfungsi di UI:** mengganti jenis laporan membangun ulang preview (tabel + ringkasan), tombol Ekspor PDF/Excel hanya aktif setelah laporan berhasil ditampilkan, dan ekspor menulis berkas nyata. |
| FR-F9 | **Pengguna memilih lokasi ekspor:** tombol Ekspor membuka dialog "Simpan sebagai…" (default folder `exports\`), membatalkan berarti tidak ada file, dan setelah tersimpan File Explorer terbuka menunjuk file hasil ekspor. |

### FR-G — Pengguna

| ID | Requirement |
|----|-------------|
| FR-G1 | Admin dapat menambah, mengubah, mengatur role, aktif/nonaktif, dan reset password pengguna. |
| FR-G2 | Username wajib unik. |
| FR-G3 | Akun yang diperlukan untuk histori tidak boleh dihapus (nonaktifkan saja). |
| FR-G4 | Fitur ini hanya untuk Admin (dicek di service layer). |

### FR-H — Audit Log

| ID | Requirement |
|----|-------------|
| FR-H1 | Mencatat: login/logout, pembuatan, perubahan, pembatalan transaksi, perubahan kategori, pengguna, saldo awal, backup/restore, pengaturan. |
| FR-H2 | Menyimpan: user ID, action, entity type, entity ID, deskripsi, timestamp. |
| FR-H3 | Tidak menyimpan password/hash password. |
| FR-H4 | Tidak dapat diedit dari UI biasa. |
| FR-H5 | Hanya Admin yang dapat melihat. |

### FR-I — Backup & Restore

| ID | Requirement |
|----|-------------|
| FR-I1 | Backup menggunakan mekanisme aman SQLite (online backup/konsisten), nama file ber-timestamp. |
| FR-I2 | Pengguna dapat memilih lokasi file backup. |
| FR-I3 | Restore memvalidasi file SQLite, struktur/skema, dan kompatibilitas versi. |
| FR-I4 | Restore meminta konfirmasi dan membuat backup kondisi saat ini terlebih dahulu. |
| FR-I5 | Tidak ada koneksi aktif yang mengunci file saat restore. |
| FR-I6 | Setelah restore: reconnect, refresh data, catat di audit log. |
| FR-I7 | Kegagalan restore tidak merusak database aktif (rollback ke kondisi sebelumnya). |
| FR-I8 | Hanya Admin. |

### FR-J — Pengaturan Desa

| ID | Requirement |
|----|-------------|
| FR-J1 | Menyimpan: nama desa, kecamatan, kabupaten, provinsi, alamat, saldo awal, identitas laporan. |
| FR-J2 | Hanya Admin yang dapat mengubah. |
| FR-J3 | Perubahan tercatat di audit log. |

---

## 6. Non-Functional Requirements

| ID | Kategori | Requirement |
|----|----------|-------------|
| NFR-1 | Performa | Dashboard dan laporan terhitung < 2 detik untuk 10.000 transaksi. |
| NFR-2 | Keamanan | Password di-hash Argon2/bcrypt; tidak ada kredensial default permanen; tidak ada secret di source. |
| NFR-3 | Keamanan | Query menggunakan ORM/parameterized query. |
| NFR-4 | Integritas | Foreign key diaktifkan; operasi multi-row dalam transaksi DB. |
| NFR-5 | Integritas | Nominal disimpan integer Rupiah (bukan float). |
| NFR-6 | Reliability | Tidak crash akibat input biasa; exception business ditangani dan ditampilkan ramah. |
| NFR-7 | Reliability | Database, export, backup disimpan di direktori data pengguna Windows (bukan folder instalasi). |
| NFR-8 | Usability | Layout target 1366×768, sidebar 220–240 px, dapat di-resize. |
| NFR-9 | Usability | Menyediakan empty/loading/error state dan konfirmasi aksi penting. |
| NFR-10 | Usability | Status tidak hanya dibedakan dengan warna (ada teks/label). |
| NFR-11 | Localization | Mata uang Rupiah, tanggal format Indonesia, zona waktu konsisten. |
| NFR-12 | Maintainability | Struktur modular (UI / service / model / utils); satu tanggung jawab per modul. |
| NFR-13 | Testability | Unit & integration test dengan pytest menggunakan database sementara. |
| NFR-14 | Portability | Dapat dikemas menjadi executable Windows via PyInstaller tanpa dependensi venv. |
| NFR-15 | Compatibility | Dependensi dipin versi di `requirements.txt` yang sudah diuji. |

---

## 7. Use Case Description

### UC-01: Login

| Item | Isi |
|------|-----|
| Actor | Admin, Bendahara |
| Precondition | Aplikasi terbuka; pengguna belum login |
| Main flow | 1. Pengguna membuka aplikasi → 2. Mengisi username & password → 3. Sistem memvalidasi ke database → 4. Sistem membuat sesi → 5. Sistem membuka main window sesuai role |
| Alternate flow | 3a. Kredensial salah / akun nonaktif → tampilkan pesan umum, form tidak ditutup |
| Postcondition | Sesi aktif terbentuk; login tercatat di audit log |
| Acceptance criteria | Password tidak plaintext; akun nonaktif ditolak; pesan tidak membocorkan kredensial |

### UC-02: Mencatat Pemasukan

| Item | Isi |
|------|-----|
| Actor | Bendahara, Admin |
| Precondition | Pengguna login dengan hak akses |
| Main flow | 1. Buka halaman **Transaksi** → 2. Klik **+ Tambah Transaksi** → 3. Pilih tipe *Pemasukan* → 4. Isi form (tanggal, kategori INCOME, sumber, keterangan, nominal, metode, no. bukti) → 5. Sistem memvalidasi → 6. Sistem menyimpan atomik + kode transaksi unik `IN-…` → 7. Tabel & ringkasan ter-refresh → 8. Audit log terisi |
| Alternate flow | 5a. Validasi gagal → tampilkan error per field, tidak ada data tersimpan; 4a. Saldo terpengaruh negatif → ditolak |
| Postcondition | Transaksi tersimpan; saldo bertambah sebesar nominal |
| Acceptance criteria | Data ada di SQLite; filter berfungsi; saldo benar |

### UC-03: Mencatat Pengeluaran

| Item | Isi |
|------|-----|
| Actor | Bendahara, Admin |
| Precondition | Pengguna login dengan hak akses |
| Main flow | 1. Buka halaman **Transaksi** → 2. Klik **+ Tambah Transaksi** → 3. Pilih tipe *Pengeluaran* (daftar kategori otomatis berpindah ke kategori EXPENSE) → 4. Isi form (tanggal, kategori EXPENSE, penerima, keterangan, nominal, metode, no. bukti) → 5. Sistem memvalidasi → 6. Cek saldo mencukupi → 7. Simpan atomik (`EXP-…`) → 8. Refresh → 9. Audit log |
| Alternate flow | 5a. Saldo tidak mencukupi → tolak dengan pesan jelas; 4a. Validasi gagal → error per field |
| Postcondition | Transaksi tersimpan; saldo berkurang |
| Acceptance criteria | Saldo tidak pernah negatif; perubahan tercatat di audit log |

### UC-04: Membuat Laporan

| Item | Isi |
|------|-----|
| Actor | Admin, Bendahara |
| Precondition | Login; minimal ada transaksi (atau menampilkan empty state) |
| Main flow | 1. Buka Laporan → 2. Pilih jenis laporan & filter periode/kategori/tipe → 3. Sistem menghitung → 4. Tampilkan preview + total + saldo awil/akhir periode → 5. Pengguna memilih ekspor PDF/Excel → 6. Sistem menyimpan file → 7. Notifikasi berhasil |
| Alternate flow | 6a. Gagal menulis file → pesan ramah, data tidak hilang; 1a. Tidak ada data → empty state |
| Postcondition | File ekspor tersimpan; angka laporan = angka database |
| Acceptance criteria | Total laporan cocok dengan transaksi yang sama; hasil ekspor teruji |

### UC-05: Mengelola Pengguna (Admin)

| Actor | Admin | Precondition | Login sebagai Admin |
|---|---|---|---|
| Main flow | Buka Pengguna → Tambah/Ubah/Reset password/Aktif-nonaktif → validasi username unik → simpan → audit log |
| Alternate flow | Username duplikat → tolak; mencoba akses sebagai Bendahara → ditolak service layer |
| Acceptance criteria | Bendahara tidak dapat membuka/menjalankan fungsi Admin |

### UC-06: Backup (Admin)

| Main flow | Buka Backup & Restore → pilih lokasi → sistem membuat backup konsisten ber-timestamp → validasi hasil → notifikasi → audit log |
|---|---|
| Acceptance criteria | File backup terbuka sebagai database valid |

### UC-07: Restore (Admin)

| Main flow | Pilih file → validasi SQLite/skema/versi → konfirmasi → backup kondisi saat ini → tutup koneksi → pulihkan → reconnect → refresh → audit log |
|---|---|
| Alternate flow | Gagal → pulihkan kondisi sebelumnya + pesan jelas |
| Acceptance criteria | Restore aman; kegagalan tidak merusak database aktif |

---

## 8. Use Case Diagram (Mermaid)

```mermaid
usecaseDiagram
    actor Admin
    actor Bendahara

    usecase "Login" as UCLogin
    usecase "Logout" as UCLogout
    usecase "Lihat Dashboard" as UCDash
    usecase "Kelola Pemasukan" as UCIncome
    usecase "Kelola Pengeluaran" as UCExpense
    usecase "Lihat Kategori" as UCCatView
    usecase "Kelola Kategori" as UCCatManage
    usecase "Lihat Saldo" as UCBalance
    usecase "Ubah Saldo Awal" as UCStartBal
    usecase "Buat Laporan & Ekspor" as UCReport
    usecase "Kelola Pengguna" as UCUser
    usecase "Lihat Audit Log" as UCAudit
    usecase "Backup & Restore" as UCBackup
    usecase "Pengaturan Desa" as UCSettings
    usecase "Ganti Password" as UCPwd

    Admin --> UCLogin
    Admin --> UCLogout
    Admin --> UCDash
    Admin --> UCIncome
    Admin --> UCExpense
    Admin --> UCCatView
    Admin --> UCCatManage
    Admin --> UCBalance
    Admin --> UCStartBal
    Admin --> UCReport
    Admin --> UCUser
    Admin --> UCAudit
    Admin --> UCBackup
    Admin --> UCSettings
    Admin --> UCPwd

    Bendahara --> UCLogin
    Bendahara --> UCLogout
    Bendahara --> UCDash
    Bendahara --> UCIncome
    Bendahara --> UCExpense
    Bendahara --> UCCatView
    Bendahara --> UCBalance
    Bendahara --> UCReport
    Bendahara --> UCPwd
```

---

## 9. Activity Diagram (Mermaid)

### 9.1 Login

```mermaid
flowchart TD
    A([Mulai]) --> B[Buka aplikasi]
    B --> C[Tampilkan form login]
    C --> D[User mengisi username & password]
    D --> E{Username ada & akun aktif?}
    E -- Tidak --> F[Pesan gagal umum]
    F --> C
    E -- Ya --> G{Password cocok?}
    G -- Tidak --> H[Catat percobaan gagal]
    H --> F
    G -- Ya --> I[Buat sesi pengguna]
    I --> J[Tulis audit log login]
    J --> K[Buka main window sesuai role]
    K --> E([Selesai])
```

### 9.2 Pencatatan Pemasukan

```mermaid
flowchart TD
    A([Mulai]) --> B[User login]
    B --> C[Buka halaman Transaksi]
    C --> D[Tambah Transaksi - pilih tipe Pemasukan]
    D --> E[Isi form: tanggal, kategori, sumber, keterangan, nominal, metode, no bukti]
    E --> F{Validasi input}
    F -- Gagal --> F1[Tampilkan error per field]
    F1 --> E
    F -- Lolos --> G{Kategori aktif dan tipe INCOME?}
    G -- Tidak --> F1
    G -- Ya --> H{Nominal > 0 dan saldo tidak negatif?}
    H -- Tidak --> F1
    H -- Ya --> I[Mulai transaksi DB]
    I --> J[Generate kode transaksi unik]
    J --> K[Simpan transaksi]
    K --> L[Tulis audit log]
    L --> M[Commit transaksi]
    M -- Gagal --> N[Rollback]
    N --> F1
    M -- Sukses --> O[Refresh tabel dan ringkasan saldo]
    O --> P([Selesai])
```

### 9.3 Pencatatan Pengeluaran

```mermaid
flowchart TD
    A([Mulai]) --> B[User login]
    B --> C[Buka halaman Transaksi]
    C --> D[Tambah Transaksi - pilih tipe Pengeluaran]
    D --> E[Isi form: tanggal, kategori, penerima, keterangan, nominal, metode, no bukti]
    E --> F{Validasi input}
    F -- Gagal --> F1[Tampilkan error per field]
    F1 --> E
    F -- Lolos --> G{Kategori aktif dan tipe EXPENSE?}
    G -- Tidak --> F1
    G -- Ya --> H{Saldo - Nominal >= 0?}
    H -- Tidak --> H1[Tampilkan saldo tidak mencukupi]
    H1 --> E
    H -- Ya --> I[Mulai transaksi DB]
    I --> J[Generate kode transaksi unik]
    J --> K[Simpan transaksi]
    K --> L[Tulis audit log]
    L --> M[Commit]
    M -- Gagal --> N[Rollback]
    N --> F1
    M -- Sukses --> O[Refresh tabel dan ringkasan saldo]
    O --> P([Selesai])
```

### 9.4 Pembuatan Laporan

```mermaid
flowchart TD
    A([Mulai]) --> B[Buka halaman Laporan]
    B --> C[Pilih jenis laporan]
    C --> D[Filter: tanggal awal-akhir, tipe, kategori]
    D --> E{Ada data pada periode?}
    E -- Tidak --> F[Tampilkan empty state]
    F --> G{User tetap ekspor?}
    G -- Ya --> H[Ekspor dengan header + periode]
    G -- Batal --> Z([Selesai])
    E -- Ya --> I[Hitung total, saldo awal & akhir periode]
    I --> J[Tampilkan preview laporan]
    J --> K{Pilih ekspor PDF atau Excel?}
    K -- PDF --> L[Buat PDF via ReportLab]
    K -- Excel --> M[Buat Excel via OpenPyXL]
    K -- Batal --> Z
    L --> N{Berhasil menulis file?}
    M --> N
    N -- Tidak --> O[Pesan gagal ramah, data aman]
    O --> J
    N -- Ya --> P[Notifikasi berhasil]
    P --> Z([Selesai])
```

---

## 10. Business Rules

1. Setiap transaksi memiliki ID unik dan kode transaksi unik.
2. Jenis transaksi hanya `INCOME` atau `EXPENSE`.
3. Nominal transaksi harus lebih besar dari nol.
4. Tanggal transaksi wajib valid.
5. Kategori harus aktif dan sesuai dengan jenis transaksi.
6. Saldo = saldo awal + pemasukan − pengeluaran.
7. Saldo tidak boleh negatif secara default; pengecualian harus eksplisit.
8. Perubahan/penghapusan transaksi harus tercatat di audit log.
9. Kategori yang sudah digunakan tidak boleh dihapus secara fisik
   (gunakan status aktif/nonaktif).
10. Transaksi historis tetap ditampilkan meski kategori dinonaktifkan.
11. Operasi multi-data wajib menggunakan database transaction.
12. Nominal disimpan sebagai integer rupiah, bukan floating point.
13. Zona waktu dan format tanggal konsisten, ditampilkan format Indonesia.
14. Tidak ada perubahan/penghapusan data secara diam-diam.
15. Angka saldo yang diubah manual bukan sumber kebenaran.

---

## 11. Asumsi dan Batasan

### Asumsi

1. Aplikasi digunakan pada satu komputer dalam satu waktu (*single-user
   per instance*, SQLite lokal).
2. Tanggal mengikuti zona waktu sistem lokal Windows dengan format
   tampilan Indonesia (`dd/MM/yyyy` / `12 Desember 2026`).
3. Kategori awal (Phase 4) adalah contoh yang dapat diubah Admin, bukan
   nomenklatur resmi universal.
4. "Hapus transaksi" diimplementasikan sebagai penghapusan keras hanya
   jika belum ada relasi penting; opsi void diprioritaskan untuk menjaga
   histori (keputusan final di Phase 2).
5. Saldo awal desa disetel Admin sekali saat setup dan dapat diubah dengan
   audit.
6. Tidak ada kebutuhan multi-bahasa; seluruh UI Bahasa Indonesia.

### Batasan

1. Tidak ada integrasi jaringan/server/internet.
2. Tidak ada workflow persetujuan berjenjang.
3. Tidak ada e-signature (area tanda tangan hanya ruang pengesahan manual).
4. Kepatuhan regulasi APBDes/Siskeudes di luar cakupan — harus diverifikasi
   manual oleh pemerintah desa.
5. Pengujian GUI otomatis dibatasi; jika lingkungan tanpa GUI, pengujian
   dilakukan pada lapisan service/database dan langkah verifikasi manual
   disediakan.

---

## 12. Acceptance Criteria Fitur Utama

| Fitur | Acceptance Criteria |
|-------|---------------------|
| Login | Login/logout berjalan; password di-hash; akun nonaktif ditolak; role membatasi operasi di service layer |
| Transaksi (Pemasukan & Pengeluaran) | CRUD kedua tipe lewat satu halaman/form; data tersimpan di SQLite; filter tipe/tanggal/kategori berfungsi; saldo bertambah benar & tidak pernah negatif; audit log terisi |
| Kategori | CRUD + aktif/nonaktif; kategori terpakai tidak terhapus; histori tetap tampil |
| Saldo | Dapat direkonsiliasi dengan seluruh transaksi; perubahan saldo awal diaudit |
| Dashboard | Angka berasal dari DB; empty state; filter periode memperbarui grafik |
| Laporan | Total laporan = perhitungan atas data yang sama; ekspor PDF & Excel valid |
| Pengguna | Admin kelola akun; Bendahara tidak dapat mengakses fitur Admin |
| Audit Log | Aktivitas penting tercatat; tidak memuat secret; tidak bisa diedit dari UI |
| Backup/Restore | Backup valid; restore aman; kegagalan tidak merusak DB aktif |
| Packaging | Executable berjalan tanpa venv; DB di direktori data pengguna |

---

*End of Phase 1 — Requirement Analysis*
