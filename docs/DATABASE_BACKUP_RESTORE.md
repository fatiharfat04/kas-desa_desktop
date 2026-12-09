# Backup & Restore Database

## 1. Yang Dibackup

Satu file SQLite: `%LOCALAPPDATA%\KasDesa\kas_desa.db` — berisi seluruh
transaksi, pengguna, kategori, pengaturan, dan audit log.

Format backup = salinan langsung database SQLite (bisa dibuka dengan
alat SQLite apa pun).

## 2. Membuat Backup (Admin)

**Menu Backup & Restore → + Buat Backup**

1. Pilih lokasi simpan (default: `%LOCALAPPDATA%\KasDesa\backups\`,
   beri nama jelas: `kas_desa_backup_20261207.db`).
2. Aplikasi menyalin database dengan mekanisme aman terhadap WAL,
   lalu **memvalidasi hasilnya** (integrity check + kelengkapan skema).
   Backup yang tidak valid langsung dihapus dan proses dilaporkan gagal.
3. Kejadian backup tercatat di Audit Log.

### Jadwal yang disarankan

| Frekuensi | Untuk |
|-----------|-------|
| Harian (otomatis/manual) | Desa dengan transaksi rutin |
| Sebelum restore/update | Wajib |
| Mingguan | Minimal, simpan salinan di lokasi terpisah |

> Simpan backup di **2 lokasi berbeda** (mis. flashdisk + cloud).
> Backup di folder yang sama dengan database tidak melindungi dari
> kegagalan disk.

## 3. Memeriksa File Backup

Sebelum restore, aplikasi selalu memeriksa:

- File ada dan merupakan database SQLite valid (integrity check `ok`);
- Memuat seluruh tabel aplikasi (`users`, `transactions`,
  `categories`, `audit_logs`, `village_settings`, `roles`);
- Versi skema diketahui.

File yang gagal validasi **ditolak** — database aktif tidak disentuh.

## 4. Restore (Admin)

**Menu Backup & Restore → pilih baris → Restore dari File Ini**
(atau *Pilih File Backup Lain…* untuk file di luar daftar).

Urutan aman yang dijalankan aplikasi:

1. **Validasi** file backup (ditolak bila rusak).
2. **Salinan pengaman** kondisi saat ini
   (`kas_desa.pre_restore.db` di samping database aktif).
3. **Tutup semua koneksi** database.
4. **Buang** file WAL/journal lama, salin file backup ke posisi
   database aktif.
5. **Sambung ulang** + `PRAGMA integrity_check`.
6. Bila gagal di langkah mana pun → database **otomatis dikembalikan**
   ke salinan pengaman, aplikasi tetap jalan.
7. **Catat di Audit Log** (aksi `RESTORE`).
8. Salinan pengaman dihapus; **aplikasi dimuat ulang** ke layar login.

### Setelah restore

- Login ulang dengan akun yang ada **di dalam backup** (akun yang
  dibuat setelah backup tidak akan ada).
- Verifikasi: cek transaksi terbaru, saldo, dan identitas desa.
- Kembalikan ke kondisi terakhir? → restore dari salinan pengaman
  (`*.pre_restore.db`) yang dibuat otomatis — segera salin ke lokasi
  aman bila Anda membutuhkannya (file ini dihapus otomatis saat
  restore sukses).

## 5. Pemulihan Bencana (PC baru / database hilang)

1. Instal aplikasi (atau siapkan executable) — lihat
   `INSTALLATION.md`.
2. Salin file backup ke komputer baru.
3. Jalankan aplikasi → buat Admin via layar setup (atau restore dulu
   bila backup sudah memuat akun Anda).
4. **Backup & Restore → Pilih File Backup Lain…** → pilih file →
   Restore.
5. Login dengan akun dari backup, verifikasi data.

## 6. Batasan yang Perlu Diketahui

- Restore **mengganti seluruh data** — transaksi yang dibuat setelah
  backup akan hilang.
- Backup bersifat **utuh (full)**, bukan inkremental.
- Backup berisi data pengguna dan transaksi — **lakukan enkripsi/
  akses terbatas** bila disimpan di cloud; jangan bagikan file `.db`
  ke pihak yang tidak berhak.
- Jangan mengedit file backup secara manual dengan alat lain selain
  untuk tujuan forensik — selalu uji hasilnya dengan restore ke
  komputer lain.

## 7. Troubleshooting

| Pesan | Penyebalan | Tindakan |
|-------|-----------|----------|
| "File bukan database SQLite valid" | File rusak/terpotong | Pakai file backup lain |
| "File tidak memiliki skema aplikasi" | File SQLite tapi bukan milik aplikasi | Pilih file yang benar |
| "Backup gagal dibuat" | Ruang disk/izin | Periksa kapasitas & izin folder |
| "Restore gagal — database dikembalikan" | Gagal di tengah proses | Database aman di kondisi sebelumnya; ulangi dengan file lain |
| Data setelah restore tidak cocok | Backup lebih lama dari dugaan | Cek tanggal file; cari salinan lebih baru |

Audit log selalu mencatat kapan backup/restore terjadi dan oleh siapa
(tanpa memuat isi password).
