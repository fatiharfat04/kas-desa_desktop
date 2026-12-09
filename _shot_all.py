"""Jalankan _ui_shot.py untuk semua halaman secara BERURUTAN (satu per satu).

 dipakai untuk memperbarui seluruh set screenshot final refactor UI.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = ROOT / ".venv" / "Scripts" / "python.exe"
SHOT = ROOT / "_ui_shot.py"

PAGES = [
    "dashboard", "income", "expense", "category", "balance", "report",
    "user", "audit", "backup", "settings", "login", "login_setup",
]

KEEP = re.compile(r"^(SAVED|DIAG|mode login|CATATAN)")

for page in PAGES:
    print(f"\n=== {page} ===")
    proc = subprocess.run(
        [str(PY), str(SHOT), page],
        cwd=str(ROOT), capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=300,
    )
    for line in (proc.stdout or "").splitlines():
        if KEEP.match(line.strip()):
            print(f"  {line.strip()}")
    if proc.returncode != 0:
        print(f"  GAGAL (rc={proc.returncode})")
        print((proc.stderr or "").strip()[-1500:])
        sys.exit(1)

print("\nSEMUA HALAMAN SELESAI")
