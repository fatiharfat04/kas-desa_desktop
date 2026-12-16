# Panduan Pengujian

## 1. Menjalankan

```powershell
.venv\Scripts\python.exe -m pytest -q          # seluruh suite
.venv\Scripts\python.exe -m pytest tests/test_transactions.py -q
.venv\Scripts\python.exe -m pytest -q --tb=short   # ringkas bila gagal
```

**Status terakhir:** `112 passed` (seluruh suite, Python 3.12.4).

### Aturan emas tes

- Setiap tes memakai **database sementara**:
  fixture men-set `KAS_DESA_DATA_DIR` ke `tmp_path` lalu memanggil
  `initialize_database(...)`. **Database produksi tidak pernah
  disentuh.**
- Selalu bersihkan di akhir fixture: `clear_session()` +
  `dispose_engine()` + hapus environment variable.
- Jangan mengklaim tes lulus tanpa benar-benar menjalankannya.
- `tests/conftest.py` me-retry singkat pembuatan interpreter Tcl bila
  gagal inisialisasi berkas `.tcl` (intermiten di Windows —
  matplotlib#29119). Hanya kegagalan yang dikenal yang di-retry; error
  lain tetap gagal sebagai tes gagal. Jendela GUI juga sebaiknya
  dibagikan satu per tes (`_destroy()` + jeda kecil) untuk memperkecil
  jumlah root Tk dalam satu proses.

## 2. Peta Suite

| File | Cakupan |
|------|---------|
| `tests/test_database.py` | Skema, FK, seeder, inisialisasi |
| `tests/test_auth.py` | Login/logout, hash Argon2, ganti password, Admin pertama |
| `tests/test_permissions.py` | Hak akses per role di service layer |
| `tests/test_ui_smoke.py` | Import seluruh modul; membangun jendela utama & navigasi seluruh halaman |
| `tests/test_transactions.py` | CRUD transaksi, validasi, aturan saldo, void/restore, audit |
| `tests/test_balance_reports.py` | Rumus saldo, periode, 7 jenis laporan, ekspor PDF/Excel |
| `tests/test_backup_restore.py` | Backup valid, validasi file, restore dua arah, audit |
| `tests/test_acceptance.py` | 14 skenario penerimaan end-to-end + GUI per role |
| `tests/test_onboarding_gate.py` | Gerbang onboarding: service menolak, menu & tombol terkunci, aktif kembali setelah pengaturan lengkap |
| `tests/test_merged_ui.py` | Satu halaman/form Transaksi (sidebar, tipe dinamis, filter tipe) + filter jenis laporan & ekspor PDF/Excel |
| `tests/test_phase3_smoke.py` | Smoke setup awal (utilitas, jendela) |

## 3. Skenario Penerimaan (12.B)

`tests/test_acceptance.py` menjalankan seluruh skenario penerimaan
secara berurutan pada database sementara:

1. Admin login · 2. Admin membuat Bendahara · 3. Bendahara login ·
   *(setup: Admin melengkapi nama desa + saldo awal → gerbang onboarding
   terbuka)* · 4. Bendahara catat pemasukan · 5. Bendahara catat pengeluaran ·
6. Dashboard sinkron (saldo + grafik) · 7. Filter periode ·
8. Ekspor PDF · 9. Ekspor Excel · 10. Audit log lengkap ·
11. Backup · 12. Restore (data pasca-backup hilang) ·
13. Bendahara ditolak dari semua fungsi Admin ·
14. Tutup/buka aplikasi tanpa kehilangan data.

### Pengaturan Logo Desa

Jalankan `.venv\Scripts\python.exe -m pytest -q tests/test_logo.py`.
Tes menggunakan database sementara, berkas gambar buatan, dan cadangan
skema lama. Pengujian ekspor membuka kembali PDF dengan pypdf dan Excel
dengan OpenPyXL untuk semua jenis laporan dan kombinasi lokasi logo.

Tes interaksi memasang pengganti dialog berkas dan konfirmasi agar bisa
berjalan otomatis. Pada Windows dengan TkDND aktif, tes mengirim event
melalui penangan Tcl. Uji manual berikut melengkapi cakupan tersebut.

- [ ] Gulir **Pengaturan Desa** hingga kartu logo terlihat. Coba tombol
      unggah, Enter, Spasi dan pembatalan dialog Windows.
- [ ] Seret satu gambar dari File Explorer ke area unggah, lalu coba
      beberapa gambar sekaligus. Pastikan draf valid terakhir tetap ada.
- [ ] Simpan logo dan buka kembali aplikasi setelah memindahkan gambar
      sumber. Bandingkan kedua pratinjau dengan bilah samping dan hasil
      cetak PDF/Excel. Periksa tata letak pada skala 100% dan 125%.

## 4. Uji Manual GUI

Checklist bila melakukan uji interaktif (gunakan database sementara:
set `KAS_DESA_DATA_DIR` ke folder uji sebelum menjalankan `main.py`):

- [ ] Login & logout (sukses dan gagal)
- [ ] Navigasi semua halaman (Admin & Bendahara — menu berbeda)
- [ ] Form valid & tidak valid (tanggal salah, nominal 0, wajib kosong)
- [ ] Dialog konfirmasi (Ya/Batal benar-benar bekerja)
- [ ] Pencarian & filter transaksi (termasuk filter **Tipe** Semua/
      Pemasukan/Pengeluaran pada halaman Transaksi)
- [ ] Form tambah transaksi: ganti **Tipe** → daftar kategori & label
      Sumber/Penerima ikut berpindah
- [ ] Grafik & tabel menampilkan angka yang sama dengan laporan
- [ ] Resize jendela (min. 1100×640)
- [ ] Empty state (halaman tanpa data menampilkan pesan, bukan kosong)
- [ ] Error state (mis. kategori nonaktif → toast merah berisi teks)
- [ ] Gerbang onboarding: DB baru → menu Transaksi meredup,
      klik → toast peringatan + halaman Pengaturan; setelah nama desa &
      saldo awal tersimpan → menu aktif & banner hilang
- [ ] Laporan: ganti **Jenis Laporan** → tabel & ringkasan ikut berganti;
      tanggal salah → toast error, laporan tampilan tidak rusak
- [ ] Ekspor PDF/Excel → dialog "Simpan sebagai…" muncul (default
      `exports\`), memilih lokasi menulis file, Explorer terbuka menunjuk
      file tersebut; membatalkan → tidak ada file
- [ ] Backup → restore → data kembali

Bagian otomatis dari checklist ini sudah dicakup smoke test & acceptance
test; sisanya diverifikasi interaktif.

## 5. Uji Executable (PyInstaller)

```powershell
.venv\Scripts\python.exe -m PyInstaller --noconfirm KasDesa.spec

# Mode QA tanpa GUI — exit code 0 = seluruh modul termuat
dist\KasDesa\KasDesa.exe --smoke-test

# Lalu uji GUI: jalankan tanpa argumen, jendela login harus tampil,
# aplikasi tidak crash, tutup dengan normal.
```

Hasil terakhir: `--smoke-test` exit 0 (`SMOKE TEST OK (39 modul)`),
startup GUI stabil (10/12/2026, rebuild setelah gerbang onboarding).

## 6. Menulis Tes Baru

```python
@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("KAS_DESA_DATA_DIR", str(tmp_path))
    from database import connection, initialization
    initialization.initialize_database(tmp_path / "test.db")

    from core.auth import clear_session
    from services import auth_service
    auth_service.create_first_admin("admin", "Admin", "Admin1234!")
    admin = auth_service.login("admin", "Admin1234!")
    yield {"admin": admin, "tmp": tmp_path}

    clear_session()
    connection.dispose_engine()
    monkeypatch.delenv("KAS_DESA_DATA_DIR", raising=False)
```

Prinsip: uji **perilaku bisnis** (angka, penolakan, audit), bukan
detail implementasi; setiap aksi penting diverifikasi lewat data yang
benar-benar tersimpan (bukan nilai kembalian fungsi saja).

## 7. Anti-Pola

- ❌ `python -c "..."` panjang di cmd Windows (kutip rusak) → pakai
  file tes.
- ❌ Mengubah DB produksi untuk tes.
- ❌ Menjalankan tes tanpa `dispose_engine()` (kunci file WAL).
- ❌ Mengklaim "lulus" tanpa melihat output pytest.
