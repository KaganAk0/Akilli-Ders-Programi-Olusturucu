from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import date
from typing import Dict, List, Optional, Tuple
import json


DAYS_FULL = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma"]
DAYS_SHORT = ["Pa", "Sa", "Ça", "Pe", "Cu"]


def make_teacher_abbr(full_name: str) -> str:
    """'FATMA ŞAHİN' -> 'F.ŞHN', 'AYŞE DEMİRCİ' -> 'A.DMR' gibi kısaltma üretir."""
    parts = [p.strip() for p in full_name.strip().split() if p.strip()]
    if not parts:
        return ""
    if len(parts) == 1:
        return parts[0][:4].upper()
    first_initial = parts[0][0].upper()
    surname = parts[1] if len(parts) >= 2 else parts[-1]
    consonants = [ch for ch in surname.upper() if ch not in "AEIİOÖUÜ"]
    if len(consonants) >= 3:
        code = "".join(consonants[:3])
    else:
        code = surname[:3].upper()
    return f"{first_initial}.{code}"


def default_subjects(level: str = "Ortaokul (5-8)") -> List["Subject"]:
    """MEB müfredatına uygun varsayılan dersler (İlkokul, Ortaokul 5-8, Lise)."""
    lvl = level.strip().lower()
    if "ilkokul" in lvl:
        return [
            Subject("TRKÇ", "TÜRKÇE", score=8, category="ana", preferred_block=2),
            Subject("MAT", "MATEMATİK", score=9, category="ana", preferred_block=2),
            Subject("HYTB", "HAYAT BİLGİSİ", score=6, category="ana", preferred_block=2),
            Subject("FEN", "FEN BİLİMLERİ", score=7, category="ana", preferred_block=2),
            Subject("SOSY", "SOSYAL BİLGİLER", score=6, category="ana", preferred_block=2),
            Subject("İNG", "İNGİLİZCE", score=6, category="ana", preferred_block=2),
            Subject("DİN", "DİN KÜLTÜRÜ VE AHLAK BİLGİSİ", score=4, category="ana", preferred_block=2),
            Subject("GRS", "GÖRSEL SANATLAR", score=2, category="sanat_spor", preferred_block=1),
            Subject("MÜZ", "MÜZİK", score=2, category="sanat_spor", preferred_block=1),
            Subject("OYUN", "OYUN VE FİZİKİ ETKİNLİKLER", score=2, category="sanat_spor", preferred_block=2),
            Subject("TRAF", "TRAFİK GÜVENLİĞİ", score=3, category="ana", preferred_block=1),
            Subject("İNSN", "İNSAN HAKLARI, YURTTAŞLIK VE DEMOKRASİ", score=4, category="ana", preferred_block=2),
            Subject("SRBT", "SERBEST ETKİNLİKLER", score=1, category="secmeli", preferred_block=1),
        ]
    if "lise" in lvl:
        return [
            Subject("TDED", "TÜRK DİLİ VE EDEBİYATI", score=8, category="ana", preferred_block=2),
            Subject("MAT", "MATEMATİK", score=10, category="ana", preferred_block=2),
            Subject("FİZ", "FİZİK", score=9, category="ana", preferred_block=2),
            Subject("KİM", "KİMYA", score=9, category="ana", preferred_block=2),
            Subject("BİY", "BİYOLOJİ", score=8, category="ana", preferred_block=2),
            Subject("TAR", "TARİH", score=6, category="ana", preferred_block=2),
            Subject("COĞ", "COĞRAFYA", score=6, category="ana", preferred_block=2),
            Subject("FEL", "FELSEFE", score=6, category="ana", preferred_block=2),
            Subject("İNG", "BİRİNCİ YABANCI DİL (İNGİLİZCE)", score=7, category="ana", preferred_block=2),
            Subject("ALM", "İKİNCİ YABANCI DİL", score=5, category="ana", preferred_block=2),
            Subject("DİN", "DİN KÜLTÜRÜ VE AHLAK BİLGİSİ", score=4, category="ana", preferred_block=2),
            Subject("BED", "BEDEN EĞİTİMİ VE SPOR", score=2, category="sanat_spor", preferred_block=2),
            Subject("GRS", "GÖRSEL SANATLAR / MÜZİK", score=2, category="sanat_spor", preferred_block=2),
            Subject("SAĞL", "SAĞLIK BİLGİSİ VE TRAFİK KÜLTÜRÜ", score=4, category="ana", preferred_block=1),
            Subject("REHB", "REHBERLİK VE YÖNLENDİRME", score=1, category="rehberlik", preferred_block=1),
            Subject("SEÇM", "SEÇMELİ DERS", score=4, category="secmeli", preferred_block=2),
        ]
    # Varsayılan: MEB Ortaokul (5, 6, 7 ve 8. Sınıflar)
    return [
        Subject("TRKÇ", "TÜRKÇE", score=8, category="ana", preferred_block=2),
        Subject("MAT", "MATEMATİK", score=9, category="ana", preferred_block=2),
        Subject("FEN", "FEN BİLİMLERİ", score=8, category="ana", preferred_block=2),
        Subject("SOSY", "SOSYAL BİLGİLER", score=6, category="ana", preferred_block=2),
        Subject("İNKL", "T.C. İNKILAP TARİHİ VE ATATÜRKÇÜLÜK", score=6, category="ana", preferred_block=2),
        Subject("İNG", "YABANCI DİL (İNGİLİZCE)", score=7, category="ana", preferred_block=2),
        Subject("DİN", "DİN KÜLTÜRÜ VE AHLAK BİLGİSİ", score=4, category="ana", preferred_block=2),
        Subject("BED", "BEDEN EĞİTİMİ VE SPOR", score=2, category="sanat_spor", preferred_block=2),
        Subject("GRS", "GÖRSEL SANATLAR", score=2, category="sanat_spor", preferred_block=1),
        Subject("MÜZ", "MÜZİK", score=2, category="sanat_spor", preferred_block=1),
        Subject("BİL", "BİLİŞİM TEKNOLOJİLERİ VE YAZILIM", score=4, category="ana", preferred_block=2),
        Subject("TEKN", "TEKNOLOJİ VE TASARIM", score=3, category="sanat_spor", preferred_block=2),
        Subject("REHB", "REHBERLİK VE YÖNLENDİRME", score=1, category="rehberlik", preferred_block=1),
        Subject("SMAT", "SEÇMELİ MATEMATİK VE BİLİM UYGULAMALARI", score=6, category="secmeli", preferred_block=2, linked_subject="MAT"),
        Subject("SÇEV", "SEÇMELİ ÇEVRE EĞİTİMİ VE İKLİM DEĞİŞİKLİĞİ", score=4, category="secmeli", preferred_block=2, linked_subject="FEN"),
        Subject("SOKM", "SEÇMELİ OKUMA VE YAZMA BECERİLERİ", score=5, category="secmeli", preferred_block=2, linked_subject="TRKÇ"),
        Subject("SKLT", "SEÇMELİ KÜLTÜR VE MEDENİYETİMİZE YÖN VERENLER", score=4, category="secmeli", preferred_block=2, linked_subject="SOSY"),
        Subject("SPOR", "SEÇMELİ SPOR VE FİZİKİ ETKİNLİKLER", score=2, category="secmeli", preferred_block=2, linked_subject="BED"),
        Subject("SROB", "SEÇMELİ ROBOTİK KODLAMA / YAPAY ZEKA", score=4, category="secmeli", preferred_block=2, linked_subject="BİL"),
        Subject("SKUR", "SEÇMELİ KUR'AN-I KERİM / TEMEL DİNİ BİLGİLER", score=4, category="secmeli", preferred_block=2, linked_subject="DİN"),
        Subject("SGÖR", "SEÇMELİ GÖRGÜ KURALLARI VE NEZAKET", score=3, category="secmeli", preferred_block=1),
    ]


