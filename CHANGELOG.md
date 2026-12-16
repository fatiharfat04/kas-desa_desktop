# Changelog

Seluruh perubahan signifikan pada **Sistem Informasi Keuangan Kas Desa**.
Format mengikuti [Keep a Changelog](https://keepachangelog.com/) (versi
semantik longgar).

## [Belum dirilis]

### Pengaturan Logo Desa

- Admin dapat memilih gambar lokal atau contoh lambang, mengatur gaya,
  dan melihat pratinjau sebelum menyimpan. Bilah samping dan laporan
  PDF/Excel dapat diatur secara terpisah.
- Skema SQLite versi 2 menyimpan logo di profil desa. Migrasi otomatis
  juga berlaku saat memulihkan cadangan lama. Audit Log mencatat
  penyimpanan dan pengembalian logo ke bawaan.
- Paket PyInstaller Windows menyertakan aset, TkDND dan perender SVG lokal.

## [1.0.3] — 2026-12-11

### Diubah (satu halaman Transaksi — Pemasukan + Pengeluaran)

Penggabungan yang diminta pengguna: *"gabungkan fitur Pengeluaran & Pemasukan
ke dalam satu form tambah transaksi, alih-alih memenuhi sidebar."*

- **Sidebar** — menu `Pemasukan` + `Pengeluaran` diganti **satu** menu
  **Transaksi** (ikon `⇄`); `GATED_MENU_KEYS` kini `("transaction",)` sehingga
  gerbang onboarding tetap berlaku tanpa aturan baru.
- **Satu form untuk kedua tipe** — form tambah punya field **Tipe Transaksi**
  (`Pemasukan`/`Pengeluaran`); mengganti tipe otomatis menukar daftar
  **Kategori** dan label **Sumber / Penerima** (lewat callback `on_change`
  baru di `FormDialog`). Saat **mengubah** transaksi, tipe terkunci pada data
  yang sudah ada.
- **Daftar transaksi** — filter **Tipe** (Semua Tipe/Pemasukan/Pengeluaran),
  kolom **Tipe** di tabel, dan ringkasan dua arah
  (`N transaksi · Pemasukan: + Rp … · Pengeluaran: − Rp …`).
- `transaction_service.list_transactions` kini menerima `"ALL"` untuk
  mengambil kedua tipe (mode gabungan, tetap di service layer + permission).
- Halaman bertipe tunggal (`transaction_type="INCOME"/"EXPENSE"`) masih
  didukung class yang sama; tombol cepat dashboard mengarah ke `transaction`.

### Diperbaiki (laporan tidak berfungsi)

- **Akar masalah:** `ReportView._render` memakai penugasan gabungan
  `key, val = c["key"], row.get(key, "")` → `key` menjadi variabel lokal
  fungsi → `UnboundLocalError` pada baris pertama → tabel tak pernah
  terisi dan **tombol ekspor tak pernah aktif** (seolah filter & ekspor
  mati total). Kini `col_key` dipisah, dan bila render gagal laporan
  dianggap gagal sehingga ekspor tidak pernah menawarkan berkas kosong.
- **Filter jenis laporan** — combo **Jenis Laporan** kini punya handler
  `_on_type_change` yang mengisi ulang filter kategori secara relevan:
  Pemasukan → kategori INCOME, Pengeluaran → kategori EXPENSE,
  "Ringkasan Saldo" menonaktifkan filter kategori (memang diabaikan),
  dan hanya kategori **aktif** yang ditawarkan.
- Kategori yang dipilih benar-benar diteruskan sebagai `category_id`;
  tanggal tidak valid ditolak tanpa menimpa laporan yang sedang tampil.

### Diubah (ekspor laporan: pilih lokasi & buka File Explorer)

Permintaan pengguna: *"hasil ekspor laporan (excel dan pdf) disimpan kemana?
biar user yang memilih, buat ketika file diekspor langsung membuka tab file
explorer."*

