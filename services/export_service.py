"""
services/export_service.py — Ekspor laporan ke PDF (ReportLab) dan
Excel (OpenPyXL).

Format PDF:
- Identitas desa, judul laporan, periode, tanggal cetak
- Tabel transaksi + total pemasukan/pengeluaran + saldo awil/akhir
- Area tanda tangan sebagai RUANG PENGESAHAN (bukan tanda tangan digital)

Format Excel:
- Header laporan, informasi periode, data, format Rupiah,
  total & ringkasan, lebar kolom wajar, tanggal sebagai tipe tanggal Excel.
"""

from __future__ import annotations

import datetime as dt
import logging
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from core import permissions as perms
from core.auth import Session as AuthSession
from core.auth import require_session
from core.exceptions import AppError, DatabaseError
from services.report_service import ReportResult
from services.settings_service import get_logo
from utils.logo import render_logo
from utils.currency import format_rupiah
from utils.date_format import format_date_id
from utils.paths import get_export_dir

logger = logging.getLogger("kasdesa.export")


def _require(sess: AuthSession | None) -> AuthSession:
    sess = sess or require_session()
    perms.require(sess, perms.PERM_REPORT_EXPORT)
    return sess


def _report_logo(actor: AuthSession) -> BytesIO | None:
    logo, source, _ = get_logo(actor)
    if not logo.report:
        return None
    stream = BytesIO()
    render_logo(source, logo, 320).save(stream, "PNG")
    stream.seek(0)
    return stream


def default_export_path(report: ReportResult, ext: str) -> Path:
    title = report.title.replace(" ", "-").lower()
    name = f"{title}_{report.start:%Y%m%d}_{report.end:%Y%m%d}.{ext}"
    return get_export_dir() / name


# --------------------------------------------------------------------------- #
# PDF
# --------------------------------------------------------------------------- #