def default_time_slots() -> List["TimeSlot"]:
    return [
        TimeSlot(1, "09:00", "09:40"),
        TimeSlot(2, "09:55", "10:35"),
        TimeSlot(3, "10:45", "11:25"),
        TimeSlot(4, "11:40", "12:20"),
        TimeSlot(5, "12:50", "13:30"),
        TimeSlot(6, "13:40", "14:20"),
        TimeSlot(7, "14:30", "15:10"),
    ]


@dataclass
class Subject:
    code: str
    name: str
    score: int = 5          # 1 (çok hafif) - 10 (çok yoğun) beceri/uğraş puanı
    category: str = "ana"   # ana, secmeli, sanat_spor, rehberlik
    preferred_block: int = 2
    linked_subject: str = ""  # Tamamlayıcı / bağlı ana ders kodu (ör. SÇEV -> FEN, SPOR -> BED)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Subject":
        return cls(
            code=d.get("code", ""),
            name=d.get("name", ""),
            score=int(d.get("score", 5)),
            category=d.get("category", "ana"),
            preferred_block=int(d.get("preferred_block", 2)),
            linked_subject=d.get("linked_subject", ""),
        )


@dataclass
class Teacher:
    name: str
    abbr: str = ""
    subjects: List[str] = field(default_factory=list)   # Ders kısaltmaları veya branş adları
    unavailable_days: List[str] = field(default_factory=list)  # Boş günler örn: ["Salı"]
    default_room: str = ""
    meeting_place: str = ""

    def __post_init__(self):
        if not self.abbr and self.name:
            self.abbr = make_teacher_abbr(self.name)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Teacher":
        return cls(
            name=d.get("name", ""),
            abbr=d.get("abbr", ""),
            subjects=list(d.get("subjects", [])),
            unavailable_days=list(d.get("unavailable_days", [])),
            default_room=d.get("default_room", ""),
            meeting_place=d.get("meeting_place", ""),
        )


