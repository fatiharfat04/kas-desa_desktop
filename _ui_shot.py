"""Screenshot halaman aplikasi untuk penilaian visual.

Pakai database SEMENTARA (KAS_DESA_DATA_DIR → tmp), tidak menyentuh
data produksi. Pemakaian:
    python _ui_shot.py <halaman> [lebar] [tinggi]
Contoh:
    python _ui_shot.py dashboard 1366 768
    python _ui_shot.py income 1024 600
"""

from __future__ import annotations

import datetime as dt
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

os.environ["KAS_DESA_DATA_DIR"] = tempfile.mkdtemp(prefix="kasdesa_shot_")

# Halaman & ukuran jendela dibaca dulu — menentukan apakah perlu data uji
page = sys.argv[1] if len(sys.argv) > 1 else "dashboard"
width = int(sys.argv[2]) if len(sys.argv) > 2 else 1366
height = int(sys.argv[3]) if len(sys.argv) > 3 else 768
# Mode "gate" = tampilkan gerbang onboarding (data desa belum diisi)
GATE = "gate" in sys.argv[4:]

from database.initialization import initialize_database  # noqa: E402

import config  # noqa: E402

initialize_database()

from services import (  # noqa: E402
    auth_service,
    category_service,
    settings_service,
    transaction_service,
)

if page != "login_setup":
    # Mode setup butuh database KOSONG (belum ada pengguna sama sekali)
    admin = auth_service.create_first_admin("admin", "Administrator", "Admin1234!")
    sess = auth_service.login("admin", "Admin1234!")

if page != "login_setup" and not GATE:
    settings_service.update_settings(
        sess,
        starting_balance=10_000_000,
        village_name="Desa Sukamaju",
        subdistrict="Cibinong",
        regency="Bogor",
        province="Jawa Barat",
        address="Jl. Raya Sukamaju No. 1, Kec. Cibinong",
    )

    # --- data uji: 20 pemasukan + 20 pengeluaran ----------------------- #
    cats_in = category_service.list_categories(
        sess, transaction_type="INCOME", active_only=True)
    cats_ex = category_service.list_categories(
        sess, transaction_type="EXPENSE", active_only=True)
    today = dt.date.today()
    sources_in = ["APBDes / Dana Desa", "ADD", "Bagi Hasil Pajak",
                  "Retribusi Pasar", "Bantuan Provinsi"]
    sources_ex = ["Toko Bangunan Jaya", "PT Sumber Air", "Operator Sekolah",
                  "Honor Kegiatan", "Kebersihan Lingkungan"]
    for i in range(20):
        d = today - dt.timedelta(days=i * 3)
        transaction_service.create_transaction(sess, {
            "transaction_date": d,
            "category_id": cats_in[i % len(cats_in)].id,
            "source_or_recipient": sources_in[i % len(sources_in)],
            "amount": 750_000 + i * 137_500,
            "description": f"Penerimaan periode ke-{i + 1}",
        }, "INCOME")
        transaction_service.create_transaction(sess, {
            "transaction_date": d,
            "category_id": cats_ex[i % len(cats_ex)].id,
            "source_or_recipient": sources_ex[i % len(sources_ex)],
            "amount": 350_000 + i * 61_000,
            "description": f"Pengeluaran operasional ke-{i + 1}",
            "payment_method": "Transfer" if i % 2 else "Tunai",
            "receipt_number": f"Bukti/{i + 1:03d}",
        }, "EXPENSE")

# --- UI ----------------------------------------------------------------- #
import customtkinter as ctk  # noqa: E402

ctk.set_appearance_mode("light")  # sama dengan main.py

from views.main_view import MainView  # noqa: E402

app = ctk.CTk()
view = None
if page in ("login", "login_setup"):
    # Layar login memakai window sendiri (ukuran & judul berbeda)
    from theme import LAYOUT  # noqa: E402
    from views.login_view import LoginWindow  # noqa: E402

    login_w = LAYOUT["login_width"]
    login_h = LAYOUT["login_height"]
    win = LoginWindow(app, on_success=lambda _s: None)
    print(f"mode login: {'setup' if win.setup_mode else 'normal'}")
    app.geometry(f"{login_w}x{login_h}+10+10")
    grab_title = f"Login — {config.APP_FULL_NAME}"
else:
    view = MainView(app, sess, on_logout=lambda: None)
    app.geometry(f"{width}x{height}+10+10")
    grab_title = config.APP_FULL_NAME
    view.navigate(page)
    if page == "report":
        # Tampilkan laporan nyata (bukan panel kosong) pada screenshot
        rep = view._pages.get("report")
        if rep is not None:
            rep._generate()
