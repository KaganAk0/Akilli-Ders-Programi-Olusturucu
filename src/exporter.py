from __future__ import annotations

import os
from typing import List
from PySide6.QtCore import QMarginsF, QRectF, QSizeF
from PySide6.QtGui import QImage, QPageLayout, QPageSize, QPainter, QPdfWriter
import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from .models import ClassSchedule, SchoolConfig
from .renderer import ScheduleRenderer, page_aspect_ratio


def export_to_pdf(cfg: SchoolConfig, classes: List[ClassSchedule], out_path: str) -> None:
    """Seçilen sınıfları A4 PDF olarak dışa aktarır (her sınıf 1 sayfa, tam yuvarlanmış marginlerle)."""
    if not classes:
        return
    cfg.normalize_margins()
    w_mm, h_mm = page_aspect_ratio(cfg.style_id)

    writer = QPdfWriter(out_path)
    writer.setResolution(300)
    page_size = QPageSize(QSizeF(w_mm, h_mm), QPageSize.Millimeter)
    orientation = QPageLayout.Landscape if cfg.style_id == 2 else QPageLayout.Portrait
    layout = QPageLayout(page_size, orientation, QMarginsF(0, 0, 0, 0))
    writer.setPageLayout(layout)

    painter = QPainter(writer)
    renderer = ScheduleRenderer()
    for idx, cls in enumerate(classes):
        if idx > 0:
            writer.newPage()
        rect = QRectF(0, 0, writer.width(), writer.height())
        renderer.render(painter, rect, cfg, cls)
    painter.end()


def export_to_image(cfg: SchoolConfig, cls: ClassSchedule, out_path: str, dpi: int = 220) -> None:
    """Tek bir sınıfın ders programını yüksek çözünürlüklü PNG veya JPG olarak kaydeder."""
    cfg.normalize_margins()
    w_mm, h_mm = page_aspect_ratio(cfg.style_id)
    px_w = int(round(w_mm / 25.4 * dpi))
    px_h = int(round(h_mm / 25.4 * dpi))

    img = QImage(px_w, px_h, QImage.Format_RGB32)
    img.fill(0xFFFFFF)

    painter = QPainter(img)
    renderer = ScheduleRenderer()
    renderer.render(painter, QRectF(0, 0, px_w, px_h), cfg, cls)
    painter.end()

    fmt = "JPG" if out_path.lower().endswith((".jpg", ".jpeg")) else "PNG"
    img.save(out_path, fmt, 95)


def export_all_images(cfg: SchoolConfig, classes: List[ClassSchedule], folder: str, ext: str = "png") -> List[str]:
    os.makedirs(folder, exist_ok=True)
    paths: List[str] = []
    for cls in classes:
        safe_name = cls.class_name.replace("/", "-").replace("\\", "-").strip() or "sinif"
        p = os.path.join(folder, f"{safe_name}.{ext}")
        export_to_image(cfg, cls, p)
        paths.append(p)
    return paths


def export_to_excel(cfg: SchoolConfig, classes: List[ClassSchedule], out_path: str) -> None:
    """Sınıfları Excel (.xlsx) çalışma kitabına (her sınıf ayrı sekme) aktarır."""
    wb = openpyxl.Workbook()
    # İlk varsayılan sayfayı kullan veya sil
    first = True
    thin = Side(border_style="thin", color="333333")
    border_all = Border(left=thin, right=thin, top=thin, bottom=thin)
    header_fill = PatternFill("solid", fgColor="1E3A5F")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    bold_font = Font(name="Calibri", size=11, bold=True)
    norm_font = Font(name="Calibri", size=10)
    center = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left = Alignment(horizontal="left", vertical="center", wrap_text=True)

    for cls in classes:
        title = (cls.class_name.replace("/", "-") or "Sinif")[:31]
        if first:
            ws = wb.active
            ws.title = title
            first = False
        else:
            ws = wb.create_sheet(title=title)

        num_periods = len(cfg.time_slots)
        last_col = max(7, num_periods + 1)

        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=last_col)
        ws.cell(1, 1, f"{cfg.tc_text} {cfg.district_text} - {cfg.school_name}").font = bold_font
        ws.cell(1, 1).alignment = center

        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=last_col)
        ws.cell(2, 1, f"Sınıf: {cls.class_name}  |  Toplam Saat: {cls.total_hours()}  |  Sınıf Öğretmeni: {cls.homeroom_teacher}").font = norm_font
        ws.cell(2, 1).alignment = center

        # Tablo başlık
        r_hdr = 4
        c0 = ws.cell(r_hdr, 1, "Ders\\Gün / Saat")
        c0.font = header_font
        c0.fill = header_fill
        c0.alignment = center
        c0.border = border_all

        for p_idx, ts in enumerate(cfg.time_slots):
            c = ws.cell(r_hdr, p_idx + 2, f"({ts.index})\n{ts.start}-{ts.end}")
            c.font = header_font
            c.fill = header_fill
            c.alignment = center
            c.border = border_all

        cls.ensure_grid(len(cfg.days), num_periods)
        for d_idx, d_name in enumerate(cfg.days):
            r_cur = r_hdr + 1 + d_idx
            ws.row_dimensions[r_cur].height = 34
            cd = ws.cell(r_cur, 1, d_name)
            cd.font = bold_font
            cd.alignment = center
            cd.border = border_all
            for p_idx in range(num_periods):
                cell = cls.grid[d_idx][p_idx]
                txt = f"{cell.subject_code}\n{cell.teacher_abbr}".strip() if not cell.is_empty() else ""
                cc = ws.cell(r_cur, p_idx + 2, txt)
                cc.font = norm_font
                cc.alignment = center
                cc.border = border_all

        # Alt yönerge
        r_foot = r_hdr + len(cfg.days) + 2
        ws.cell(r_foot, 1, f"Oluşturulma Tarihi: {cfg.creation_date}").font = norm_font
        ws.cell(r_foot, max(2, last_col - 1), f"{cfg.principal_name} ({cfg.principal_title})").font = bold_font

        # Alt öğretmen/ders tablosu
        r_tbl = r_foot + 2
        sub_headers = ["S.No", "Ders", "Dersin Adı", "Hs", "Yer", "Dersin Öğretmeni", "Veli Gör. Yeri"]
        for ci, sh in enumerate(sub_headers, start=1):
            c = ws.cell(r_tbl, ci, sh)
            c.font = header_font
            c.fill = header_fill
            c.alignment = center
            c.border = border_all

        for idx_a, a in enumerate(cls.assignments, start=1):
            rr = r_tbl + idx_a
            vals = [idx_a, a.subject_code, a.subject_name, a.weekly_hours, a.room, a.teacher_name, a.meeting_place]
            for ci, val in enumerate(vals, start=1):
                c = ws.cell(rr, ci, val)
                c.font = norm_font
                c.alignment = center if ci in (1, 4) else left
                c.border = border_all

        # Sütun genişlikleri
        ws.column_dimensions["A"].width = 16
        for col_idx in range(2, last_col + 1):
            col_ltr = openpyxl.utils.get_column_letter(col_idx)
            ws.column_dimensions[col_ltr].width = 16
        ws.column_dimensions["C"].width = 34
        ws.column_dimensions["F"].width = 28

    wb.save(out_path)
