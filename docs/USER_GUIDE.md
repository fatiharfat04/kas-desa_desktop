# Panduan Pengguna — Sistem Informasi Keuangan Kas Desa

Panduan ini untuk **Admin** dan **Bendahara** yang menggunakan aplikasi
di komputer Windows.

---

## 1. Menjalankan Aplikasi

- **Dari source:** `python main.py` (lihat `INSTALLATION.md`).
- **Dari executable:** klik ganda `KasDesa.exe`.

Saat pertama kali (belum ada pengguna sama sekali), layar **setup**
muncul untuk membuat akun **Admin** pertama:

1. Isi username, nama lengkap, dan password (min. 8 karakter, campuran
   huruf & angka, tidak sama dengan username).
2. Simpan — Anda akan masuk sebagai Admin.

> **Tidak ada akun default.** Password yang Anda buat hanya Anda yang
> tahu; aplikasi tidak menyimpan password dalam bentuk asli.

---

## 2. Dasar Navigasi

| Menu | Fungsi | Admin | Bendahara |
|------|--------|:-----:|:---------:|
| Dashboard | Ringkasan saldo, grafik, transaksi terbaru | ✓ | ✓ |
| Pemasukan | Catat & kelola pemasukan | ✓ | ✓ |
| Pengeluaran | Catat & kelola pengeluaran | ✓ | ✓ |
| Kategori | Kelola kategori transaksi | ✓ | lihat saja |
| Saldo Kas | Saldo per periode + histori | ✓ (ubah saldo awal) | lihat saja |
| Laporan | Laporan + ekspor PDF/Excel | ✓ | ✓ |
| Pengguna | Tambah/ubah/nonaktifkan akun | ✓ | ✗ |
| Audit Log | Riwayat aktivitas sistem | ✓ | ✗ |
| Backup & Restore | Salin & pulihkan database | ✓ | ✗ |
| Pengaturan Desa | Identitas desa & saldo awal | ✓ | lihat saja |

Menu yang tidak berhak Anda buka tidak ditampilkan — dan sistem tetap
menolaknya di sisi server (bukan sekadar disembunyikan).

**Akun:** menu **Akun ▾** di pojok kanan atas → *Ganti Password*.
**Logout:** tombol merah di bawah sidebar.

---

## 3. Mencatat Transaksi

### Pemasukan
1. Buka **Pemasukan** → **+ Tambah Pemasukan**.
2. Isi tanggal (format `dd/mm/yyyy`), kategori, sumber dana, nominal
   (angka saja, boleh pakai titik: `1.500.000`), keterangan opsional.
3. **Simpan**. Kode transaksi otomatis dibuat, mis. `IN-20261207-0001`.

### Pengeluaran
Sama seperti pemasukan, dengan **Penerima** dan metode pembayaran.
Sistem menolak pengeluaran yang membuat saldo menjadi **negatif**.

### Mengubah / Membatalkan
- Pilih baris di tabel → **Ubah** (hanya transaksi aktif) atau
  **Batalkan** (soft-void — transaksi tetap tercatat di riwayat dan tidak
  dihitung pada saldo).
- Transaksi terbatalkan bisa **diaktifkan** kembali.
- **Hapus Fisik** hanya untuk Admin dan hanya transaksi yang sudah
  dibatalkan.

### Filter & Pencarian
Di atas tabel: kata kunci (kode/keterangan), rentang tanggal, kategori,
status (Aktif/Dibatalkan), lalu **Terapkan**. **Reset** mengembalikan
tampilan default.

---

## 4. Dashboard

- Empat kartu: **Saldo Kas, Total Pemasukan, Total Pengeluaran,
  Jumlah Transaksi** — semuanya dihitung dari database.
- Grafik batang pemasukan vs pengeluaran 6 bulan terakhir dan pie
  pengeluaran per kategori.
- Filter periode kanan atas (kosongkan = seluruh data).

---

## 5. Laporan & Ekspor

1. Buka **Laporan**.
2. Pilih jenis laporan: Pemasukan, Pengeluaran, Arus Kas, Rekap per
   Kategori, Rekap Bulanan, Rekap Tahunan, atau Ringkasan Saldo.