- Sebelumnya ekspor **selalu** tertulis otomatis ke
  `%LOCALAPPDATA%\KasDesa\exports\` tanpa bisa memilih lokasi.
- Kini tombol **Ekspor PDF / Ekspor Excel** membuka dialog **Simpan
  sebagai…** (folder default `exports\`, nama file sesuai jenis laporan &
  periode, `filetypes` sesuai format). Membatalkan dialog membatalkan ekspor
  tanpa menulis file (toast "… dibatalkan").
- Setelah file tersimpan, **File Explorer otomatis terbuka** dengan file
  tersebut tersorot (`utils.paths.reveal_in_explorer`: `explorer /select,…`
  di Windows, `open -R` di macOS, `xdg-open` folder induk di Linux).
  Kegagalan membuka Explorer hanya dicatat ke log — tidak menggagalkan
  ekspor yang sudah berhasil.
- Toast sukses kini menampilkan **path lengkap** hasil ekspor.
- Ekspor tetap diaudit (`EXPORT_PDF`/`EXPORT_EXCEL`) dan tetap melewati
  service layer + permission.

### Pengujian

- **112 tes lulus** (110 + 2 baru `tests/test_merged_ui.py`: sidebar satu
  menu, tambah dua tipe lewat satu form, filter tipe, filter + ekspor
  laporan — pemeriksaan transaksi sengaja berbagi satu jendela karena
  pembuatan root Tk berulang di Windows bisa gagal membaca berkas Tcl).
  Tes ekspor kini mempatch `_ask_save_path` & `reveal_in_explorer` (tanpa
  jendela dialog/Explorer) lalu memeriksa: dialog dipanggil `pdf`/`xlsx`,
  file non-kosong tertulis, pembatalan tidak menulis file apa pun.
- Smoke test **39 modul OK**; kontrak navigasi (`sidebar._buttons`,
  daftar halaman) diperbarui ke key `transaction`.
- Screenshot: `_shots/transaction_…`, `transaction_gate_…`, `report_…`
  (report kini otomatis men-generate laporan agar preview terisi);
  screenshot `income_*`/`expense_*` lama dihapus (halaman sudah digabung).

---

## [1.0.2] — 2026-12-10

### Ditambahkan (gerbang onboarding user baru)

Saat aplikasi dipakai pertama kali (data desa & saldo awal masih default),
fitur **Pemasukan & Pengeluaran dinonaktifkan** sampai admin melengkapinya.

- **Kriteria lengkap:** nama desa terisi **dan** saldo awal > 0
  (`settings_service.is_onboarding_complete()` / `missing_setup_items()`).
- **Enforcement berlapis:**
  - *Service layer* — `transaction_service.create_transaction` menolak dengan
    `BusinessRuleError` berisi pesan ramah (bukan pesan generik).
  - *UI* — menu sidebar Pemasukan/Pengeluaran meredup; klik memunculkan toast
    peringatan lalu mengarahkan ke halaman **Pengaturan Desa**.
  - *Halaman transaksi* — banner kuning "Fitur … belum aktif" + daftar komponen
    yang kurang + tombol "Buka Pengaturan Desa"; tombol **Tambah** menjadi
    abu-abu nonaktif dan seluruh tombol aksi ikut terkunci.
- **Aktif otomatis kembali** setelah pengaturan/saldo awal disimpan
  (`MainView.refresh_gate()`): menu kembali terang, banner hilang, dan toast
  sukses "Data desa lengkap — fitur Pemasukan & Pengeluaran aktif".
- Halaman transaksi tetap bisa dibangun/dinavigasi saat gerbang aktif
  (kontrak tes tidak berubah); membaca data tidak ikut terkunci.

### Diperbaiki

- `BusinessRuleError("pesan spesifik")` tidak pernah tampil di UI —
  `user_message` selalu jatuh ke pesan generik kelas. Kini kelas punya
  `__init__` seperti `ValidationError` (pesan spesifik disalin ke
  `user_message`). Pesan ramah yang selama ini tersembunyi di
  `user_service`/`category_service`/`transaction_service` ikut tampil.

### Pengujian

- **110 tes lulus** (104 + 6 tes baru `tests/test_onboarding_gate.py`).
- Fixture tes transaksi/saldo/backup kini melengkapi `village_name` +
  `starting_balance`; skenario penerimaan menyelesaikan pengaturan sebelum
  transaksi pertama.
- Screenshot mode gerbang: `_shots/income_gate_…`, `expense_gate_…`,
  `settings_gate_…` (lewat `_ui_shot.py <halaman> 1366 768 gate`) — dua
  screenshot halaman terpisah kemudian digantikan `transaction_gate_…`
  saat menu digabung (lihat 1.0.3).

---

## [1.0.1] — 2026-12-08

### Diubah (refactor UI mengikuti acuan `contoh-aplikasi`)

Penyamaan tampilan dengan folder acuan `contoh-aplikasi/` (React/Tailwind +
`python_app`), fungsionalitas & 104 tes tidak berubah.

- **Modul tema baru `theme.py`** — `COLORS`/`LAYOUT`/`FONTS` jadi satu
  sumber kebenaran warna, jarak, dan font (Segoe UI).
- **Sidebar** — lambang desa asli (`assets/emblem.jpg`, ikut terkemas di
  `KasDesa.spec`), judul "KAS DESA" + subtitle desa/TA, menu 38px berikon,
  item aktif hijau tua `#1E6B3B` teks putih, Logout transparan;
  kartu info user dihapus (identitas pindah ke profile box topbar).