@dataclass
class TimeSlot:
    index: int
    start: str
    end: str

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "TimeSlot":
        return cls(
            index=int(d.get("index", 1)),
            start=d.get("start", "09:00"),
            end=d.get("end", "09:40"),
        )


@dataclass
class LessonAssignment:
    """Bir sınıfa atanan ders-öğretmen-saat ilişkisi (Alt tablodaki bir satıra da karşılık gelir)."""
    subject_code: str
    subject_name: str
    weekly_hours: int
    teacher_name: str
    teacher_abbr: str = ""
    room: str = ""
    meeting_place: str = ""
    is_exception: bool = False  # True ise tüm kadrodan öğretmen seçilebilir

    def __post_init__(self):
        if not self.teacher_abbr and self.teacher_name:
            # Birden fazla öğretmen virgülle ayrılmışsa ilkini veya kısaltmaları birleştir
            if "," in self.teacher_name:
                parts = [make_teacher_abbr(p) for p in self.teacher_name.split(",") if p.strip()]
                self.teacher_abbr = parts[0] if parts else ""
            else:
                self.teacher_abbr = make_teacher_abbr(self.teacher_name)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "LessonAssignment":
        return cls(
            subject_code=d.get("subject_code", ""),
            subject_name=d.get("subject_name", ""),
            weekly_hours=int(d.get("weekly_hours", 0)),
            teacher_name=d.get("teacher_name", ""),
            teacher_abbr=d.get("teacher_abbr", ""),
            room=d.get("room", ""),
            meeting_place=d.get("meeting_place", ""),
            is_exception=bool(d.get("is_exception", False)),
        )


@dataclass
class ScheduleCell:
    subject_code: str = ""
    teacher_abbr: str = ""
    teacher_name: str = ""
    room: str = ""

    def is_empty(self) -> bool:
        return not self.subject_code.strip()

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "ScheduleCell":
        return cls(
            subject_code=d.get("subject_code", ""),
            teacher_abbr=d.get("teacher_abbr", ""),
            teacher_name=d.get("teacher_name", ""),
            room=d.get("room", ""),
        )