app.lift()
app.attributes("-topmost", True)
app.update()

OUT = ROOT / "_shots"
OUT.mkdir(exist_ok=True)


def grab_window(hwnd_title: str):
    """Ambil gambar window via PrintWindow (tak terpengaruh blokir layar).

    Pencarian window DIKUNCI ke PID proses ini agar tidak pernah salah
    sasaran ke jendela lain yang judulnya sama.
    """
    import ctypes
    from ctypes import wintypes

    from PIL import Image

    user32 = ctypes.windll.user32
    gdi32 = ctypes.windll.gdi32
    my_pid = ctypes.windll.kernel32.GetCurrentProcessId()

    matches: list[int] = []

    def _enum(hwnd, _lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        pid = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if pid.value != my_pid:
            return True
        n = user32.GetWindowTextLengthW(hwnd)
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        if buf.value == hwnd_title:
            matches.append(hwnd)
        return True

    ENUMPROC = ctypes.WINFUNCTYPE(
        ctypes.c_bool, wintypes.HWND, wintypes.LPARAM
    )
    user32.EnumWindows(ENUMPROC(_enum), 0)
    if not matches:
        raise RuntimeError(
            f"Window '{hwnd_title}' milik PID {my_pid} tidak ditemukan"
        )
    hwnd = matches[0]
    if len(matches) > 1:
        print(f"CATATAN: {len(matches)} window cocok, memakai hwnd={hwnd}")

    rect = wintypes.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(rect))
    w, h = rect.right - rect.left, rect.bottom - rect.top
    if w <= 0 or h <= 0:
        raise RuntimeError("Ukuran window tidak valid")

    class BI(ctypes.Structure):
        _fields_ = [
            ("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
            ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
            ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
            ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
            ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
            ("biClrImportant", wintypes.DWORD),
        ]

    hdc = user32.GetWindowDC(hwnd)
    mfc = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    old = gdi32.SelectObject(mfc, bmp)
    # 2 = PW_RENDERFULLCONTENT (diperlukan untuk window hardware-accelerated)
    ok = user32.PrintWindow(hwnd, mfc, 2)
    if not ok:
        ok = user32.PrintWindow(hwnd, mfc, 0)
    bi = BI(ctypes.sizeof(BI), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mfc, bmp, 0, h, buf, ctypes.byref(bi), 0)
    img = Image.frombuffer("RGB", (w, h), buf, "raw", "BGRX", 0, 1)
    gdi32.SelectObject(mfc, old)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mfc)
    user32.ReleaseDC(hwnd, hdc)
    return img


def shoot() -> None:
    import time

    app.lift()
    app.attributes("-topmost", True)
    app.focus_force()
    # Paksa beberapa siklus paint sebelum mengambil gambar
    for _ in range(20):
        app.update()
        time.sleep(0.03)
    img = grab_window(grab_title)
    out = OUT / (
        f"{page}{'_gate' if GATE else ''}_{img.size[0]}x{img.size[1]}.png"
    )
    img.save(out)
    print(f"SAVED {out} (window {img.size[0]}x{img.size[1]})")

    # Diagnostik tata letak: y & tinggi tiap widget di halaman
    if view is not None:
        print(f"DIAG: _current={view._current!r} "
              f"topbar={view.topbar.title_label.cget('text')!r} "
              f"sidebar_active={view.sidebar._active_key!r} "
              f"pages={sorted(view._pages)}")
        for k, p in sorted(view._pages.items()):
            try:
                print(f"    page {k!r}: mapped={p.winfo_ismapped()} "
                      f"w={p.winfo_width()} h={p.winfo_height()}")
            except Exception as exc:  # pragma: no cover - diagnostik
                print(f"    page {k!r}: {exc}")
    page_obj = view._pages.get(page) if view is not None else None
    if page_obj is not None:
        print(f"--- struktur halaman '{page}' "
              f"(tinggi page={page_obj.winfo_height()}) ---")
        for w in page_obj.winfo_children():
            try:
                print(f"  {w.winfo_class():18} y={w.winfo_y():5} "
                      f"h={w.winfo_height():5} expand?"
                      f" {w.winfo_manager()}")
            except Exception:
                pass
    app.destroy()


app.after(1600, shoot)
app.mainloop()

from database.connection import dispose_engine  # noqa: E402

dispose_engine()
