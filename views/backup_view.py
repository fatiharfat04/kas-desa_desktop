"""
views/backup_view.py — Backup & Restore database (khusus Admin).

Fitur:
- Buat backup (pilih lokasi / folder default) + daftar backup.
- Validasi file sebelum restore.
- Konfirmasi + info bahwa kondisi saat ini akan dibackup dulu.
- Setelah restore: aplikasi perlu dimuat ulang untuk koneksi baru.
"""

from __future__ import annotations

from pathlib import Path

import customtkinter as ctk
from tkinter import filedialog

from components.confirm_dialog import ask_confirm
from components.data_table import DataTable
from components.notification import show_toast
from core.auth import Session
from core.exceptions import AppError
from core.logging_config import get_logger
from services import backup_service
from utils.paths import get_backup_dir, get_database_path

logger = get_logger("backup_view")


class BackupView(ctk.CTkFrame):
    def __init__(self, parent, session: Session, **kwargs):
        super().__init__(parent, fg_color="#F8FAFC", **kwargs)
        self.session = session
        self._backups: list[Path] = []
        self._selected: Path | None = None
        self._build()

    def _build(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(20, 8))

        ctk.CTkLabel(
            header, text="Backup & Restore",
            font=ctk.CTkFont(size=16, weight="bold"), text_color="#1E293B",
        ).pack(side="left")

        ctk.CTkButton(
            header, text="+ Buat Backup", width=150, height=36,
            fg_color="#14532D", hover_color="#166534",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._on_backup,
        ).pack(side="right")

        # Info lokasi
        info = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=10,
                            border_width=1, border_color="#E2E8F0")
        info.pack(fill="x", padx=24, pady=(0, 10))

        ctk.CTkLabel(
            info,
            text=f"Database aktif: {get_database_path()}",
            font=ctk.CTkFont(size=12), text_color="#1E293B",
            anchor="w",
        ).pack(fill="x", padx=14, pady=(10, 0))
        ctk.CTkLabel(
            info,
            text=f"Folder backup: {get_backup_dir()}",
            font=ctk.CTkFont(size=12), text_color="#64748B",
            anchor="w",
        ).pack(fill="x", padx=14, pady=(2, 10))

        # Tabel backup
        ctk.CTkLabel(
            self, text="Daftar Backup",
            font=ctk.CTkFont(size=14, weight="bold"), text_color="#1E293B",
        ).pack(anchor="w", padx=26, pady=(4, 6))

        table_frame = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=10,
                                   border_width=1, border_color="#E2E8F0")
        table_frame.pack(fill="both", expand=True, padx=24, pady=(0, 8))

        self.table = DataTable(
            table_frame,
            columns=[
                {"id": "name", "title": "Nama File", "width": 330},
                {"id": "size", "title": "Ukuran", "width": 110,
                 "anchor": "e"},
                {"id": "modified", "title": "Dibuat", "width": 160},
                {"id": "valid", "title": "Valid", "width": 90,
                 "anchor": "center"},
            ],
            height=12,
            empty_text="Belum ada backup. Klik 'Buat Backup' untuk mulai.",
            on_select=self._on_select,
        )
        self.table.pack(fill="both", expand=True, padx=10, pady=10)

        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.pack(fill="x", padx=24, pady=(0, 18))

        self.btn_restore = ctk.CTkButton(
            bottom, text="Restore dari File Ini", width=180, height=34,
            fg_color="#D4A017", hover_color="#B8860B",
            state="disabled", command=self._on_restore,
        )
        self.btn_restore.pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            bottom, text="Pilih File Backup Lain…", width=190, height=34,
            fg_color="#E2E8F0", text_color="#1E293B", hover_color="#CBD5E1",
            command=self._on_restore_from_dialog,
        ).pack(side="left")

        ctk.CTkButton(
            bottom, text="Muat Ulang Daftar", width=150, height=34,
            fg_color="#E2E8F0", text_color="#1E293B", hover_color="#CBD5E1",
            command=self.refresh,
        ).pack(side="right")

    # ------------------------------------------------------------------ #

    def refresh(self) -> None:
        self._backups = backup_service.list_backups()
        rows = []
        for p in self._backups:
            try:
                size = p.stat().st_size
                import datetime as dt

                modified = dt.datetime.fromtimestamp(p.stat().st_mtime)
                valid = backup_service.validate_sqlite_file(p)
                rows.append((
                    p.name,
                    f"{size / 1024:.0f} KB",
                    f"{modified:%d/%m/%Y %H:%M}",
                    "Ya" if valid else "Tidak",
                ))
            except OSError:
                continue
        self.table.set_rows(rows, item_ids=[str(p) for p in self._backups])
        self._selected = None
        self.btn_restore.configure(state="disabled")

    def _on_select(self, item_id) -> None:
        self._selected = Path(item_id) if item_id else None
        self.btn_restore.configure(
            state="normal" if self._selected else "disabled"
        )

    # ------------------------------------------------------------------ #

    def _on_backup(self) -> None:
        dest = filedialog.asksaveasfilename(
            parent=self.winfo_toplevel(),
            title="Simpan backup ke…",
            defaultextension=".db",
            initialdir=str(get_backup_dir()),
            initialfile="kas_desa_backup.db",
            filetypes=[("SQLite Database", "*.db"), ("Semua file", "*.*")],
        )
        if not dest:
            return
        try:
            path = backup_service.create_backup(
                self.session, Path(dest)
            )
            show_toast(self, f"Backup berhasil: {path.name}", "success",
                       duration_ms=5000)
            self.refresh()
        except AppError as exc:
            show_toast(self, exc.user_message, "error")
        except Exception:
            logger.exception("Gagal membuat backup")
            show_toast(self, "Gagal membuat backup", "error")

    def _on_restore(self) -> None:
        if self._selected is None:
            return
        self._do_restore(self._selected)

    def _on_restore_from_dialog(self) -> None:
        path = filedialog.askopenfilename(
            parent=self.winfo_toplevel(),
            title="Pilih file backup…",
            initialdir=str(get_backup_dir()),
            filetypes=[("SQLite Database", "*.db"), ("Semua file", "*.*")],
        )
        if not path:
            return
        self._do_restore(Path(path))

    def _do_restore(self, path: Path) -> None:
        # Validasi dulu
        info = backup_service.inspect_backup(path)
        if not info["valid"]:
            show_toast(self, info["message"], "error")
            return

        ok = ask_confirm(
            self.winfo_toplevel(),
            "Konfirmasi Restore",
            f"Restore database dari:\n{path.name}\n\n"
            "• Data saat ini akan DIGANTI oleh isi backup.\n"
            "• Salinan kondisi saat ini akan dibuat otomatis sebagai "
            "pengaman.\n"
            "• Aplikasi perlu dimuat ulang setelah restore.\n\n"
            "Lanjutkan?",
            confirm_text="Restore", danger=True,
        )
        if not ok:
            return

        try:
            backup_service.restore_backup(self.session, path)
        except AppError as exc:
            show_toast(self, exc.user_message, "error")
            self.refresh()
            return
        except Exception:
            logger.exception("Gagal restore")
            show_toast(self, "Restore gagal — database tidak berubah",
                       "error")
            self.refresh()
            return

        show_toast(self, "Restore berhasil. Aplikasi akan dimuat ulang…",
                   "success", duration_ms=4000)

        # Muat ulang aplikasi (session baru + reconnect DB)
        root = self.winfo_toplevel()
        root.after(1500, self._restart_app)

    def _restart_app(self) -> None:
        """Restart: tutup session, dispose engine, buka layar login."""
        try:
            from services import auth_service

            auth_service.logout()
        except Exception:
            pass

        from database.connection import dispose_engine
        from database.initialization import initialize_database

        dispose_engine()
        initialize_database()

        root = self.winfo_toplevel()
        for w in root.winfo_children():
            w.destroy()

        from views.login_view import LoginWindow

        def on_success(session) -> None:
            from views.main_view import MainView

            for w in root.winfo_children():
                w.destroy()
            MainView(root, session, on_logout=lambda: _back_to_login(root))

        def _back_to_login(r) -> None:
            for w in r.winfo_children():
                w.destroy()
            r.geometry("460x600")
            LoginWindow(r, on_success=on_success)

        root.geometry("460x600")
        LoginWindow(root, on_success=on_success)
