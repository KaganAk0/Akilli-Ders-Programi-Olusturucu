from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional
import requests
from bs4 import BeautifulSoup

from .models import Teacher, make_teacher_abbr


# Branş adını varsayılan ders kısaltmalarına eşleyen tablo
BRANCH_TO_SUBJECT_CODES: Dict[str, List[str]] = {
    "SINIF ÖĞRETMENLİĞİ": ["TRKÇ", "MAT", "HYTB", "FEN", "SOSY"],
    "SINIF ÖĞRETMENİ": ["TRKÇ", "MAT", "HYTB", "FEN", "SOSY"],
    "TÜRKÇE": ["TRKÇ", "SOKM"],
    "TÜRK DİLİ VE EDEBİYATI": ["TDED"],
    "MATEMATİK": ["MAT", "SMAT"],
    "FEN BİLİMLERİ": ["FEN", "SÇEV"],
    "FİZİK": ["FİZ"],
    "KİMYA": ["KİM"],
    "BİYOLOJİ": ["BİY"],
    "TARİH": ["TAR"],
    "COĞRAFYA": ["COĞ"],
    "FELSEFE": ["FEL"],
    "SOSYAL BİLGİLER": ["SOSY", "İNKL", "SKLT"],
    "İNGİLİZCE": ["İNG"],
    "ALMANCA": ["ALM"],
    "DİN KÜLTÜRÜ VE AHLAK BİLGİSİ": ["DİN", "SKUR"],
    "DİN KÜLTÜRÜ": ["DİN", "SKUR"],
    "BEDEN EĞİTİMİ": ["BED", "SPOR"],
    "BEDEN EĞİTİMİ VE SPOR": ["BED", "SPOR"],
    "GÖRSEL SANATLAR": ["GRS"],
    "MÜZİK": ["MÜZ"],
    "TEKNOLOJİ VE TASARIM": ["TEKN"],
    "BİLİŞİM TEKNOLOJİLERİ": ["BİL", "SROB"],
    "REHBERLİK": ["REHB"],
    "REHBER ÖĞRETMEN": ["REHB"],
}


def _tr_upper(text: str) -> str:
    return text.replace("i", "İ").replace("ı", "I").upper().strip()


def map_branch_to_codes(branch: str) -> List[str]:
    b_up = _tr_upper(branch)
    if b_up in BRANCH_TO_SUBJECT_CODES:
        return list(BRANCH_TO_SUBJECT_CODES[b_up])
    for key, codes in BRANCH_TO_SUBJECT_CODES.items():
        if key in b_up or b_up in key:
            return list(codes)
    # Bilinmeyen branş için ilk 4 harf
    cleaned = "".join(ch for ch in b_up if ch.isalpha())
    return [cleaned[:4]] if cleaned else []


@dataclass
class ScrapeResult:
    school_name: str
    city_district: str
    principal_name: str
    teachers: List[Teacher]
    raw_count: int


def fetch_meb_staff(url: str, timeout: int = 15) -> ScrapeResult:
    """
    MEB okul teşkilat sayfasından (ör. https://ornekokul.meb.k12.tr/tema/teskilat.php)
    okul adı, il/ilçe, okul müdürü ve öğretmen kadrosunu branşlarıyla birlikte çeker.
    """
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36"
    }
    resp = requests.get(url, headers=headers, timeout=timeout)
    resp.raise_for_status()

    # MEB sayfaları meta etikette iso-8859-9 yazsa bile içerik çoğunlukla UTF-8 olur.
    raw_bytes = resp.content
    try:
        html = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        html = raw_bytes.decode("iso-8859-9", errors="replace")

    soup = BeautifulSoup(html, "lxml")

    city_el = soup.select_one(".meb-baslik")
    school_el = soup.select_one(".okul-baslik")
    city_district = city_el.get_text(" ", strip=True) if city_el else ""
    school_name = school_el.get_text(" ", strip=True) if school_el else ""

    principal_name = ""
    teachers: List[Teacher] = []
    seen_names = set()

    # .teskilat .sitemap li a veya genel li a yapısını tara
    items = soup.select(".teskilat .sitemap li a")
    if not items:
        items = soup.select(".teskilat li a")

    for a in items:
        span = a.find("span")
        role = span.get_text(" ", strip=True) if span else (a.get("title") or "").strip()
        if span:
            span_text = span.get_text(" ", strip=True)
            full_text = a.get_text("\n", strip=True)
            lines = [ln.strip() for ln in full_text.splitlines() if ln.strip()]
            name = lines[0] if lines else ""
            if not role and len(lines) > 1:
                role = lines[1]
            if name == span_text and len(lines) > 1:
                name = lines[0]
        else:
            name = a.get_text(" ", strip=True)

        name = " ".join(name.split())
        role = " ".join(role.split())
        if not name:
            continue

        role_up = _tr_upper(role)
        if "MÜDÜRÜ" in role_up and "YARDIMCI" not in role_up:
            if not principal_name:
                principal_name = name
            continue

        # İdari personel / memur / hizmetli gibi ders dışı rolleri ayır, müdür yardımcılarını da opsiyonel tutabiliriz
        if any(skip in role_up for skip in ("MEMUR", "HİZMETLİ", "TEKNİSYEN")):
            continue

        if name.upper() in seen_names:
            continue
        seen_names.add(name.upper())

        codes = [] if "MÜDÜR YARDIMCISI" in role_up else map_branch_to_codes(role)
        teachers.append(
            Teacher(
                name=name,
                abbr=make_teacher_abbr(name),
                subjects=codes,
            )
        )

    return ScrapeResult(
        school_name=school_name,
        city_district=city_district,
        principal_name=principal_name,
        teachers=teachers,
        raw_count=len(items),
    )