- **Topbar** — tinggi 58px: judul halaman di kiri, tanggal + profile box
  berbingkai di kanan (klik → Ganti Password / Logout).
- **Layar login** — kartu maks 410px dipusatkan vertikal dengan pita hijau
  berlambang emas, form berlabel tebal; jendela `460×720` (muat mode
  "Buat Admin Awal").
- **Dashboard** — 4 kartu KPI berlencana ikon dengan nilai berwarna,
  panel grafik tinggi tetap, baris bawah 3:1 (Transaksi Terbaru +
  Ringkasan Saldo Kas).
- **Tabel** — header `Treeview` terang `#F1F5F9`/`#475569`, baris zebra
  netral (pembeda hanya kolom Nominal) sesuai acuan.
- **Halaman Saldo** — 5 kartu ringkasan memakai komponen `StatCard`
  (lencana ikon + nilai berwarna).
- Geometry jendela utama `1366×768`.

### Diperbaiki

- Cache `CTkImage` lintas jendela → `TclError: image "pyimageN" doesn't exist`
  saat membangun jendela login setelah jendela utama (kini hanya citra PIL
  yang di-cache).
- Combo laporan melebar keluar panel (`sticky="ew"` → `sticky="w"`).
- Warna biru `#0EA5E9` (tombol Reset Password, irisan pie ke-6) di luar
  palet → slate netral `#475569`/`#334155`.

---

## [1.0.0] — 2026-12-07

Rilis pertama — seluruh Phase 1–12 master prompt selesai.

### Ditambahkan

**Autentikasi & keamanan**
- Login/logout, hash password **Argon2**, layar setup Admin pertama
  (tanpa akun default permanen).
- Hak akses Admin & Bendahara diperiksa di **service layer**
  (16 permission), bukan hanya UI.
- Validasi password: min. 8 karakter, campuran huruf/angka, tidak sama
  dengan username.
- Audit log append-only untuk semua aksi penting — tanpa password/hash.

**Transaksi**
- CRUD pemasukan & pengeluaran dengan kode unik `IN/EXP-YYYYMMDD-XXXX`.
- Nominal integer Rupiah; pengeluaran ditolak bila membuat saldo
  negatif; tanggal tak boleh masa depan.
- Soft-void (`ACTIVE`/`VOID`) + aktifkan kembali; hapus fisik khusus
  Admin & hanya transaksi VOID.
