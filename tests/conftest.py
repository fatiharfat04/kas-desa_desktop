"""Konfigurasi pytest bersama — memastikan root proyek di sys.path.

Catatan lingkungan (Windows): pembuatan interpreter Tcl baru sesekali
gagal dengan `_tkinter.TclError: invalid command name "tcl_findLibrary"`
(intermiten, terdokumentasi di matplotlib#29119 — bug lingkungan Tk,
bukan aplikasi). Karena itu pembuatan interpreter di-retry singkat di
sini; kegagalan yang tetap berlanjut tetap diteruskan sebagai kegagalan
tes asli (tidak pernah ditelan diam-diam).
"""

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import _tkinter  # noqa: E402

_ORIG_CREATE = _tkinter.create
_RETRY_LIMIT = 3
_retry_stats = {"attempts": 0, "recovered": 0}


def _create_with_retry(*args, **kwargs):
    """Retry pembuatan interpreter Tcl bila gagal membaca berkas inisialisasi."""
    global _retry_stats
    try:
        return _ORIG_CREATE(*args, **kwargs)
    except _tkinter.TclError as exc:
        message = str(exc)
        # Hanya retry untuk kegagalan inisialisasi yang dikenal intermiten
        # (berkas .tcl ada tapi terbaca gagal / pencarian pustaka Tcl gagal);
        # error lain (mis. tidak ada display) tetap langsung melempar.
        transient = (
            "tcl_findLibrary" in message
            or "Can't find a usable" in message
            or "couldn't read file" in message
        )
        if not transient:
            raise
        last = exc
        for attempt in range(1, _RETRY_LIMIT + 1):
            _retry_stats["attempts"] += 1
            time.sleep(0.3 * attempt)
            try:
                out = _ORIG_CREATE(*args, **kwargs)
            except _tkinter.TclError as exc2:
                last = exc2
                continue
            _retry_stats["recovered"] += 1
            print(
                f"[conftest] Tk Tcl init gagal sekali, retry #{attempt} "
                f"berhasil (lingkungan Windows intermiten)",
                file=sys.stderr,
                flush=True,
            )
            return out
        raise last


_tkinter.create = _create_with_retry
