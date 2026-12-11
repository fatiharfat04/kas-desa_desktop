"""
components/form_dialog.py — Dialog form generik dengan validasi per-field.

Penggunaan:
    dlg = FormDialog(parent, title="Tambah Pemasukan", fields=[...])
    parent.wait_window(dlg)
    if dlg.result: values = dlg.values
"""

from __future__ import annotations

from typing import Callable, Sequence

import customtkinter as ctk


class FormDialog(ctk.CTkToplevel):
    def __init__(
        self,
        parent,
        title: str,
        fields: Sequence[dict],
        on_submit: Callable[[dict], str | None] | None = None,
        submit_text: str = "Simpan",
        width: int = 460,
    ):
        """fields: list of dict:
            key, label, type ('text'|'password'|'combo'|'date'|'number'),
            required (bool), values (list untuk combo), default, placeholder
        on_submit(values) → mengembalikan string error, atau None bila sukses.
        """
        super().__init__(parent)
        self.title(title)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.fields = list(fields)
        self.on_submit = on_submit
        self.result = False
        self.values: dict = {}

        self.update_idletasks()
        est_h = 110 + len(self.fields) * 74 + 60
        x = parent.winfo_rootx() + (parent.winfo_width() - width) // 2
        y = parent.winfo_rooty() + max(
            (parent.winfo_height() - est_h) // 2, 10
        )
        self.geometry(f"{width}x{est_h}+{max(x, 0)}+{max(y, 0)}")

        ctk.CTkLabel(
            self, text=title,
            font=ctk.CTkFont(size=16, weight="bold"),
        ).pack(padx=24, pady=(20, 10), anchor="w")

        self._entries: dict[str, ctk.CTkEntry] = {}
        self._combos: dict[str, ctk.CTkOptionMenu] = {}
        self._vars: dict[str, ctk.StringVar] = {}
        self._labels: dict[str, ctk.CTkLabel] = {}

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=24)

        for field in self.fields:
            self._build_field(body, field)

        self.label_error = ctk.CTkLabel(
            self, text="", text_color="#DC2626",
            font=ctk.CTkFont(size=12), wraplength=400, justify="left",
        )
        self.label_error.pack(padx=24, pady=(6, 0), anchor="w")

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(side="bottom", fill="x", padx=24, pady=(10, 18))

        ctk.CTkButton(
            btn_row, text="Batal", width=100,
            fg_color="#E2E8F0", text_color="#1E293B",
            hover_color="#CBD5E1", command=self.destroy,
        ).pack(side="right", padx=(8, 0))

        ctk.CTkButton(
            btn_row, text=submit_text, width=120,
            fg_color="#14532D", hover_color="#166534",
            font=ctk.CTkFont(size=13, weight="bold"),
            command=self._submit,
        ).pack(side="right")

        self.protocol("WM_DELETE_WINDOW", self.destroy)
        self.bind("<Return>", lambda _e: self._submit())
        self.bind("<Escape>", lambda _e: self.destroy())
        self.after(80, self._focus_first)

    # ------------------------------------------------------------------ #

    def _build_field(self, parent, field: dict) -> None:
        key = field["key"]
        label = field["label"] + (" *" if field.get("required") else "")

        lbl = ctk.CTkLabel(
            parent, text=label, font=ctk.CTkFont(size=12),
            text_color="#1E293B", anchor="w",
        )
        lbl.pack(fill="x", pady=(8, 2))
        self._labels[key] = lbl

        ftype = field.get("type", "text")
        default = field.get("default", "")

        if ftype == "combo":
            values = field.get("values", [])
            var = ctk.StringVar(value=default or (values[0] if values else ""))
            combo = ctk.CTkOptionMenu(
                parent, variable=var, values=values,
                height=36, corner_radius=8, width=200,
                fg_color="#FFFFFF", text_color="#1E293B",
                button_color="#14532D",
                # Callback opsional: field lain bisa ikut menyesuaikan
                # diri (mis. daftar kategori mengikuti tipe transaksi).
                command=field.get("on_change"),
            )
            combo.pack(fill="x")
            self._combos[key] = combo
            self._vars[key] = var
        else:
            show = "*" if ftype == "password" else ""
            entry = ctk.CTkEntry(
                parent, height=36, corner_radius=8, show=show,
                placeholder_text=field.get("placeholder", ""),
            )
            entry.insert(0, str(default) if default is not None else "")
            entry.pack(fill="x")
            self._entries[key] = entry

    def _focus_first(self) -> None:
        if self._entries:
            first = next(iter(self._entries.values()))
            first.focus_set()
            first.select_range(0, "end")

    def _collect(self) -> dict:
        values = {}
        for field in self.fields:
            key = field["key"]
            if key in self._combos:
                values[key] = self._vars[key].get()
            else:
                values[key] = self._entries[key].get()
        return values

    def _submit(self) -> None:
        self.label_error.configure(text="")
        values = self._collect()

        # Cek wajib isi
        for field in self.fields:
            if field.get("required") and not str(values.get(field["key"], "")).strip():
                self.label_error.configure(
                    text=f"{field['label']} wajib diisi."
                )
                return

        if self.on_submit is not None:
            error = self.on_submit(values)
            if error:
                self.label_error.configure(text=error)
                return

        self.values = values
        self.result = True
        self.destroy()