def export_pdf(sess: AuthSession | None, report: ReportResult,
               path: Path | None = None) -> Path:
    """Ekspor laporan ke PDF. Mengembalikan path file."""
    actor = _require(sess)

    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import mm
        from reportlab.platypus import (
            Image,
            Paragraph,
            SimpleDocTemplate,
            Spacer,
            Table,
            TableStyle,
        )
    except ImportError as exc:  # pragma: no cover
        raise AppError("Library PDF (reportlab) belum terpasang.") from exc

    if path is None:
        path = default_export_path(report, "pdf")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    try:
        doc = SimpleDocTemplate(
            str(path),
            pagesize=landscape(A4),
            leftMargin=15 * mm, rightMargin=15 * mm,
            topMargin=15 * mm, bottomMargin=15 * mm,
            title=report.title,
            author="Sistem Informasi Keuangan Kas Desa",
        )

        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "Judul", parent=styles["Title"], fontSize=15, spaceAfter=2,
            textColor=colors.HexColor("#14532D"),
        )
        sub_style = ParagraphStyle(
            "Sub", parent=styles["Normal"], fontSize=10,
            alignment=1, textColor=colors.HexColor("#334155"),
        )
        body_style = ParagraphStyle(
            "Body", parent=styles["Normal"], fontSize=9,
        )
        cell_styles = {
            column["key"]: ParagraphStyle(
                f"TableCell{index}",
                parent=body_style,
                fontSize=8,
                leading=10,
                alignment={"left": 0, "center": 1, "right": 2}.get(
                    column.get("align"), 0
                ),
                wordWrap="CJK",
                splitLongWords=1,
            )
            for index, column in enumerate(report.columns)
        }
        small_style = ParagraphStyle(
            "Small", parent=styles["Normal"], fontSize=8,
            textColor=colors.HexColor("#64748B"),
        )

        story = []

        # Header identitas desa
        v = report.village
        village_lines = [v["village_name"] or "(Nama desa belum diatur)"]
        addr_parts = [v["address"], v["subdistrict"], v["regency"], v["province"]]
        addr = ", ".join(p for p in addr_parts if p)
        if addr:
            village_lines.append(addr)

        logo = _report_logo(actor)
        cells = [
            Paragraph("<br/>".join(map(escape, village_lines)), body_style),
            Paragraph(f"<b>{escape(report.title)}</b><br/>"
                      f"Periode: {report.start:%d/%m/%Y} – "
                      f"{report.end:%d/%m/%Y}<br/>"
                      f"Dicetak: {report.generated_at:%d/%m/%Y %H:%M}", sub_style),
        ]
        widths = [130 * mm, 130 * mm]
        if logo:
            cells.insert(0, Image(logo, width=15 * mm, height=15 * mm, mask="auto"))
            widths[:1] = [20 * mm, 110 * mm]
        header = Table([cells], colWidths=widths)
        header.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LINEBELOW", (0, 0), (-1, -1), 1, colors.HexColor("#14532D")),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        story.append(header)
        story.append(Spacer(1, 6 * mm))

        # Tabel data
        col_keys = [c["key"] for c in report.columns]
        col_titles = [c["title"] for c in report.columns]

        def cell_value(row: dict, key: str):
            val = row.get(key, "")
            if key in ("amount", "income", "expense", "net", "running"):
                return format_rupiah(int(val or 0))
            if key == "date" and isinstance(val, dt.date):
                return f"{val:%d/%m/%Y}"
            if key == "count":
                return str(val)
            return str(val)

        data = [col_titles]
        for row in report.rows:
            data.append([
                Paragraph(
                    escape(cell_value(row, key)).replace("\n", "<br/>"),
                    cell_styles[key],
                )
                for key in col_keys
            ])

        # Footer total
        if report.totals:
            total_cells = []
            for c in report.columns:
                key = c["key"]
                if key in report.totals:
                    total_cells.append(
                        format_rupiah(int(report.totals[key] or 0))
                    )
                elif key in ("income", "expense", "net", "amount", "running",
                             "count") and key in report.totals:
                    total_cells.append(str(report.totals[key]))
                else:
                    total_cells.append("")
            # Gabungkan label total di kolom pertama
            label = {
                "income": "TOTAL PEMASUKAN", "expense": "TOTAL PENGELUARAN",
                "category": "TOTAL", "monthly": "TOTAL", "yearly": "TOTAL",
                "balance": "RINGKASAN",
            }.get(report.report_type, "TOTAL")
            total_cells[0] = label
            if any(total_cells[1:], ):
                data.append(total_cells)

        avail_width = 267 * mm
        col_widths = [avail_width / len(report.columns)] * len(report.columns)

        table = Table(data, colWidths=col_widths, repeatRows=1)
        style_cmds = [
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#14532D")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1),
             [colors.white, colors.HexColor("#F8FAFC")]),
        ]
        # Rata kanan untuk kolom nominal
        for idx, c in enumerate(report.columns):
            if c.get("align") == "right":
                style_cmds.append(("ALIGN", (idx, 1), (idx, -1), "RIGHT"))
            elif c.get("align") == "center":
                style_cmds.append(("ALIGN", (idx, 1), (idx, -1), "CENTER"))
        if len(data) > 1:
            style_cmds += [
                ("BACKGROUND", (0, -1), (-1, -1),
                 colors.HexColor("#DCFCE7")),
                ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
            ]
        table.setStyle(TableStyle(style_cmds))
        story.append(table)

        # Ringkasan saldo (untuk laporan rincian & saldo)
        if report.period:
            story.append(Spacer(1, 5 * mm))
            summary_data = [
                ["Saldo Awal Periode",
                 format_rupiah(report.period.get("opening_balance", 0))],
                ["Saldo Akhir Periode",
                 format_rupiah(report.period.get("closing_balance", 0))],
            ]
            st = Table(summary_data, colWidths=[60 * mm, 50 * mm])
            st.setStyle(TableStyle([
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("LINEBELOW", (0, 0), (-1, -2), 0.3,
                 colors.HexColor("#E2E8F0")),
            ]))
            story.append(st)

        # Area tanda tangan (pengesahan manual — BUKAN tanda tangan digital)
        story.append(Spacer(1, 14 * mm))
        sign = Table(
            [[Paragraph(
                f"Dicetak oleh: {actor.full_name} ({actor.username})<br/>"
                f"{format_date_id(report.generated_at.date())}", small_style),
               Paragraph(
                   "Mengetahui,<br/><br/><br/><br/>"
                   "________________________<br/>"
                   "Kepala Desa / Pengesah", sub_style)]],
            colWidths=[130 * mm, 100 * mm],
        )
        sign.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ALIGN", (1, 0), (1, 0), "CENTER"),
        ]))
        story.append(sign)

        doc.build(story)
    except OSError as exc:
        logger.error("Gagal menulis PDF: %s", exc)
        raise DatabaseError(
            "Gagal menulis file PDF. Periksa lokasi dan izin folder."
        ) from exc

    # Audit
    from database.connection import session_scope
    from services import audit_service

    with session_scope() as db:
        audit_service.log_action(
            db,
            user_id=actor.user_id,
            action="EXPORT_PDF",
            description=f"Ekspor PDF '{report.title}' → {path.name}",
            entity_type="Report",
            entity_id=None,
        )

    logger.info("Ekspor PDF: %s oleh %s", path, actor.username)
    return path


