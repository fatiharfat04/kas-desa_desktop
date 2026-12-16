from __future__ import annotations

import customtkinter as ctk

from components.data_table import DataTable


def test_auto_sized_report_table_keeps_long_values_accessible():
    app = ctk.CTk()
    try:
        app.geometry("700x320")
        table = DataTable(
            app,
            columns=[
                {"id": "code", "title": "Kode"},
                {"id": "description", "title": "Keterangan"},
                {"id": "receipt", "title": "No. Bukti"},
            ],
            auto_size_columns=True,
        )
        table.pack(fill="both", expand=True)
        description = (
            "Uraian kegiatan pembangunan dan pengadaan barang desa " * 4
        ).strip()
        table.set_rows([("IN-20261216-0001", description, "BUKTI-001")])
        app.update()

        assert (
            table.tree.column("description", "width")
            > table.tree.column("code", "width")
        )
        assert table.tree.xview()[1] < 1.0
        assert table.tree.set("0", "description") == description
        assert table._horizontal_scrollbar is not None
    finally:
        app.destroy()
