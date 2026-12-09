# Instalasi, Build & Distribusi

## 1. Prasyarat

| Komponen | Versi |
|----------|-------|
| Windows | 10/11 (64-bit) |
| Python | 3.11+ (dites di 3.12.4) |
| Disk | ±500 MB (venv + dependensi + build) |

Untuk **pengguna akhir** tidak perlu Python — cukup executable hasil
build (bagian 4).

---

## 2. Instalasi dari Source (Developer)

```powershell
cd C:\laragon\www\desktop-kas-desa
python -m venv .venv
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe main.py
```

> Di cmd Windows mungkin lebih sederhana tanpa mengaktifkan venv:
> selalu panggil interpreter melalui `.venv\Scripts\python.exe`.

Verifikasi instalasi:

```powershell
.venv\Scripts\python.exe -m pytest -q     # seluruh tes
.venv\Scripts\python.exe main.py --smoke-test   # tanpa GUI, exit 0 = OK
```

---

## 3. Lokasi Data (bukan folder instalasi)

Seluruh data runtime berada di direktori **pengguna**, tidak pernah di
folder instalasi/program:

```
%LOCALAPPDATA%\KasDesa\
├── kas_desa.db            # database utama
├── kas_desa.pre_restore.db  # (sementara) salinan sebelum restore
├── logs\                  # log rotatif (data sensitif disensor)
├── exports\               # PDF/Excel hasil ekspor
└── backups\               # file backup default
```

- Folder dibuat otomatis saat pertama dijalankan.
- Lokasi dapat dipindah sementara dengan environment variable
  `KAS_DESA_DATA_DIR` (dipakai untuk tes — jangan diatur di produksi
  kecuali Anda paham konsekuensinya).

---

## 4. Build Executable (PyInstaller)

```powershell
.venv\Scripts\python.exe -m pip install pyinstaller
.venv\Scripts\python.exe -m PyInstaller --noconfirm KasDesa.spec
```

Konfigurasi ada di `KasDesa.spec`:

- Mode **onedir** windowed → `dist\KasDesa\KasDesa.exe`
- `collect_data_files` untuk aset CustomTkinter, Matplotlib, ReportLab
- Hidden import: backend TkAgg, dialek SQLite SQLAlchemy, Argon2

### Menguji build

```powershell
# 1. Mode smoke (tanpa GUI): memuat 39 modul + inisialisasi DB
dist\KasDesa\KasDesa.exe --smoke-test
#    exit code 0 = lulus; jejak di %LOCALAPPDATA%\KasDesa\logs\

# 2. Startup GUI: jalankan biasanya — jendela login harus tampil,
#    aplikasi tidak boleh crash, tutup dengan normal.
```

Uji terakhir pada mesin ini:
- `--smoke-test` → **exit 0**, `SMOKE TEST OK (39 modul, v1.0.0)` (08/12/2026,
  build ulang setelah refactor UI + penambahan aset lambang desa)
- startup GUI → proses stabil, jendela tampil, terminate bersih.

### Syarat executable

- [x] Tidak bergantung pada venv/Python terpasang
- [x] Seluruh dependensi & aset ikut terkemas
- [x] Database & export di folder pengguna (bukan folder instalasi)
- [x] Folder export/backup dibuat otomatis
- [x] **Tidak** menyertakan database berisi data pribadi/kredensial
      (paket berisi kode saja — DB dibuat baru di mesin tujuan)

---

## 5. Distribusi

1. Zip folder `dist\KasDesa\` (seluruh isinya — .exe + _internal).
2. Sertakan `README.md` dan `docs\USER_GUIDE.md`.
3. **Jangan** sertakan: `.venv\`, `build\`, `tests\`, file `.db` apa pun,
   `.env`, atau folder `%LOCALAPPDATA%\KasDesa` mesin developer.
4. Penerima: ekstrak → klik `KasDesa.exe` → ikuti layar setup Admin
   pertama.

### Pembaruan versi

1. Increment `APP_VERSION` di `config.py` + catat di `CHANGELOG.md`.
2. Jalankan seluruh tes.
3. Build ulang dengan perintah di atas (hapus `build\` & `dist\` dulu
   bila ingin bersih: `pyinstaller --noconfirm --clean KasDesa.spec`).
4. Database lama **tidak perlu migrasi manual** — migrasi skema jalan
   otomatis saat aplikasi baru dibuka.

---

## 6. Uninstall

Hapus folder `dist\KasDesa` (atau folder instalasi). Data pengguna
dihapus terpisah dengan menghapus `%LOCALAPPDATA%\KasDesa\`
**setelah backup** dilakukan.
