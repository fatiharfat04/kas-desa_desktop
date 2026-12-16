"""
views/audit_view.py — Log audit (hanya Admin, read-only).

Tidak menyediakan edit/hapus — log bersifat append-only.
"""

from __future__ import annotations

import customtkinter as ctk

from components.data_table import DataTable
from components.notification import show_toast
from core.auth import Session
from core.exceptions import AppError
from core.logging_config import get_logger
from services import audit_service
from utils.date_format import format_datetime

logger = get_logger("audit_view")

ACTION_FILTERS = [
    "Semua Aktivitas",
    "LOGIN", "LOGOUT", "LOGIN_FAILED",
    "CREATE_TRANSACTION", "UPDATE_TRANSACTION", "VOID_TRANSACTION",
    "CREATE_CATEGORY", "UPDATE_CATEGORY",
    "CREATE_USER", "UPDATE_USER", "RESET_PASSWORD", "CHANGE_PASSWORD",
    "UPDATE_STARTING_BALANCE", "UPDATE_SETTINGS",
    "UPDATE_LOGO", "RESET_LOGO",
    "BACKUP", "RESTORE",
]


class AuditView(ctk.CTkFrame):
    def __init__(self, parent, session: Session, **kwargs):
        super().__init__(parent, fg_color="#F8FAFC", **kwargs)
        self.session = session
        self._build()

    def _build(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(20, 8))

        ctk.CTkLabel(
            header, text="Audit Log",
            font=ctk.CTkFont(size=16, weight="bold"), text_color="#1E293B",
        ).pack(side="left")

        ctk.CTkLabel(
            header, text="Read-only · append-only",
            font=ctk.CTkFont(size=12), text_color="#94A3B8",
        ).pack(side="right")

        filt = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=10,
                            border_width=1, border_color="#E2E8F0")
        filt.pack(fill="x", padx=24, pady=(0, 10))

        inner = ctk.CTkFrame(filt, fg_color="transparent")
        inner.pack(fill="x", padx=14, pady=10)

        ctk.CTkLabel(inner, text="Filter", font=ctk.CTkFont(size=12),
                     text_color="#64748B").pack(side="left", padx=(0, 6))
        self.combo_action = ctk.CTkOptionMenu(
            inner, width=230, height=30,
            values=ACTION_FILTERS,
            fg_color="#FFFFFF", text_color="#1E293B", button_color="#14532D",
            corner_radius=6, command=lambda _v: self.refresh(),
        )
        self.combo_action.pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            inner, text="Muat Ulang", width=110, height=30,
            fg_color="#14532D", hover_color="#166534",
            command=self.refresh,
        ).pack(side="left")

        ctk.CTkLabel(
            inner,
            text="Menampilkan 200 aktivitas terakhir",
            font=ctk.CTkFont(size=11), text_color="#94A3B8",
        ).pack(side="right")

        table_frame = ctk.CTkFrame(self, fg_color="#FFFFFF", corner_radius=10,
                                   border_width=1, border_color="#E2E8F0")
        table_frame.pack(fill="both", expand=True, padx=24, pady=(0, 18))

        self.table = DataTable(
            table_frame,
            columns=[
                {"id": "time", "title": "Waktu", "width": 150},
                {"id": "user", "title": "Pengguna", "width": 130},
                {"id": "action", "title": "Aksi", "width": 180},
                {"id": "entity", "title": "Objek", "width": 120},
                {"id": "desc", "title": "Deskripsi", "width": 430},
            ],
            height=18,
            empty_text="Belum ada aktivitas tercatat.",
        )
        self.table.pack(fill="both", expand=True, padx=10, pady=10)

    def refresh(self) -> None:
        action = self.combo_action.get()
        if action in ("Semua Aktivitas", ""):
            action = None

        try:
            from database.connection import session_scope

            with session_scope() as db:
                logs = audit_service.list_logs_for(
                    self.session, db, limit=200, action=action
                )
                # salin atribut sebelum session tutup
                rows = [
                    {
                        "time": l.created_at,
                        "user": (l.user.username if l.user else "—"),
                        "action": l.action,
                        "entity": (f"{l.entity_type} #{l.entity_id}"
                                   if l.entity_type else "—"),
                        "desc": l.description,
                    }
                    for l in logs
                ]
        except AppError as exc:
            show_toast(self, exc.user_message, "error")
            return
        except Exception:
            logger.exception("Gagal memuat audit log")
            show_toast(self, "Gagal memuat audit log", "error")
            return

        table_rows = [
            (format_datetime(r["time"]), r["user"], r["action"],
             r["entity"], r["desc"])
            for r in rows
        ]
        self.table.set_rows(table_rows)
