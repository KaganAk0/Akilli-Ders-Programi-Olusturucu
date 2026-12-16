from __future__ import annotations

from dataclasses import dataclass
from typing import Any, List, Optional, Tuple
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPen, QBrush

from .models import ClassSchedule, DAYS_SHORT, SchoolConfig


@dataclass
class HitBox:
    rect: QRectF
    kind: str
    payload: Any = None


def _fit_font(painter: QPainter, text: str, max_w: float, max_h: float, base_pt: float, bold: bool = False, family: str = "DejaVu Sans") -> QFont:
    """Metnin kutudan taşmaması için puntoyu otomatik küçültür."""
    pt = base_pt
    while pt >= 5.5:
        f = QFont(family, pointSize=int(round(pt)))
        f.setPointSizeF(pt)
        f.setBold(bold)
        fm = QFontMetricsF(f)
        rect = fm.boundingRect(QRectF(0, 0, max_w, max_h * 2), Qt.TextWordWrap, text)
        if rect.width() <= max_w + 1.0 and rect.height() <= max_h + 1.0:
            return f
        pt -= 0.5
    f = QFont(family)
    f.setPointSizeF(5.5)
    f.setBold(bold)
    return f


def _single_line_fit_font(text: str, max_w: float, base_pt: float, bold: bool = False, family: str = "DejaVu Sans") -> QFont:
    pt = base_pt
    while pt >= 5.5:
        f = QFont(family)
        f.setPointSizeF(pt)
        f.setBold(bold)
        fm = QFontMetricsF(f)
        if fm.horizontalAdvance(text) <= max_w:
            return f
        pt -= 0.5
    f = QFont(family)
    f.setPointSizeF(5.5)
    f.setBold(bold)
    return f


def page_aspect_ratio(style_id: int) -> Tuple[float, float]:
    """A4 boyutlarını mm cinsinden (genişlik, yükseklik) döndürür."""
    if style_id == 2:
        return (297.0, 210.0)  # A4 Yatay
    return (210.0, 297.0)      # A4 Dikey


