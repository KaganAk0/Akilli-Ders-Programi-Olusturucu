from __future__ import annotations

import re
from typing import List, Optional, Tuple
import numpy as np
from PIL import Image, ImageOps
import pytesseract

from .models import (
    ClassSchedule,
    DAYS_FULL,
    ScheduleCell,
    SchoolConfig,
    TimeSlot,
)


def _load_image(file_path: str) -> Image.Image:
    if file_path.lower().endswith(".pdf"):
        import fitz  # PyMuPDF
        doc = fitz.open(file_path)
        page = doc[0]
        pix = page.get_pixmap(dpi=240)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        doc.close()
        return img
    return Image.open(file_path).convert("RGB")


def _ocr_lang() -> str:
    try:
        langs = pytesseract.get_languages(config="")
        if "tur" in langs:
            return "tur"
    except Exception:
        pass
    return "eng"


def _find_line_positions(proj: np.ndarray, threshold_ratio: float = 0.45, min_gap: int = 18) -> List[int]:
    """Projeksiyon profilinden tablo çizgilerinin merkez piksel konumlarını bulur."""
    max_val = float(proj.max()) if proj.size else 0.0
    if max_val <= 0:
        return []
    mask = proj >= (max_val * threshold_ratio)
    positions: List[int] = []
    in_run = False
    start = 0
    for idx, val in enumerate(mask):
        if val and not in_run:
            in_run = True
            start = idx
        elif not val and in_run:
            in_run = False
            center = (start + idx - 1) // 2
            if not positions or (center - positions[-1]) >= min_gap:
                positions.append(center)
    if in_run:
        center = (start + len(mask) - 1) // 2
        if not positions or (center - positions[-1]) >= min_gap:
            positions.append(center)
    return positions


def _ocr_crop(img: Image.Image, box: Tuple[int, int, int, int], lang: str, psm: int = 6) -> str:
    x1, y1, x2, y2 = box
    if x2 - x1 < 8 or y2 - y1 < 8:
        return ""
    crop = img.crop((x1 + 2, y1 + 2, max(x1 + 3, x2 - 2), max(y1 + 3, y2 - 2)))
    gray = ImageOps.grayscale(crop)
    # Küçük hücreleri 2x büyütmek OCR doğruluğunu ciddi artırır
    w, h = gray.size
    gray = gray.resize((w * 2, h * 2), Image.Resampling.BICUBIC)
    txt = pytesseract.image_to_string(gray, lang=lang, config=f"--psm {psm}")
    return txt.strip()