- Filter tanggal/kategori/status, pencarian, pagination.

**Saldo & dashboard**
- Saldo selalu diturunkan: `saldo awal + Σ pemasukan − Σ pengeluaran`.
- Kartu ringkasan, grafik batang bulanan & pie kategori (Matplotlib),
  transaksi terbaru, filter periode.

**Kategori & pengaturan**
- Kategori bertipe; yang sudah dipakai tidak bisa dihapus (aktif/nonaktif).
- Identitas desa (kepala laporan) + saldo awal, hanya Admin mengubah.

**Laporan & ekspor**
- 7 jenis laporan: pemasukan, pengeluaran, arus kas, rekap kategori,
  bulanan, tahunan, ringkasan saldo.
- Ekspor **PDF** (ReportLab, area tanda tangan pengesahan) dan
  **Excel** (OpenPyXL, format Rupiah, tanggal tipe-tanggal).

**Administrasi**
- Manajemen pengguna (tambah/ubah/nonaktifkan/reset password, proteksi
  Admin terakhir & diri sendiri).
- Audit log read-only dengan filter aksi.
- Backup SQLite (validasi integrity + skema) dan restore dengan
  salinan pengaman, verifikasi, audit, muat-ulang aplikasi.

**Aplikasi**
- Jendela utama modular: sidebar role-aware, topbar, 10 halaman,
  dialog form/konfirmasi, toast notifikasi berlabel teks.
- Data runtime di `%LOCALAPPDATA%\KasDesa` (database, log, exports,
  backups) — tidak pernah di folder instalasi.
- Logging rotatif dengan filter sensor data sensitif.
- Mode QA `main.py --smoke-test` (inisialisasi + impor 38 modul tanpa
  GUI).

**Pengemasan & dokumentasi**
- Konfigurasi PyInstaller (`KasDesa.spec`) → `dist\KasDesa\KasDesa.exe`
  (windowed, tanpa venv); build teruji: smoke exit 0 + startup GUI.
- Dokumentasi: README, USER_GUIDE, INSTALLATION, DEVELOPER_GUIDE,
  DATABASE_BACKUP_RESTORE, TESTING.

**Pengujian**
- 101+ tes: database, auth, permission, UI smoke, transaksi, saldo,
  laporan/ekspor, backup/restore, dan 14 skenario penerimaan.

### Diubah (iterasi UI responsif — 2026-12-07)

- Tampilan selalu terang (`set_appearance_mode("light")`) — tidak lagi
  mengikuti tema gelap Windows yang membuat entry/filter terlihat acak.
- **Responsif:** grafik dashboard dihitung ulang saat jendela di-resize;
  jumlah baris tabel menyesuaikan tinggi ruang; batas minimum jendela
  diturunkan ke 1024×600; filter transaksi & laporan menjadi 2 baris agar
  tidak tumpah di layar sempit.
- **Perapian:** panel filter putih konsisten di semua halaman; combo box
  berbingkai; kartu ringkasan dipadatkan; sidebar dirapatkan (info user &
  Logout selalu muat).
- Perbaikan bug tampilan: 5 kartu halaman Saldo tidak pernah ditampilkan
  (tidak di-`grid`); ruang kosong 250px di halaman Laporan; pagination
  terkompres karena tinggi header tabel tidak dihitung.

### Diperbaiki (selama pengembangan)

- `expunge` sebelum `flush` menyebabkan perubahan update/toggle hilang
  (5 titik service) → `flush()` wajib sebelum `expunge()`.
- Laporan pengeluaran selalu kosong karena parameter tipe transaksi
  diabaikan.
- `create_backup` membaca path database default, bukan database aktif.
- Setelah restore, `initialize_database()` tanpa path menyambung ke
  database yang salah.
- ttk menolak `anchor="right"` → `e`; render ulang tabel laporan;
  relasi `User.role` terpisah dari session (`lazy="selectin"`).