class ScheduleRenderer:
    """Tekli/Çoklu önizleme, PDF ve PNG/JPG çıktısı için ortak vektörel çizim motoru."""

    def render(
        self,
        painter: QPainter,
        page_rect: QRectF,
        cfg: SchoolConfig,
        cls: ClassSchedule,
        selected_kind: Optional[str] = None,
        selected_payload: Any = None,
    ) -> List[HitBox]:
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)

        # Arka plan beyaz kağıt
        painter.fillRect(page_rect, QColor("#FFFFFF"))

        w_mm, h_mm = page_aspect_ratio(cfg.style_id)
        px_per_mm_x = page_rect.width() / w_mm
        px_per_mm_y = page_rect.height() / h_mm

        cfg.normalize_margins()
        m_left = round(cfg.margin_left_mm) * px_per_mm_x
        m_right = round(cfg.margin_right_mm) * px_per_mm_x
        m_top = round(cfg.margin_top_mm) * px_per_mm_y
        m_bot = round(cfg.margin_bottom_mm) * px_per_mm_y

        content = QRectF(
            page_rect.left() + m_left,
            page_rect.top() + m_top,
            page_rect.width() - m_left - m_right,
            page_rect.height() - m_top - m_bot,
        )

        # Ölçek faktörü (A4 dikey 210mm referansına göre font boyutları)
        scale = min(px_per_mm_x, px_per_mm_y) / 3.5

        if cfg.style_id == 2:
            hitboxes = self._render_style2_asc(painter, content, scale, cfg, cls)
        elif cfg.style_id == 3:
            hitboxes = self._render_style3_modern(painter, content, scale, cfg, cls)
        else:
            hitboxes = self._render_style1_meb(painter, content, scale, cfg, cls)

        # Seçili öğe vurgusu (sadece GUI önizlemesinde)
        if selected_kind is not None:
            for hb in hitboxes:
                if hb.kind == selected_kind and hb.payload == selected_payload:
                    pen = QPen(QColor("#2563EB"), max(1.5, 1.8 * scale))
                    pen.setStyle(Qt.DashLine)
                    painter.setPen(pen)
                    painter.setBrush(QColor(37, 99, 235, 28))
                    painter.drawRect(hb.rect)
                    break

        painter.restore()
        return hitboxes

    # ------------------------------------------------------------------
    # STİL 1: MEB KLASİK (1. Şekil.jpg birebir)
    # ------------------------------------------------------------------
    def _render_style1_meb(
        self,
        painter: QPainter,
        area: QRectF,
        scale: float,
        cfg: SchoolConfig,
        cls: ClassSchedule,
    ) -> List[HitBox]:
        hits: List[HitBox] = []
        num_days = len(cfg.days)
        num_periods = len(cfg.time_slots)
        cls.ensure_grid(num_days, num_periods)

        y = area.top()
        line_h = 15.0 * scale

        # Üst başlıklar: T.C. / Kaymakamlık / Okul
        painter.setPen(QColor("#111111"))
        f_head = QFont("DejaVu Sans")
        f_head.setPointSizeF(9.5 * scale)
        f_head.setBold(False)
        painter.setFont(f_head)

        r_tc = QRectF(area.left(), y, area.width(), line_h)
        painter.drawText(r_tc, Qt.AlignCenter, cfg.tc_text)
        hits.append(HitBox(r_tc, "header_tc"))
        y += line_h

        r_dist = QRectF(area.left(), y, area.width(), line_h)
        painter.drawText(r_dist, Qt.AlignCenter, cfg.district_text)
        hits.append(HitBox(r_dist, "header_district"))
        y += line_h

        f_school = QFont("DejaVu Sans")
        f_school.setPointSizeF(9.5 * scale)
        f_school.setBold(True)
        painter.setFont(f_school)
        r_sch = QRectF(area.left(), y, area.width(), line_h)
        painter.drawText(r_sch, Qt.AlignCenter, cfg.school_name)
        hits.append(HitBox(r_sch, "header_school"))
        y += line_h + 6 * scale

        # Sınıf / Toplam Ders Saati / Sınıf Öğretmeni satırı
        f_info = QFont("DejaVu Sans")
        f_info.setPointSizeF(8.5 * scale)
        painter.setFont(f_info)
        info_h = 16.0 * scale
        r_cls = QRectF(area.left(), y, area.width() * 0.28, info_h)
        painter.drawText(r_cls, Qt.AlignLeft | Qt.AlignVCenter, f"Sınıf : {cls.class_name}")
        hits.append(HitBox(r_cls, "class_name"))

        r_tot = QRectF(area.left() + area.width() * 0.30, y, area.width() * 0.32, info_h)
        painter.drawText(r_tot, Qt.AlignCenter | Qt.AlignVCenter, f"Toplam Ders Saati: {cls.total_hours()}")

        r_hr = QRectF(area.left() + area.width() * 0.62, y, area.width() * 0.38, info_h)
        painter.drawText(r_hr, Qt.AlignRight | Qt.AlignVCenter, f"Sınıf Öğretmeni : {cls.homeroom_teacher}")
        hits.append(HitBox(r_hr, "homeroom_teacher"))
        y += info_h + 2 * scale

        # Ana Ders Programı Tablosu
        grid_h = area.height() * 0.40
        day_col_w = area.width() * 0.13
        period_col_w = (area.width() - day_col_w) / max(1, num_periods)
        time_row_h = grid_h * 0.20
        day_row_h = (grid_h - time_row_h) / max(1, num_days)

        pen_grid = QPen(QColor("#222222"), max(0.8, 0.9 * scale))
        painter.setPen(pen_grid)
        painter.setBrush(Qt.NoBrush)

        # Sol üst Ders\Gün + Saat hücresi
        r_corner = QRectF(area.left(), y, day_col_w, time_row_h)
        painter.drawRect(r_corner)
        f_small = QFont("DejaVu Sans")
        f_small.setPointSizeF(7.5 * scale)
        painter.setFont(f_small)
        painter.drawText(
            QRectF(r_corner.left() + 3 * scale, r_corner.top() + 2 * scale, r_corner.width() - 6 * scale, r_corner.height() * 0.45),
            Qt.AlignLeft | Qt.AlignTop,
            "Ders\\Gün",
        )
        painter.drawText(
            QRectF(r_corner.left() + 3 * scale, r_corner.top() + r_corner.height() * 0.45, r_corner.width() - 6 * scale, r_corner.height() * 0.50),
            Qt.AlignLeft | Qt.AlignVCenter,
            "Saat",
        )

        # Ders saatleri başlığı
        for p_idx, ts in enumerate(cfg.time_slots):
            px = area.left() + day_col_w + p_idx * period_col_w
            r_ts = QRectF(px, y, period_col_w, time_row_h)
            painter.drawRect(r_ts)
            ts_txt = f"({ts.index})\n{ts.start}\n{ts.end}"
            f_ts = _fit_font(painter, ts_txt, r_ts.width() - 4 * scale, r_ts.height() - 2 * scale, 8.0 * scale)
            painter.setFont(f_ts)
            painter.drawText(r_ts, Qt.AlignCenter, ts_txt)
            hits.append(HitBox(r_ts, "time_slot", p_idx))

        # Gün satırları
        for d_idx, d_name in enumerate(cfg.days):
            ry = y + time_row_h + d_idx * day_row_h
            r_day = QRectF(area.left(), ry, day_col_w, day_row_h)
            painter.drawRect(r_day)
            f_day = _single_line_fit_font(d_name, r_day.width() - 6 * scale, 8.5 * scale)
            painter.setFont(f_day)
            painter.drawText(
                QRectF(r_day.left() + 4 * scale, r_day.top(), r_day.width() - 6 * scale, r_day.height()),
                Qt.AlignLeft | Qt.AlignVCenter,
                d_name,
            )

            for p_idx in range(num_periods):
                px = area.left() + day_col_w + p_idx * period_col_w
                r_cell = QRectF(px, ry, period_col_w, day_row_h)
                painter.drawRect(r_cell)
                cell = cls.grid[d_idx][p_idx]
                if not cell.is_empty():
                    cell_txt = f"{cell.subject_code}\n{cell.teacher_abbr}".strip()
                    f_cell = _fit_font(painter, cell_txt, r_cell.width() - 4 * scale, r_cell.height() - 4 * scale, 8.2 * scale)
                    painter.setFont(f_cell)
                    painter.drawText(r_cell, Qt.AlignCenter, cell_txt)
                hits.append(HitBox(r_cell, "cell", (d_idx, p_idx)))

        y += grid_h + 4 * scale

        # Alt yönerge ve Okul Müdürü
        footer_h = 26 * scale
        f_foot = QFont("DejaVu Sans")
        f_foot.setPointSizeF(7.8 * scale)
        painter.setFont(f_foot)
        r_date = QRectF(area.left(), y, area.width() * 0.65, footer_h * 0.55)
        painter.drawText(
            r_date,
            Qt.AlignLeft | Qt.AlignVCenter,
            f"Yukarıdaki dersler {cfg.creation_date} tarihinde verilmiştir. Bilgilerinizi rica ederim.",
        )
        hits.append(HitBox(r_date, "footer_date"))

        r_prin = QRectF(area.left() + area.width() * 0.66, y, area.width() * 0.34, footer_h)
        painter.drawText(r_prin, Qt.AlignCenter, f"{cfg.principal_name}\n{cfg.principal_title}")
        hits.append(HitBox(r_prin, "footer_principal"))
        y += footer_h + 4 * scale

        # Dinamik Alt Öğretmen/Ders Tablosu
        avail_h = max(40.0 * scale, area.bottom() - y)
        rows = cls.assignments
        num_rows = max(1, len(rows))
        hdr_h = min(22.0 * scale, avail_h * 0.14)
        row_h = min(17.0 * scale, (avail_h - hdr_h) / num_rows)

        col_ratios = [0.055, 0.085, 0.31, 0.05, 0.08, 0.31, 0.11]
        headers = ["S.No", "Ders", "Dersin Adı", "Hs", "Yer", "Dersin Öğretmeni", "Veli Gör.\nYeri"]
        col_widths = [area.width() * r for r in col_ratios]

        x_cur = area.left()
        for idx_c, h_txt in enumerate(headers):
            r_h = QRectF(x_cur, y, col_widths[idx_c], hdr_h)
            painter.drawRect(r_h)
            f_th = _fit_font(painter, h_txt, r_h.width() - 4 * scale, r_h.height() - 2 * scale, 8.0 * scale, bold=False)
            painter.setFont(f_th)
            painter.drawText(r_h, Qt.AlignCenter, h_txt)
            x_cur += col_widths[idx_c]

        y += hdr_h
        for r_idx, a in enumerate(rows):
            vals = [
                str(r_idx + 1),
                a.subject_code,
                a.subject_name,
                str(a.weekly_hours),
                a.room,
                a.teacher_name,
                a.meeting_place,
            ]
            x_cur = area.left()
            row_rect = QRectF(area.left(), y, area.width(), row_h)
            for idx_c, val in enumerate(vals):
                r_c = QRectF(x_cur, y, col_widths[idx_c], row_h)
                painter.drawRect(r_c)
                if val:
                    align = Qt.AlignRight | Qt.AlignVCenter if idx_c == 0 else (Qt.AlignCenter if idx_c == 3 else Qt.AlignLeft | Qt.AlignVCenter)
                    pad = 3 * scale
                    r_txt = QRectF(r_c.left() + pad, r_c.top() + 1, r_c.width() - 2 * pad, r_c.height() - 2)
                    f_td = _fit_font(painter, val, r_txt.width(), r_txt.height(), 7.0 * scale)
                    painter.setFont(f_td)
                    painter.drawText(r_txt, align | Qt.TextWordWrap, val)
                x_cur += col_widths[idx_c]
            hits.append(HitBox(row_rect, "assignment_row", r_idx))
            y += row_h

        return hits

    # ------------------------------------------------------------------
    # STİL 2: aSc TARZI (2. Şekil.jpg - reklamsız, taşmasız, blok birleşimli)
    # ------------------------------------------------------------------
    def _render_style2_asc(
        self,
        painter: QPainter,
        area: QRectF,
        scale: float,
        cfg: SchoolConfig,
        cls: ClassSchedule,
    ) -> List[HitBox]:
        hits: List[HitBox] = []
        num_days = len(cfg.days)
        num_periods = len(cfg.time_slots)
        cls.ensure_grid(num_days, num_periods)

        y = area.top()
        painter.setPen(QColor("#111111"))

        # Üst-sol okul adı, orta büyük sınıf adı
        top_h = 34 * scale
        f_sub = QFont("DejaVu Sans")
        f_sub.setPointSizeF(8.0 * scale)
        painter.setFont(f_sub)
        r_sch = QRectF(area.left(), y + top_h * 0.45, area.width() * 0.45, top_h * 0.50)
        painter.drawText(r_sch, Qt.AlignLeft | Qt.AlignBottom, f"{cfg.city_district_line} / {cfg.school_name}")
        hits.append(HitBox(r_sch, "header_school"))

        f_big_cls = QFont("DejaVu Sans")
        f_big_cls.setPointSizeF(22.0 * scale)
        f_big_cls.setBold(False)
        painter.setFont(f_big_cls)
        r_cls = QRectF(area.left(), y, area.width(), top_h)
        painter.drawText(r_cls, Qt.AlignCenter, cls.class_name)
        hits.append(HitBox(r_cls, "class_name"))
        y += top_h + 3 * scale

        footer_h = 16 * scale
        grid_h = area.bottom() - y - footer_h - 4 * scale
        day_col_w = area.width() * 0.085
        period_col_w = (area.width() - day_col_w) / max(1, num_periods)
        hdr_h = grid_h * 0.13
        row_h = (grid_h - hdr_h) / max(1, num_days)

        pen = QPen(QColor("#1F2937"), max(1.0, 1.0 * scale))
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)

        # Sol üst boş köşe
        painter.drawRect(QRectF(area.left(), y, day_col_w, hdr_h))

        # Sütun başlıkları: Üstte 1.Ders, altta 09:00 - 09:40 (kesinlikle çakışmaz)
        for p_idx, ts in enumerate(cfg.time_slots):
            px = area.left() + day_col_w + p_idx * period_col_w
            r_ts = QRectF(px, y, period_col_w, hdr_h)
            painter.drawRect(r_ts)

            r_top_lbl = QRectF(px + 2 * scale, y + 2 * scale, period_col_w - 4 * scale, hdr_h * 0.48)
            f1 = _single_line_fit_font(f"{ts.index}.Ders", r_top_lbl.width(), 10.5 * scale)
            painter.setFont(f1)
            painter.drawText(r_top_lbl, Qt.AlignCenter, f"{ts.index}.Ders")

            r_bot_lbl = QRectF(px + 2 * scale, y + hdr_h * 0.48, period_col_w - 4 * scale, hdr_h * 0.46)
            time_str = f"{ts.start} - {ts.end}"
            f2 = _single_line_fit_font(time_str, r_bot_lbl.width(), 7.8 * scale)
            painter.setFont(f2)
            painter.drawText(r_bot_lbl, Qt.AlignCenter, time_str)
            hits.append(HitBox(r_ts, "time_slot", p_idx))

        # Gün satırları ve birleştirilmiş blok hücreler
        for d_idx in range(num_days):
            ry = y + hdr_h + d_idx * row_h
            d_short = DAYS_SHORT[d_idx] if d_idx < len(DAYS_SHORT) else cfg.days[d_idx][:2]
            r_day = QRectF(area.left(), ry, day_col_w, row_h)
            painter.drawRect(r_day)
            f_d = QFont("DejaVu Sans")
            f_d.setPointSizeF(17.0 * scale)
            painter.setFont(f_d)
            painter.drawText(r_day, Qt.AlignCenter, d_short)

            p_idx = 0
            while p_idx < num_periods:
                cell = cls.grid[d_idx][p_idx]
                span = 1
                if not cell.is_empty():
                    while (
                        p_idx + span < num_periods
                        and cls.grid[d_idx][p_idx + span].subject_code == cell.subject_code
                        and cls.grid[d_idx][p_idx + span].teacher_abbr == cell.teacher_abbr
                    ):
                        span += 1

                px = area.left() + day_col_w + p_idx * period_col_w
                r_merged = QRectF(px, ry, period_col_w * span, row_h)
                painter.drawRect(r_merged)

                if not cell.is_empty():
                    f_sub_c = _single_line_fit_font(cell.subject_code, r_merged.width() - 8 * scale, 14.0 * scale)
                    painter.setFont(f_sub_c)
                    painter.drawText(
                        QRectF(r_merged.left(), r_merged.top(), r_merged.width(), r_merged.height() * 0.80),
                        Qt.AlignCenter,
                        cell.subject_code,
                    )
                    if cell.teacher_abbr:
                        f_tc = _single_line_fit_font(cell.teacher_abbr, r_merged.width() - 10 * scale, 7.5 * scale)
                        painter.setFont(f_tc)
                        painter.drawText(
                            QRectF(r_merged.left() + 4 * scale, r_merged.top() + r_merged.height() * 0.65, r_merged.width() - 8 * scale, r_merged.height() * 0.30),
                            Qt.AlignRight | Qt.AlignBottom,
                            cell.teacher_abbr,
                        )
                # Her alt hücreye tıklama kutusu ekle ki Tekli modda tekil saat de düzenlenebilsin
                for off in range(span):
                    r_sub_hit = QRectF(px + off * period_col_w, ry, period_col_w, row_h)
                    hits.append(HitBox(r_sub_hit, "cell", (d_idx, p_idx + off)))

                p_idx += span

        # Sol alt tarih (aSc reklamı yok!)
        y_foot = y + grid_h + 4 * scale
        f_ft = QFont("DejaVu Sans")
        f_ft.setPointSizeF(8.0 * scale)
        painter.setFont(f_ft)
        r_date = QRectF(area.left(), y_foot, area.width() * 0.50, footer_h)
        painter.drawText(r_date, Qt.AlignLeft | Qt.AlignVCenter, f"Ders Planı Oluşturuldu: {cfg.creation_date}")
        hits.append(HitBox(r_date, "footer_date"))

        return hits

    # ------------------------------------------------------------------
    # STİL 3: MODERN RADİUSLU (Taşmayan, yuvarlatılmış kartlar, modern palet)
    # ------------------------------------------------------------------
    def _render_style3_modern(
        self,
        painter: QPainter,
        area: QRectF,
        scale: float,
        cfg: SchoolConfig,
        cls: ClassSchedule,
    ) -> List[HitBox]:
        hits: List[HitBox] = []
        num_days = len(cfg.days)
        num_periods = len(cfg.time_slots)
        cls.ensure_grid(num_days, num_periods)

        y = area.top()
        rad = 7.0 * scale

        # Modern üst banner kartı
        banner_h = 46.0 * scale
        r_banner = QRectF(area.left(), y, area.width(), banner_h)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#1E3A5F"))
        painter.drawRoundedRect(r_banner, rad, rad)

        painter.setPen(QColor("#CBD5E1"))
        f_b1 = QFont("DejaVu Sans")
        f_b1.setPointSizeF(7.5 * scale)
        painter.setFont(f_b1)
        r_tc = QRectF(area.left() + 10 * scale, y + 4 * scale, area.width() * 0.60, 12 * scale)
        painter.drawText(r_tc, Qt.AlignLeft | Qt.AlignVCenter, f"{cfg.tc_text} • {cfg.district_text}")
        hits.append(HitBox(r_tc, "header_district"))

        painter.setPen(QColor("#FFFFFF"))
        f_b2 = _single_line_fit_font(cfg.school_name, area.width() * 0.68, 11.0 * scale, bold=True)
        painter.setFont(f_b2)
        r_sch = QRectF(area.left() + 10 * scale, y + 17 * scale, area.width() * 0.68, 16 * scale)
        painter.drawText(r_sch, Qt.AlignLeft | Qt.AlignVCenter, cfg.school_name)
        hits.append(HitBox(r_sch, "header_school"))

        f_b3 = QFont("DejaVu Sans")
        f_b3.setPointSizeF(7.8 * scale)
        painter.setFont(f_b3)
        painter.setPen(QColor("#E2E8F0"))
        r_hr = QRectF(area.left() + 10 * scale, y + 32 * scale, area.width() * 0.68, 12 * scale)
        painter.drawText(r_hr, Qt.AlignLeft | Qt.AlignVCenter, f"Sınıf Öğretmeni: {cls.homeroom_teacher}  •  Toplam: {cls.total_hours()} Saat")
        hits.append(HitBox(r_hr, "homeroom_teacher"))

        # Sağda sınıf rozeti
        r_badge = QRectF(area.right() - 78 * scale, y + 7 * scale, 68 * scale, banner_h - 14 * scale)
        painter.setBrush(QColor("#3B82F6"))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(r_badge, rad * 0.8, rad * 0.8)
        painter.setPen(QColor("#FFFFFF"))
        f_cls = _single_line_fit_font(cls.class_name, r_badge.width() - 6 * scale, 14.0 * scale, bold=True)
        painter.setFont(f_cls)
        painter.drawText(r_badge, Qt.AlignCenter, cls.class_name)
        hits.append(HitBox(r_badge, "class_name"))

        y += banner_h + 7 * scale

        # Ana Grid (yuvarlatılmış hücreler + boşluklu kart düzeni)
        grid_h = area.height() * 0.42
        gap = 2.5 * scale
        day_col_w = area.width() * 0.13
        period_col_w = (area.width() - day_col_w - gap * num_periods) / max(1, num_periods)
        hdr_h = grid_h * 0.18
        row_h = (grid_h - hdr_h - gap * num_days) / max(1, num_days)

        # Sol üst köşe
        r_c = QRectF(area.left(), y, day_col_w, hdr_h)
        painter.setBrush(QColor("#E2E8F0"))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(r_c, 4 * scale, 4 * scale)
        painter.setPen(QColor("#334155"))
        f_ch = QFont("DejaVu Sans")
        f_ch.setPointSizeF(7.5 * scale)
        f_ch.setBold(True)
        painter.setFont(f_ch)
        painter.drawText(r_c, Qt.AlignCenter, "Gün / Saat")

        # Saat başlıkları
        for p_idx, ts in enumerate(cfg.time_slots):
            px = area.left() + day_col_w + gap + p_idx * (period_col_w + gap)
            r_ts = QRectF(px, y, period_col_w, hdr_h)
            painter.setBrush(QColor("#EFF6FF"))
            painter.setPen(QPen(QColor("#BFDBFE"), 0.8 * scale))
            painter.drawRoundedRect(r_ts, 4 * scale, 4 * scale)
            painter.setPen(QColor("#1E40AF"))
            ts_txt = f"{ts.index}. Ders\n{ts.start}-{ts.end}"
            f_ts = _fit_font(painter, ts_txt, r_ts.width() - 4 * scale, r_ts.height() - 2 * scale, 7.2 * scale, bold=True)
            painter.setFont(f_ts)
            painter.drawText(r_ts, Qt.AlignCenter, ts_txt)
            hits.append(HitBox(r_ts, "time_slot", p_idx))

        subjects_map = cfg.subjects_map()
        cat_colors = {
            "ana": ("#FFFFFF", "#CBD5E1", "#0F172A"),
            "secmeli": ("#F0FDF4", "#BBF7D0", "#166534"),
            "sanat_spor": ("#FFFBEB", "#FDE68A", "#92400E"),
            "rehberlik": ("#F5F3FF", "#DDD6FE", "#5B21B6"),
        }

        for d_idx, d_name in enumerate(cfg.days):
            ry = y + hdr_h + gap + d_idx * (row_h + gap)
            r_day = QRectF(area.left(), ry, day_col_w, row_h)
            painter.setBrush(QColor("#F1F5F9"))
            painter.setPen(QPen(QColor("#CBD5E1"), 0.8 * scale))
            painter.drawRoundedRect(r_day, 4 * scale, 4 * scale)
            painter.setPen(QColor("#1E293B"))
            f_d = _single_line_fit_font(d_name, r_day.width() - 6 * scale, 8.2 * scale, bold=True)
            painter.setFont(f_d)
            painter.drawText(r_day, Qt.AlignCenter, d_name)

            for p_idx in range(num_periods):
                px = area.left() + day_col_w + gap + p_idx * (period_col_w + gap)
                r_cell = QRectF(px, ry, period_col_w, row_h)
                cell = cls.grid[d_idx][p_idx]
                subj = subjects_map.get(cell.subject_code.strip())
                cat = subj.category if subj else "ana"
                bg, border, fg = cat_colors.get(cat, ("#FFFFFF", "#CBD5E1", "#0F172A"))
                if cell.is_empty():
                    bg, border = "#F8FAFC", "#E2E8F0"

                painter.setBrush(QColor(bg))
                painter.setPen(QPen(QColor(border), 0.8 * scale))
                painter.drawRoundedRect(r_cell, 4.5 * scale, 4.5 * scale)

                if not cell.is_empty():
                    painter.setPen(QColor(fg))
                    f_sc = _single_line_fit_font(cell.subject_code, r_cell.width() - 6 * scale, 8.5 * scale, bold=True)
                    painter.setFont(f_sc)
                    painter.drawText(
                        QRectF(r_cell.left() + 2 * scale, r_cell.top() + 2 * scale, r_cell.width() - 4 * scale, r_cell.height() * 0.55),
                        Qt.AlignCenter,
                        cell.subject_code,
                    )
                    if cell.teacher_abbr:
                        painter.setPen(QColor("#475569"))
                        f_ta = _single_line_fit_font(cell.teacher_abbr, r_cell.width() - 6 * scale, 6.8 * scale)
                        painter.setFont(f_ta)
                        painter.drawText(
                            QRectF(r_cell.left() + 2 * scale, r_cell.top() + r_cell.height() * 0.52, r_cell.width() - 4 * scale, r_cell.height() * 0.44),
                            Qt.AlignCenter,
                            cell.teacher_abbr,
                        )
                hits.append(HitBox(r_cell, "cell", (d_idx, p_idx)))

        y += grid_h + 6 * scale

        # Alt tarih & müdür satırı
        foot_h = 22 * scale
        painter.setPen(QColor("#475569"))
        f_ft = QFont("DejaVu Sans")
        f_ft.setPointSizeF(7.5 * scale)
        painter.setFont(f_ft)
        r_date = QRectF(area.left(), y, area.width() * 0.65, foot_h)
        painter.drawText(r_date, Qt.AlignLeft | Qt.AlignVCenter, f"Düzenlenme Tarihi: {cfg.creation_date}")
        hits.append(HitBox(r_date, "footer_date"))

        painter.setPen(QColor("#0F172A"))
        r_prin = QRectF(area.left() + area.width() * 0.66, y, area.width() * 0.34, foot_h)
        painter.drawText(r_prin, Qt.AlignRight | Qt.AlignVCenter, f"{cfg.principal_name} • {cfg.principal_title}")
        hits.append(HitBox(r_prin, "footer_principal"))
        y += foot_h + 5 * scale

        # Modern yuvarlatılmış alt özet tablo
        avail_h = max(36.0 * scale, area.bottom() - y)
        rows = cls.assignments
        num_rows = max(1, len(rows))
        th_h = min(19.0 * scale, avail_h * 0.14)
        tr_h = min(15.5 * scale, (avail_h - th_h) / num_rows)

        col_ratios = [0.055, 0.085, 0.31, 0.05, 0.08, 0.31, 0.11]
        headers = ["No", "Kod", "Dersin Adı", "Saat", "Yer", "Öğretmen", "Veli Gör."]
        col_widths = [area.width() * r for r in col_ratios]

        r_th_bg = QRectF(area.left(), y, area.width(), th_h)
        painter.setBrush(QColor("#1E3A5F"))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(r_th_bg, 4 * scale, 4 * scale)

        painter.setPen(QColor("#FFFFFF"))
        x_cur = area.left()
        for idx_c, h_txt in enumerate(headers):
            r_h = QRectF(x_cur, y, col_widths[idx_c], th_h)
            f_th = _single_line_fit_font(h_txt, r_h.width() - 4 * scale, 7.2 * scale, bold=True)
            painter.setFont(f_th)
            painter.drawText(r_h, Qt.AlignCenter, h_txt)
            x_cur += col_widths[idx_c]

        y += th_h + 1.5 * scale
        for r_idx, a in enumerate(rows):
            row_rect = QRectF(area.left(), y, area.width(), tr_h)
            bg_c = QColor("#F8FAFC") if r_idx % 2 == 0 else QColor("#FFFFFF")
            painter.setBrush(bg_c)
            painter.setPen(QPen(QColor("#E2E8F0"), 0.5 * scale))
            painter.drawRoundedRect(row_rect, 3 * scale, 3 * scale)

            vals = [
                str(r_idx + 1),
                a.subject_code,
                a.subject_name,
                str(a.weekly_hours),
                a.room,
                a.teacher_name,
                a.meeting_place,
            ]
            painter.setPen(QColor("#1E293B"))
            x_cur = area.left()
            for idx_c, val in enumerate(vals):
                r_c = QRectF(x_cur + 3 * scale, y + 1, col_widths[idx_c] - 6 * scale, tr_h - 2)
                if val:
                    align = Qt.AlignCenter if idx_c in (0, 3) else Qt.AlignLeft | Qt.AlignVCenter
                    f_td = _single_line_fit_font(val, r_c.width(), 6.8 * scale)
                    painter.setFont(f_td)
                    painter.drawText(r_c, align, val)
                x_cur += col_widths[idx_c]
            hits.append(HitBox(row_rect, "assignment_row", r_idx))
            y += tr_h + 1.0 * scale

        return hits