def import_schedule_via_ocr(file_path: str) -> Tuple[SchoolConfig, ClassSchedule]:
    """
    Verilen ders programı görseli veya PDF'ini OCR + tablo çizgisi tespitiyle okuyup
    dijital SchoolConfig + ClassSchedule nesnesine dönüştürür.
    """
    img = _load_image(file_path)
    lang = _ocr_lang()

    gray = np.array(ImageOps.grayscale(img))
    # Koyu pikseller (tablo çizgileri ve yazılar)
    dark = (gray < 150).astype(np.uint8)
    h, w = dark.shape

    # Üst bölümdeki metinlerden okul/sınıf/öğretmen bilgisi çıkar
    header_text = _ocr_crop(img, (0, 0, w, int(h * 0.22)), lang, psm=6)
    cfg = SchoolConfig()
    cls = ClassSchedule()

    for line in header_text.splitlines():
        clean = line.strip()
        up = clean.upper()
        if "KAYMAKAM" in up:
            cfg.district_text = clean
        elif "OKULU" in up or "LİSESİ" in up or "ORTAOKUL" in up:
            cfg.school_name = clean
        m_cls = re.search(r"S[ıiİI]n[ıiİI]f\s*[:\-]?\s*([0-9]{1,2}\s*/\s*[A-ZÇĞİÖŞÜa-z])", clean)
        if m_cls:
            cls.class_name = m_cls.group(1).replace(" ", "").upper()
        elif re.match(r"^[0-9]{1,2}/[A-Z]$", clean):
            cls.class_name = clean
        m_hr = re.search(r"S[ıiİI]n[ıiİI]f\s*[ÖO]ğretmeni\s*[:\-]?\s*(.+)$", clean, re.IGNORECASE)
        if m_hr:
            cls.homeroom_teacher = m_hr.group(1).strip()

    # Ana ders programı tablosunu bul (genellikle üst %15 - %60 arası veya tam sayfa)
    # Yatay çizgileri tüm görüntüde tara
    h_proj = dark.sum(axis=1)
    h_lines = _find_line_positions(h_proj, threshold_ratio=0.45, min_gap=max(18, h // 45))

    # Ana tablo en az 6 yatay çizgiye sahip ardışık büyük aralıklı bloktur (Saat + 5 gün)
    # Her bir yatay aralıktaki dikey çizgileri tara
    best_grid_rows: List[Tuple[int, int]] = []
    if len(h_lines) >= 6:
        # Ardışık satır yüksekliklerine göre ana 6-7 satırlık tabloyu seç
        # MEB stilinde üst tablo genelde ilk 7-8 çizgi arasında (y < 0.55*h)
        upper_lines = [y for y in h_lines if y < int(h * 0.62)]
        if len(upper_lines) < 6:
            upper_lines = h_lines
        # En tutarlı 6 veya 7 aralık bul (Saat + 5 gün = 6 satır)
        if len(upper_lines) >= 7:
            # İlk satır başlık (Ders\Gün + Saat veya tek satır)
            for i in range(len(upper_lines) - 1):
                best_grid_rows.append((upper_lines[i], upper_lines[i + 1]))
        else:
            for i in range(len(upper_lines) - 1):
                best_grid_rows.append((upper_lines[i], upper_lines[i + 1]))

    # Eğer çizgi tespiti 6'dan az satır bulduysa fallback: görüntünün orta bandını eşit böl
    if len(best_grid_rows) < 5:
        top_y, bot_y = int(h * 0.16), int(h * 0.50)
        step = (bot_y - top_y) // 6
        best_grid_rows = [(top_y + i * step, top_y + (i + 1) * step) for i in range(6)]

    # Dikey çizgileri ana tablonun y aralığında tara
    y_min = best_grid_rows[0][0]
    y_max = best_grid_rows[-1][1]
    v_proj = dark[y_min:y_max, :].sum(axis=0)
    v_lines = _find_line_positions(v_proj, threshold_ratio=0.45, min_gap=max(25, w // 16))

    if len(v_lines) < 8:
        # Fallback: 8 sütun (Gün + 7 ders)
        left_x, right_x = int(w * 0.08), int(w * 0.94)
        step_x = (right_x - left_x) // 8
        v_lines = [left_x + i * step_x for i in range(9)]

    cols = [(v_lines[i], v_lines[i + 1]) for i in range(len(v_lines) - 1)]
    # İlk sütun gün isimleri, kalan sütunlar ders saatleri
    num_periods = max(1, len(cols) - 1)
    # 5 gün satırını belirle (genellikle son 5 satır günlerdir)
    day_rows = best_grid_rows[-5:] if len(best_grid_rows) >= 6 else best_grid_rows[:5]

    # Saat satırını okumaya çalış (varsa day_rows'dan hemen önceki satır)
    if len(best_grid_rows) >= 6:
        time_row = best_grid_rows[len(best_grid_rows) - 6]
        new_slots: List[TimeSlot] = []
        for p_idx in range(num_periods):
            txt = _ocr_crop(img, (cols[p_idx + 1][0], time_row[0], cols[p_idx + 1][1], time_row[1]), lang, psm=6)
            times = re.findall(r"\d{1,2}[:.]\d{2}", txt)
            if len(times) >= 2:
                new_slots.append(TimeSlot(p_idx + 1, times[0].replace(".", ":"), times[1].replace(".", ":")))
            else:
                default_s = cfg.time_slots[p_idx] if p_idx < len(cfg.time_slots) else TimeSlot(p_idx + 1, "09:00", "09:40")
                new_slots.append(TimeSlot(p_idx + 1, default_s.start, default_s.end))
        cfg.time_slots = new_slots

    cls.ensure_grid(len(DAYS_FULL), num_periods)

    for d_idx, (ry1, ry2) in enumerate(day_rows[:5]):
        for p_idx in range(num_periods):
            cx1, cx2 = cols[p_idx + 1]
            cell_txt = _ocr_crop(img, (cx1, ry1, cx2, ry2), lang, psm=6)
            lines = [ln.strip() for ln in cell_txt.splitlines() if ln.strip()]
            subj_code = lines[0] if lines else ""
            teacher_abbr = lines[1] if len(lines) > 1 else ""
            cls.grid[d_idx][p_idx] = ScheduleCell(
                subject_code=subj_code,
                teacher_abbr=teacher_abbr,
            )

    cls.rebuild_assignments_from_grid(cfg.subjects_map(), cfg.teachers_map())
    cfg.classes = [cls]
    return cfg, cls