# --------------------------------------------------------------------------- #
# Excel
# --------------------------------------------------------------------------- #

def export_excel(sess: AuthSession | None, report: ReportResult,
                 path: Path | None = None) -> Path:
    """Ekspor laporan ke Excel (.xlsx). Mengembalikan path file."""
    actor = _require(sess)

    try:
        from openpyxl import Workbook
        from openpyxl.drawing.image import Image
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
        from openpyxl.utils import get_column_letter
    except ImportError as exc:  # pragma: no cover
        raise AppError("Library Excel (openpyxl) belum terpasang.") from exc

    if path is None:
        path = default_export_path(report, "xlsx")
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    try:
        wb = Workbook()
        ws = wb.active
        ws.title = report.title[:31]

        # Warna & style
        header_fill = PatternFill("solid", fgColor="14532D")
        header_font = Font(color="FFFFFF", bold=True, size=11)
        title_font = Font(bold=True, size=14, color="14532D")
        bold_font = Font(bold=True, size=11)
        thin = Side(style="thin", color="E2E8F0")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        rp_format = '"Rp" #,##0'

        # Judul & identitas
        logo = _report_logo(actor)
        start = 1
        if logo:
            emblem = Image(logo)
            emblem.width = emblem.height = 52
            ws.add_image(emblem, "A1")
            start = 2
        name = ws.cell(1, start, report.village.get("village_name") or "(Nama desa)")
        name.font = title_font
        addr = ", ".join(p for p in [
            report.village.get("address"),
            report.village.get("subdistrict"),
            report.village.get("regency"),
            report.village.get("province"),
        ] if p)
        if addr:
            ws.cell(2, start, addr)
        ws["A3"] = report.title
        ws["A3"].font = bold_font
        ws["A4"] = f"Periode: {report.start:%d/%m/%Y} – {report.end:%d/%m/%Y}"
        ws["A5"] = f"Dicetak: {report.generated_at:%d/%m/%Y %H:%M}"

        header_row = 7
        col_keys = [c["key"] for c in report.columns]
        col_titles = [c["title"] for c in report.columns]

        for idx, title in enumerate(col_titles, start=1):
            cell = ws.cell(row=header_row, column=idx, value=title)
            cell.fill = header_fill
            cell.font = header_font
            cell.border = border
            cell.alignment = Alignment(
                horizontal="center", vertical="center", wrap_text=True
            )

        MONEY_KEYS = {"amount", "income", "expense", "net", "running"}
        DATE_KEYS = {"date"}

        r = header_row
        for row in report.rows:
            r += 1
            for idx, key in enumerate(col_keys, start=1):
                val = row.get(key, "")
                if key in MONEY_KEYS:
                    cell = ws.cell(row=r, column=idx, value=int(val or 0))
                    cell.number_format = rp_format
                    cell.alignment = Alignment(horizontal="right")
                elif key in DATE_KEYS and isinstance(val, dt.date):
                    # Tanggal sebagai tipe tanggal Excel (bukan teks)
                    cell = ws.cell(row=r, column=idx, value=val)
                    cell.number_format = "DD/MM/YYYY"
                    cell.alignment = Alignment(horizontal="center")
                elif key == "count":
                    cell = ws.cell(row=r, column=idx, value=int(val or 0))
                    cell.alignment = Alignment(horizontal="center")
                else:
                    cell = ws.cell(row=r, column=idx, value=str(val))
                    cell.alignment = Alignment(vertical="top", wrap_text=True)
                cell.border = border

        # Baris total
        if report.totals:
            r += 1
            ws.cell(row=r, column=1, value="TOTAL").font = bold_font
            for idx, key in enumerate(col_keys, start=1):
                cell = ws.cell(row=r, column=idx)
                cell.border = border
                cell.fill = PatternFill("solid", fgColor="DCFCE7")
                if key in report.totals and key in MONEY_KEYS:
                    cell.value = int(report.totals[key] or 0)
                    cell.number_format = rp_format
                    cell.alignment = Alignment(horizontal="right")
                    cell.font = bold_font
                elif key == "count" and key in report.totals:
                    cell.value = int(report.totals[key] or 0)
                    cell.alignment = Alignment(horizontal="center")
                    cell.font = bold_font

        # Ringkasan saldo
        if report.period:
            r += 2
            ws.cell(row=r, column=1, value="RINGKASAN SALDO").font = bold_font
            r += 1
            for label, key in (
                ("Saldo Awal Periode", "opening_balance"),
                ("Saldo Akhir Periode", "closing_balance"),
            ):
                ws.cell(row=r, column=1, value=label)
                c = ws.cell(row=r, column=2,
                            value=int(report.period.get(key, 0)))
                c.number_format = rp_format
                r += 1

        # Lebar kolom wajar
        for idx, title in enumerate(col_titles, start=1):
            letter = get_column_letter(idx)
            key = col_keys[idx - 1]
            if key in MONEY_KEYS:
                width = 18
            elif key in DATE_KEYS:
                width = 13
            elif key in ("description", "source", "category", "item",
                         "month", "receipt"):
                width = 26
            else:
                width = max(len(str(title)) + 4, 14)
            ws.column_dimensions[letter].width = width

        # Sisakan ruang gambar hanya ketika aktif, termasuk pada laporan dua kolom.
        available = sum(ws.column_dimensions[get_column_letter(i)].width
                        for i in range(start, len(col_keys) + 1))
        for row in (1, 2):
            ws.merge_cells(start_row=row, start_column=start,
                           end_row=row, end_column=len(col_keys))
            cell = ws.cell(row, start)
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            line_height = 23 if row == 1 else 16
            chars = max(1, int(available * (0.6 if row == 1 else 0.8)))
            lines = 1 + len(str(cell.value or "")) // chars
            ws.row_dimensions[row].height = min(409, max(21 if logo else 16, lines * line_height))

        ws.freeze_panes = ws.cell(row=header_row + 1, column=1)
        wb.save(path)
    except OSError as exc:
        logger.error("Gagal menulis Excel: %s", exc)
        raise DatabaseError(
            "Gagal menulis file Excel. Periksa lokasi dan izin folder."
        ) from exc

    from database.connection import session_scope
    from services import audit_service

    with session_scope() as db:
        audit_service.log_action(
            db,
            user_id=actor.user_id,
            action="EXPORT_EXCEL",
            description=f"Ekspor Excel '{report.title}' → {path.name}",
            entity_type="Report",
            entity_id=None,
        )

    logger.info("Ekspor Excel: %s oleh %s", path, actor.username)
    return path