@dataclass
class ClassSchedule:
    class_name: str = "5/A"
    homeroom_teacher: str = ""
    # grid[day_idx][period_idx] -> ScheduleCell (5 gün x N ders)
    grid: List[List[ScheduleCell]] = field(default_factory=list)
    assignments: List[LessonAssignment] = field(default_factory=list)

    def ensure_grid(self, num_days: int = 5, num_periods: int = 7) -> None:
        while len(self.grid) < num_days:
            self.grid.append([])
        self.grid = self.grid[:num_days]
        for d in range(num_days):
            while len(self.grid[d]) < num_periods:
                self.grid[d].append(ScheduleCell())
            self.grid[d] = self.grid[d][:num_periods]

    def total_hours(self) -> int:
        if self.assignments:
            return sum(a.weekly_hours for a in self.assignments)
        return sum(1 for row in self.grid for cell in row if not cell.is_empty())

    def rebuild_assignments_from_grid(self, subjects_map: Dict[str, Subject], teachers_map: Dict[str, Teacher]) -> None:
        """Grid'deki derslerden alt tabloyu (S.No listesi) otomatik günceller."""
        counts: Dict[Tuple[str, str], int] = {}
        for row in self.grid:
            for cell in row:
                if cell.subject_code.strip():
                    key = (cell.subject_code.strip(), cell.teacher_abbr.strip())
                    counts[key] = counts.get(key, 0) + 1

        existing_meta: Dict[str, LessonAssignment] = {
            a.subject_code: a for a in self.assignments
        }
        new_assignments: List[LessonAssignment] = []
        for (scode, tabbr), hrs in sorted(counts.items(), key=lambda x: x[0][0]):
            subj = subjects_map.get(scode)
            sname = subj.name if subj else scode
            prev = existing_meta.get(scode)
            tname = prev.teacher_name if prev else ""
            if not tname and tabbr:
                for t in teachers_map.values():
                    if t.abbr == tabbr:
                        tname = t.name
                        break
            if not tname:
                tname = tabbr
            room = prev.room if prev else ""
            mplace = prev.meeting_place if prev else ""
            new_assignments.append(
                LessonAssignment(
                    subject_code=scode,
                    subject_name=sname,
                    weekly_hours=hrs,
                    teacher_name=tname,
                    teacher_abbr=tabbr or make_teacher_abbr(tname),
                    room=room,
                    meeting_place=mplace,
                )
            )
        self.assignments = new_assignments

    def to_dict(self) -> dict:
        return {
            "class_name": self.class_name,
            "homeroom_teacher": self.homeroom_teacher,
            "grid": [[c.to_dict() for c in row] for row in self.grid],
            "assignments": [a.to_dict() for a in self.assignments],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "ClassSchedule":
        cs = cls(
            class_name=d.get("class_name", "5/A"),
            homeroom_teacher=d.get("homeroom_teacher", ""),
            grid=[[ScheduleCell.from_dict(c) for c in row] for row in d.get("grid", [])],
            assignments=[LessonAssignment.from_dict(a) for a in d.get("assignments", [])],
        )
        return cs


@dataclass
class SchoolConfig:
    tc_text: str = "T.C."
    district_text: str = "ÖRNEK İLÇE KAYMAKAMLIĞI"
    school_name: str = "ÖRNEK CUMHURİYET ORTAOKULU"
    city_district_line: str = "ANKARA - MERKEZ"
    principal_name: str = "Ahmet YILMAZ"
    principal_title: str = "Okul Müdürü"
    education_level: str = "Ortaokul (5-8)"
    creation_date: str = field(default_factory=lambda: date.today().strftime("%d/%m/%Y"))
    style_id: int = 1  # 1: MEB Klasik, 2: aSc Reklamsız, 3: Modern Radiuslu
    avoid_pe_overlap: bool = True  # Beden/Spor derslerini farklı sınıflarda aynı saate getirmemeye çalış
    block_three_consecutive: bool = True  # Aynı dersin 3+ kez art arda gelmesini kesin olarak engelle
    # A4 kenar boşlukları (mm cinsinden tam sayıya yuvarlanmış)
    margin_top_mm: int = 10
    margin_bottom_mm: int = 10
    margin_left_mm: int = 10
    margin_right_mm: int = 10
    days: List[str] = field(default_factory=lambda: list(DAYS_FULL))
    time_slots: List[TimeSlot] = field(default_factory=default_time_slots)
    subjects: List[Subject] = field(default_factory=default_subjects)
    teachers: List[Teacher] = field(default_factory=list)
    classes: List[ClassSchedule] = field(default_factory=list)

    def normalize_margins(self) -> None:
        self.margin_top_mm = max(5, round(float(self.margin_top_mm)))
        self.margin_bottom_mm = max(5, round(float(self.margin_bottom_mm)))
        self.margin_left_mm = max(5, round(float(self.margin_left_mm)))
        self.margin_right_mm = max(5, round(float(self.margin_right_mm)))

    def subjects_map(self) -> Dict[str, Subject]:
        return {s.code: s for s in self.subjects}

    def teachers_map(self) -> Dict[str, Teacher]:
        return {t.name: t for t in self.teachers}

    def to_dict(self) -> dict:
        return {
            "tc_text": self.tc_text,
            "district_text": self.district_text,
            "school_name": self.school_name,
            "city_district_line": self.city_district_line,
            "principal_name": self.principal_name,
            "principal_title": self.principal_title,
            "education_level": self.education_level,
            "creation_date": self.creation_date,
            "style_id": self.style_id,
            "avoid_pe_overlap": self.avoid_pe_overlap,
            "block_three_consecutive": self.block_three_consecutive,
            "margin_top_mm": self.margin_top_mm,
            "margin_bottom_mm": self.margin_bottom_mm,
            "margin_left_mm": self.margin_left_mm,
            "margin_right_mm": self.margin_right_mm,
            "days": self.days,
            "time_slots": [ts.to_dict() for ts in self.time_slots],
            "subjects": [s.to_dict() for s in self.subjects],
            "teachers": [t.to_dict() for t in self.teachers],
            "classes": [c.to_dict() for c in self.classes],
        }

    @classmethod
    def from_dict(cls, d: dict) -> "SchoolConfig":
        cfg = cls(
            tc_text=d.get("tc_text", "T.C."),
            district_text=d.get("district_text", "ÖRNEK İLÇE KAYMAKAMLIĞI"),
            school_name=d.get("school_name", "ÖRNEK CUMHURİYET ORTAOKULU"),
            city_district_line=d.get("city_district_line", "ANKARA - MERKEZ"),
            principal_name=d.get("principal_name", "Ahmet YILMAZ"),
            principal_title=d.get("principal_title", "Okul Müdürü"),
            education_level=d.get("education_level", "Ortaokul (5-8)"),
            creation_date=d.get("creation_date", date.today().strftime("%d/%m/%Y")),
            style_id=int(d.get("style_id", 1)),
            avoid_pe_overlap=bool(d.get("avoid_pe_overlap", True)),
            block_three_consecutive=bool(d.get("block_three_consecutive", True)),
            margin_top_mm=int(round(float(d.get("margin_top_mm", 10)))),
            margin_bottom_mm=int(round(float(d.get("margin_bottom_mm", 10)))),
            margin_left_mm=int(round(float(d.get("margin_left_mm", 10)))),
            margin_right_mm=int(round(float(d.get("margin_right_mm", 10)))),
            days=list(d.get("days", DAYS_FULL)),
            time_slots=[TimeSlot.from_dict(ts) for ts in d.get("time_slots", [])] or default_time_slots(),
            subjects=[Subject.from_dict(s) for s in d.get("subjects", [])] or default_subjects(),
            teachers=[Teacher.from_dict(t) for t in d.get("teachers", [])],
            classes=[ClassSchedule.from_dict(c) for c in d.get("classes", [])],
        )
        cfg.normalize_margins()
        return cfg

    def save_json(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)

    @classmethod
    def load_json(cls, path: str) -> "SchoolConfig":
        with open(path, "r", encoding="utf-8") as f:
            return cls.from_dict(json.load(f))


def create_sample_config() -> SchoolConfig:
    """Uydurma örnek bir sınıf (5/A) ile başlangıç yapılandırması üretir."""
    cfg = SchoolConfig()
    sample_teachers = [
        Teacher("MEHMET KAYA", "M.KAY", ["TRKÇ", "SOKM"]),
        Teacher("AYŞE DEMİRCİ", "A.DMR", ["MAT", "SMAT"]),
        Teacher("FATMA ŞAHİN", "F.ŞHN", ["FEN", "SÇEV"]),
        Teacher("ALİ YILDIZ", "A.YLD", ["SOSY", "SKLT"]),
        Teacher("ZEYNEP ÖZTÜRK", "Z.ÖZT", ["İNG", "REHB"]),
        Teacher("HASAN ÇELİK", "H.ÇLK", ["DİN", "SKUR"]),
        Teacher("EMRE ARSLAN", "E.ARS", ["BED", "SPOR"]),
        Teacher("SELİN KURT", "S.KRT", ["GRS"]),
        Teacher("MURAT KOÇ", "M.KOÇ", ["MÜZ"]),
        Teacher("BURCU AYDIN", "B.AYD", ["BİL", "SROB"]),
    ]
    cfg.teachers = sample_teachers

    c5 = ClassSchedule(class_name="5/A", homeroom_teacher="MEHMET KAYA")
    c5.assignments = [
        LessonAssignment("TRKÇ", "TÜRKÇE", 6, "MEHMET KAYA", "M.KAY"),
        LessonAssignment("MAT", "MATEMATİK", 5, "AYŞE DEMİRCİ", "A.DMR"),
        LessonAssignment("FEN", "FEN BİLİMLERİ", 4, "FATMA ŞAHİN", "F.ŞHN"),
        LessonAssignment("SOSY", "SOSYAL BİLGİLER", 3, "ALİ YILDIZ", "A.YLD"),
        LessonAssignment("İNG", "YABANCI DİL (İNGİLİZCE)", 4, "ZEYNEP ÖZTÜRK", "Z.ÖZT"),
        LessonAssignment("DİN", "DİN KÜLTÜRÜ VE AHLAK BİLGİSİ", 2, "HASAN ÇELİK", "H.ÇLK"),
        LessonAssignment("BED", "BEDEN EĞİTİMİ VE SPOR", 2, "EMRE ARSLAN", "E.ARS"),
        LessonAssignment("GRS", "GÖRSEL SANATLAR", 1, "SELİN KURT", "S.KRT"),
        LessonAssignment("MÜZ", "MÜZİK", 1, "MURAT KOÇ", "M.KOÇ"),
        LessonAssignment("BİL", "BİLİŞİM TEKNOLOJİLERİ VE YAZILIM", 2, "BURCU AYDIN", "B.AYD"),
        LessonAssignment("REHB", "REHBERLİK VE YÖNLENDİRME", 1, "ZEYNEP ÖZTÜRK", "Z.ÖZT"),
        LessonAssignment("SÇEV", "SEÇMELİ ÇEVRE EĞİTİMİ VE İKLİM DEĞİŞİKLİĞİ", 2, "FATMA ŞAHİN", "F.ŞHN"),
        LessonAssignment("SPOR", "SEÇMELİ SPOR VE FİZİKİ ETKİNLİKLER", 2, "EMRE ARSLAN", "E.ARS"),
    ]
    c5.ensure_grid(5, 7)
    sample_grid = [
        [("TRKÇ", "M.KAY"), ("TRKÇ", "M.KAY"), ("MAT", "A.DMR"), ("MAT", "A.DMR"), ("BED", "E.ARS"), ("BED", "E.ARS"), ("GRS", "S.KRT")],
        [("FEN", "F.ŞHN"), ("FEN", "F.ŞHN"), ("İNG", "Z.ÖZT"), ("İNG", "Z.ÖZT"), ("SOSY", "A.YLD"), ("SOSY", "A.YLD"), ("MÜZ", "M.KOÇ")],
        [("MAT", "A.DMR"), ("MAT", "A.DMR"), ("TRKÇ", "M.KAY"), ("TRKÇ", "M.KAY"), ("BİL", "B.AYD"), ("BİL", "B.AYD"), ("REHB", "Z.ÖZT")],
        [("İNG", "Z.ÖZT"), ("İNG", "Z.ÖZT"), ("FEN", "F.ŞHN"), ("FEN", "F.ŞHN"), ("DİN", "H.ÇLK"), ("DİN", "H.ÇLK"), ("SOSY", "A.YLD")],
        [("TRKÇ", "M.KAY"), ("TRKÇ", "M.KAY"), ("SÇEV", "F.ŞHN"), ("SÇEV", "F.ŞHN"), ("MAT", "A.DMR"), ("SPOR", "E.ARS"), ("SPOR", "E.ARS")],
    ]
    for d_idx, row in enumerate(sample_grid):
        for p_idx, (sc, ta) in enumerate(row):
            c5.grid[d_idx][p_idx] = ScheduleCell(subject_code=sc, teacher_abbr=ta)
    cfg.classes = [c5]
    return cfg