3. Atur periode (default: bulan berjalan) dan kategori (opsional).
4. **Tampilkan Laporan** → preview + ringkasan saldo tampil.
5. **Ekspor PDF** atau **Ekspor Excel** — file tersimpan di
   `%LOCALAPPDATA%\KasDesa\exports\`.

PDF memuat identitas desa (atur di **Pengaturan Desa**), periode, tabel
data, total, saldo awal/akhir, serta **area tanda tangan pengesahan**
(dicetak/diisi manual — bukan tanda tangan digital).

---

## 6. Saldo Kas

Halaman **Saldo Kas** menampilkan:

- **Saldo Awal Desa** — saldo sebelum ada transaksi (diatur Admin di
  Pengaturan Desa / tombol *Ubah Saldo Awal*).
- **Saldo Awal Periode** — saldo sampai sehari sebelum periode dimulai.
- Total pemasukan & pengeluaran periode, **Saldo Akhir Periode**.
- Tabel seluruh transaksi aktif yang membentuk saldo (rekonsiliasi).

> Aturan: **Saldo = Saldo Awal + Σ Pemasukan − Σ Pengeluaran**.
> Transaksi yang dibatalkan tidak dihitung.

---

## 7. Kategori

- Kategori memiliki tipe (Pemasukan/Pengeluaran) dan hanya boleh
  dipakai sesuai tipe.
- Kategori yang **sudah dipakai tidak dapat dihapus** — nonaktifkan
  saja agar histori transaksi tetap utuh.
- Kategori nonaktif tidak muncul di form transaksi baru.
- Bendahara hanya dapat melihat daftar kategori.

---

## 8. Manajemen Pengguna (Admin)

- **+ Tambah Pengguna**: username, nama, peran (Admin/Bendahara),
  password awal.
- **Ubah**: nama lengkap & peran.
- **Nonaktifkan**: pengguna tidak bisa login sampai diaktifkan lagi
  (akun tidak dihapus agar histori tetap terjaga).
- **Reset Password**: menghasilkan password sementara yang **hanya
  ditampilkan sekali** — bagikan langsung ke penggunanya.
- Sistem menolak menonaktifkan diri sendiri atau menurunkan Admin
  aktif terakhir.

---

## 9. Audit Log (Admin)

Riwayat semua aktivitas penting: login (berhasil/gagal), CRUD
transaksi, perubahan pengguna, pengaturan, backup/restore, ekspor.
Filter per jenis aktivitas. Log **hanya bisa dibaca** — tidak bisa
diubah atau dihapus, dan tidak pernah memuat password.

---

## 10. Backup & Restore (Admin)

Ringkas — detail lengkap di `DATABASE_BACKUP_RESTORE.md`:

- **+ Buat Backup** → pilih lokasi (default `backups\`). File backup
  divalidasi otomatis.
- **Restore**: pilih file backup → konfirmasi. Data saat ini akan
  diganti; salinan pengaman dibuat otomatis dan aplikasi dimuat ulang
  setelah selesai.
- Lakukan backup rutin (mis. mingguan) dan simpan salinan di lokasi
  terpisah (flashdisk/cloud).

---

## 11. Pengaturan Desa (Admin)

Identitas: **Nama Desa, Kecamatan, Kabupaten, Provinsi, Alamat, Saldo
Awal Kas**. Identitas ini menjadi kepala laporan PDF/Excel. Setiap
perubahan tercatat di Audit Log.

> **Penting — syarat fitur Pemasukan & Pengeluaran.** Saat aplikasi
> dipakai pertama kali, kedua menu itu **dinonaktifkan** (tampil meredup)
> dan kliknya menampilkan peringatan. Isilah **Nama Desa** dan **Saldo
> Awal Kas** (lewat tombol *Ubah Pengaturan*) — begitu keduanya tersimpan,
> menu langsung aktif kembali dan transaksi dapat dicatat.

---

## 12. Troubleshooting

| Gejala | Penyebab | Solusi |
|--------|----------|--------|
| Menu Pemasukan/Pengeluaran meredup & ada peringatan | Data desa belum lengkap | Isi Nama Desa + Saldo Awal di Pengaturan Desa (Admin) |
| "Saldo tidak mencukupi" | Pengeluaran > saldo saat ini | Catat pemasukan dulu / kurangi nominal |
| "Kategori nonaktif" | Kategori dimatikan | Pilih kategori lain atau aktifkan kembali (Admin) |
| Laporan kosong | Periode tidak ada transaksi | Periksa rentang tanggal |
| Login ditolak | Password salah / akun nonaktif | Admin reset password; periksa status akun |
| Grafik tidak tampil | Gangguan render | Periksa log di `%LOCALAPPDATA%\KasDesa\logs\` |
| Aplikasi error | — | Laporkan isi log terakhir ke Admin/developer |

**Data penting selalu backup.** Folder data:
`%LOCALAPPDATA%\KasDesa\`.
