# Sistem Informasi Keuangan Kas Desa

Aplikasi **desktop Windows** untuk pencatatan keuangan kas desa:
pemasukan, pengeluaran, saldo, laporan (PDF/Excel), manajemen pengguna,
audit log, dan backup/restore.

> **Catatan:** aplikasi ini merupakan sistem pencatatan kas sederhana dan
> **bukan** sistem resmi APBDes/Siskeudes. Kesesuaian regulasi harus
> diverifikasi terhadap aturan yang berlaku sebelum digunakan resmi.

## Teknologi

| Komponen | Teknologi |
|----------|-----------|
| Bahasa | Python 3.11+ (diuji di 3.12) |
| GUI | CustomTkinter |
| Database | SQLite + SQLAlchemy 2.x |
| Grafik | Matplotlib |
| PDF / Excel | ReportLab / OpenPyXL |
| Hash password | Argon2 (argon2-cffi) |
| Testing | pytest |
| Packaging | PyInstaller |

## Fitur

- Autentikasi & hak akses (Admin, Bendahara) — diperiksa di service layer
- **Satu halaman Transaksi** — Pemasukan & Pengeluaran digabung: pilih tipe
  langsung di form tambah (validasi integer Rupiah, saldo tidak negatif)
- Manajemen kategori (aktif/nonaktif, histori terjaga)
- Saldo kas selalu dihitung dari transaksi
- Dashboard dengan grafik dan filter periode
- Laporan (7 jenis) + ekspor PDF & Excel — filter jenis/tanggal/kategori;
  pilih lokasi simpan lewat dialog, File Explorer terbuka otomatis
- Manajemen pengguna, audit log, pengaturan desa
- **Gerbang onboarding** — fitur Transaksi terkunci (menu meredup +
  peringatan) sampai nama desa & saldo awal diisi; otomatis aktif kembali
- Backup & restore database SQLite

## Cara Menjalankan (Windows PowerShell)

```powershell
cd C:\laragon\www\desktop-kas-desa
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

## Menjalankan Tes

```powershell
.\.venv\Scripts\Activate.ps1
pytest -q
```

## Lokasi Data Aplikasi

Database, log, export, dan backup berada di:

```
%LOCALAPPDATA%\KasDesa\
├── kas_desa.db
├── logs\
├── exports\
└── backups\
```

(Lokasi dapat diubah dengan environment variable `KAS_DESA_DATA_DIR`.)

## Struktur Proyek

```
├── main.py            # entry point
├── config.py          # konfigurasi pusat
├── theme.py           # design tokens: warna, jarak, font, lambang desa
├── assets/            # aset UI (emblem.jpg — lambang desa)
├── database/          # koneksi, model, inisialisasi, seeder, migrasi
├── core/              # auth, permissions, validators, exceptions, logging
├── services/          # logika bisnis (satu-satunya yang menyentuh data)
├── views/             # halaman CustomTkinter
├── components/        # komponen UI reusable
├── utils/             # currency, date_format, paths, file_dialogs
├── docs/              # dokumentasi
└── tests/             # pytest
```

## Build Executable

```powershell
pip install pyinstaller
pyinstaller --noconfirm KasDesa.spec
# hasil: dist\KasDesa\KasDesa.exe (mode windowed, tanpa venv)

# Uji build tanpa GUI (exit code 0 = lulus):
dist\KasDesa\KasDesa.exe --smoke-test
```

Detail build, distribusi, dan panduan uji ada di `docs/INSTALLATION.md`.

## Akun Awal

Tidak ada akun atau password default. Saat pertama dijalankan (belum ada
pengguna), aplikasi menampilkan **layar setup** untuk membuat akun Admin
pertama yang Anda pilih sendiri. Jangan membagikan password tersebut.

## Dokumentasi

| Dokumen | Isi |
|---------|-----|
| `docs/USER_GUIDE.md` | Panduan pemakaian untuk Admin & Bendahara |
| `docs/INSTALLATION.md` | Instalasi, build executable, distribusi |
| `docs/DEVELOPER_GUIDE.md` | Arsitektur, konvensi, menambah fitur |
| `docs/DATABASE_BACKUP_RESTORE.md` | Backup, restore, pemulihan bencana |
| `docs/TESTING.md` | Cara menjalankan & menulis tes |
| `CHANGELOG.md` | Riwayat perubahan |
