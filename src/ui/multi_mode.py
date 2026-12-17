from __future__ import annotations

from datetime import date
from typing import List, Optional
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ..models import (
    ClassSchedule,
    DAYS_FULL,
    LessonAssignment,
    SchoolConfig,
    Subject,
    Teacher,
    TimeSlot,
    make_teacher_abbr,
)
from ..scheduler import compute_pe_overlaps, compute_schedule_analytics, generate_smart_schedules
from ..scraper import fetch_meb_staff


class MultiModeWidget(QWidget):
    """
    Çoklu (Multi) Mod:
    - Okul bilgileri, müdür, tarih, marginler ve ders saatleri
    - Öğretmen kadrosu (MEB sitesinden URL ile otomatik çekme + boş gün tanımlama)
    - Dersler ve beceri/uğraş puanları
    - Sınıflar ve her sınıfa giren öğretmen/ders atamaları (sürükle/seç)
    - Akıllı algoritma ile tüm sınıflara dengeli ders dağıtımı ve günlük puan analizi
    """

    schedulesGenerated = Signal()

    def __init__(self, cfg: SchoolConfig, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.cfg = cfg
        self._loading = False
        self._copied_assignments: Optional[List[LessonAssignment]] = None
        self._build_ui()
        self.refresh_all()

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)

        self.tabs = QTabWidget()
        root.addWidget(self.tabs, 1)

        # 1. SEKME: Okul Bilgileri & Ders Saatleri
        self.tab_school = QWidget()
        self._build_school_tab()
        self.tabs.addTab(self.tab_school, "1. Okul & Saatler")

        # 2. SEKME: Öğretmen Kadrosu & Web Çekme
        self.tab_teachers = QWidget()
        self._build_teachers_tab()
        self.tabs.addTab(self.tab_teachers, "2. Öğretmen Kadrosu & Boş Günler")

        # 3. SEKME: Dersler & Zorluk/Uğraş Puanları
        self.tab_subjects = QWidget()
        self._build_subjects_tab()
        self.tabs.addTab(self.tab_subjects, "3. Dersler & Puanlar")

        # 4. SEKME: Sınıflar & Akıllı Dağıtım
        self.tab_classes = QWidget()
        self._build_classes_tab()
        self.tabs.addTab(self.tab_classes, "4. Sınıflar & Akıllı Dağıtım")

    def _build_school_tab(self) -> None:
        lay = QHBoxLayout(self.tab_school)

        grp_info = QGroupBox("Sabit ve Değiştirilebilir Belge Bilgileri")
        form = QFormLayout(grp_info)
        self.edt_tc = QLineEdit()
        self.edt_district = QLineEdit()
        self.edt_school = QLineEdit()
        self.edt_city = QLineEdit()
        self.edt_principal = QLineEdit()
        self.edt_principal_title = QLineEdit()
        self.edt_date = QLineEdit()
        btn_today = QPushButton("Bugünün Tarihini Koy")
        btn_today.clicked.connect(lambda: self.edt_date.setText(date.today().strftime("%d/%m/%Y")))

        for w in (self.edt_tc, self.edt_district, self.edt_school, self.edt_city, self.edt_principal, self.edt_principal_title, self.edt_date):
            w.editingFinished.connect(self._save_school_fields)

        form.addRow("Üst İbare:", self.edt_tc)
        form.addRow("Kaymakamlık:", self.edt_district)
        form.addRow("Okul Adı:", self.edt_school)
        form.addRow("İl / İlçe (Stil 2):", self.edt_city)
        form.addRow("Okul Müdürü:", self.edt_principal)
        form.addRow("Müdür Ünvanı:", self.edt_principal_title)
        h_dt = QHBoxLayout()
        h_dt.addWidget(self.edt_date)
        h_dt.addWidget(btn_today)
        form.addRow("Oluşturulma Tarihi:", h_dt)
        lay.addWidget(grp_info, 1)

        grp_slots = QGroupBox("Ders Saatleri")
        sl_lay = QVBoxLayout(grp_slots)
        self.tbl_slots = QTableWidget(0, 3)
        self.tbl_slots.setHorizontalHeaderLabels(["Ders No", "Başlangıç", "Bitiş"])
        self.tbl_slots.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl_slots.cellChanged.connect(self._on_slot_changed)
        sl_lay.addWidget(self.tbl_slots)

        h_sb = QHBoxLayout()
        btn_add_slot = QPushButton("+ Ders Saati Ekle")
        btn_add_slot.clicked.connect(self._add_slot)
        btn_del_slot = QPushButton("- Son Saati Sil")
        btn_del_slot.clicked.connect(self._del_slot)
        h_sb.addWidget(btn_add_slot)
        h_sb.addWidget(btn_del_slot)
        sl_lay.addLayout(h_sb)
        lay.addWidget(grp_slots, 1)

    def _build_teachers_tab(self) -> None:
        lay = QVBoxLayout(self.tab_teachers)

        # URL ile MEB'den kadro çekme çubuğu
        grp_url = QGroupBox("Okul Sitesinden Otomatik Kadro Çekme (MEB K12)")
        u_lay = QHBoxLayout(grp_url)
        self.edt_meb_url = QLineEdit("")
        self.edt_meb_url.setPlaceholderText("https://okuladi.meb.k12.tr/tema/teskilat.php")
        btn_fetch = QPushButton("Kadro ve Müdürü Çek")
        btn_fetch.clicked.connect(self._fetch_from_url)
        u_lay.addWidget(QLabel("Teşkilat URL:"))
        u_lay.addWidget(self.edt_meb_url, 1)
        u_lay.addWidget(btn_fetch)
        lay.addWidget(grp_url)

        # Öğretmen tablosu
        self.tbl_teachers = QTableWidget(0, 5)
        self.tbl_teachers.setHorizontalHeaderLabels([
            "Öğretmen Adı Soyadı",
            "Kısaltma",
            "Ders Kodları (virgülle)",
            "Boş Günler (ör. Salı)",
            "Varsayılan Yer",
        ])
        self.tbl_teachers.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl_teachers.cellChanged.connect(self._on_teacher_changed)
        lay.addWidget(self.tbl_teachers, 1)

        h_tb = QHBoxLayout()
        btn_add_t = QPushButton("+ Öğretmen Ekle")
        btn_add_t.clicked.connect(self._add_teacher)
        btn_bulk_t = QPushButton("Toplu Öğretmen Yapıştır")
        btn_bulk_t.clicked.connect(self._bulk_add_teachers)
        btn_del_t = QPushButton("- Seçili Öğretmeni Sil")
        btn_del_t.clicked.connect(self._del_teacher)
        h_tb.addWidget(btn_add_t)
        h_tb.addWidget(btn_bulk_t)
        h_tb.addWidget(btn_del_t)
        h_tb.addStretch()
        lay.addLayout(h_tb)

    def _build_subjects_tab(self) -> None:
        lay = QVBoxLayout(self.tab_subjects)
        lay.addWidget(QLabel(
            "Her dersin Beceri/Uğraş Puanı (1=Çok Hafif, 10=Çok Yoğun) algoritmanın günleri dengeli dağıtmasını sağlar."
        ))
        self.tbl_subjects = QTableWidget(0, 6)
        self.tbl_subjects.setHorizontalHeaderLabels([
            "Ders Kodu",
            "Dersin Tam Adı",
            "Uğraş Puanı (1-10)",
            "Kategori (ana/secmeli/sanat_spor/rehberlik)",
            "Blok Tercihi (1 veya 2)",
            "Bağlı Ana Ders (ör. FEN)",
        ])
        self.tbl_subjects.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl_subjects.cellChanged.connect(self._on_subject_changed)
        lay.addWidget(self.tbl_subjects, 1)

        h_sb = QHBoxLayout()
        h_sb.addWidget(QLabel("Hazır Müfredat Yükle:"))
        self.cmb_level = QComboBox()
        self.cmb_level.addItems(["Ortaokul (5-8)", "İlkokul (1-4)", "Lise (9-12)"])
        btn_load_lvl = QPushButton("Kademe Derslerini Yükle")
        btn_load_lvl.clicked.connect(self._load_level_subjects)
        btn_add_s = QPushButton("+ Ders Ekle")
        btn_add_s.clicked.connect(self._add_subject)
        btn_del_s = QPushButton("- Seçili Dersi Sil")
        btn_del_s.clicked.connect(self._del_subject)
        btn_autolink = QPushButton("Aynı Öğretmenli Seçmelileri Otomatik Bağla")
        btn_autolink.setToolTip("Aynı öğretmenin girdiği ana ders ve seçmeli dersleri birbirine bağlar (ardışık yığılmayı önler)")
        btn_autolink.clicked.connect(self._auto_link_electives)
        h_sb.addWidget(self.cmb_level)
        h_sb.addWidget(btn_load_lvl)
        h_sb.addWidget(btn_add_s)
        h_sb.addWidget(btn_del_s)
        h_sb.addWidget(btn_autolink)
        h_sb.addStretch()
        lay.addLayout(h_sb)

    def _build_classes_tab(self) -> None:
        lay = QVBoxLayout(self.tab_classes)
        splitter = QSplitter(Qt.Horizontal)

        # Sol: Sınıf listesi
        left_w = QWidget()
        l_lay = QVBoxLayout(left_w)
        l_lay.addWidget(QLabel("Sınıflar:"))
        self.lst_classes = QListWidget()
        self.lst_classes.currentRowChanged.connect(self._on_class_selected)
        l_lay.addWidget(self.lst_classes, 1)
        h_cb = QHBoxLayout()
        btn_add_c = QPushButton("+ Sınıf")
        btn_add_c.clicked.connect(self._add_class)
        btn_bulk_c = QPushButton("+ Toplu (A-F)")
        btn_bulk_c.setToolTip("Örn. 8/A'dan 8/F'ye kadar toplu sınıf oluşturur")
        btn_bulk_c.clicked.connect(self._bulk_create_classes)
        btn_del_c = QPushButton("- Sil")
        btn_del_c.clicked.connect(self._del_class)
        h_cb.addWidget(btn_add_c)
        h_cb.addWidget(btn_bulk_c)
        h_cb.addWidget(btn_del_c)
        l_lay.addLayout(h_cb)

        h_cp = QHBoxLayout()
        btn_copy_cls = QPushButton("Sınıfı Kopyala")
        btn_copy_cls.setToolTip("Dersleri ve öğretmenleri kopyalar (sınıf öğretmeni hariç)")
        btn_copy_cls.clicked.connect(self._copy_selected_class)
        btn_paste_cls = QPushButton("Sınıfa Yapıştır")
        btn_paste_cls.setToolTip("Kopyalanan ders ve öğretmenleri seçili sınıfa yapıştırır (sınıf öğretmeni değişmez)")
        btn_paste_cls.clicked.connect(self._paste_to_selected_class)
        h_cp.addWidget(btn_copy_cls)
        h_cp.addWidget(btn_paste_cls)
        l_lay.addLayout(h_cp)
        splitter.addWidget(left_w)

        # Orta: Seçili sınıfın öğretmen & ders atamaları
        mid_w = QWidget()
        m_lay = QVBoxLayout(mid_w)
        h_hr = QHBoxLayout()
        h_hr.addWidget(QLabel("Sınıf Öğretmeni:"))
        self.cmb_homeroom = QComboBox()
        self.cmb_homeroom.setEditable(True)
        self.cmb_homeroom.currentTextChanged.connect(self._on_homeroom_changed)
        h_hr.addWidget(self.cmb_homeroom, 1)
        m_lay.addLayout(h_hr)

        self.tbl_cls_assign = QTableWidget(0, 6)
        self.tbl_cls_assign.setHorizontalHeaderLabels(["Ders Kodu", "Ders Adı", "Haftalık Saat", "Öğretmen Seç", "İstisna", "Yer"])
        self.tbl_cls_assign.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl_cls_assign.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        m_lay.addWidget(self.tbl_cls_assign, 1)

        h_ab = QHBoxLayout()
        btn_add_ca = QPushButton("+ Derse Öğretmen Ata")
        btn_add_ca.clicked.connect(self._add_class_assignment)
        btn_del_ca = QPushButton("- Seçili Atamayı Kaldır")
        btn_del_ca.clicked.connect(self._del_class_assignment)
        btn_copy_ca = QPushButton("Diğer Sınıflara Kopyala")
        btn_copy_ca.clicked.connect(self._copy_assignments_to_all)
        h_ab.addWidget(btn_add_ca)
        h_ab.addWidget(btn_del_ca)
        h_ab.addWidget(btn_copy_ca)
        m_lay.addLayout(h_ab)
        splitter.addWidget(mid_w)

        # Sağ: Akıllı Dağıtım ve Denge Raporu
        right_w = QWidget()
        r_lay = QVBoxLayout(right_w)
        self.chk_avoid_pe = QCheckBox("Beden Eğitimi / Spor derslerini aynı saate getirme")
        self.chk_avoid_pe.setToolTip("Farklı sınıfların Beden Eğitimi ve Spor derslerinin aynı saate çakışmasını önlemeye çalışır")
        self.chk_avoid_pe.toggled.connect(self._on_avoid_pe_toggled)
        r_lay.addWidget(self.chk_avoid_pe)

        self.chk_block_three = QCheckBox("Aynı dersin 3+ kez art arda gelmesini kesin engelle")
        self.chk_block_three.setToolTip("İşaretliyken aynı dersin bir günde 3 veya daha fazla kez art arda gelmesi algoritma tarafından garanti olarak engellenir")
        self.chk_block_three.toggled.connect(self._on_block_three_toggled)
        r_lay.addWidget(self.chk_block_three)

        btn_pe_panel = QPushButton("Beden Çakışma Paneli")
        btn_pe_panel.setToolTip("Hangi sınıfların Beden Eğitimi / Spor derslerinin aynı gün-saatte kesiştiğini gösterir")
        btn_pe_panel.clicked.connect(self._show_pe_overlap_panel)
        r_lay.addWidget(btn_pe_panel)

        btn_run = QPushButton("Akıllı Algoritma ile Tüm Programları Oluştur")
        btn_run.setStyleSheet("background-color: #1E3A5F; color: white; font-weight: bold; padding: 10px;")
        btn_run.clicked.connect(self._run_smart_scheduler)
        r_lay.addWidget(btn_run)

        r_lay.addWidget(QLabel("Günlük Yoğunluk Puanları & Çakışma Analizi:"))
        self.txt_report = QTextEdit()
        self.txt_report.setReadOnly(True)
        r_lay.addWidget(self.txt_report, 1)
        splitter.addWidget(right_w)

        splitter.setSizes([180, 580, 340])
        lay.addWidget(splitter, 1)

    # ------------------------------------------------------------------
    # REFRESH & HANDLERS
    # ------------------------------------------------------------------
    def refresh_all(self) -> None:
        self._loading = True
        try:
            self.edt_tc.setText(self.cfg.tc_text)
            self.edt_district.setText(self.cfg.district_text)
            self.edt_school.setText(self.cfg.school_name)
            self.edt_city.setText(self.cfg.city_district_line)
            self.edt_principal.setText(self.cfg.principal_name)
            self.edt_principal_title.setText(self.cfg.principal_title)
            self.edt_date.setText(self.cfg.creation_date)
            self.chk_avoid_pe.setChecked(self.cfg.avoid_pe_overlap)
            self.chk_block_three.setChecked(bool(getattr(self.cfg, "block_three_consecutive", True)))

            # Ders saatleri
            self.tbl_slots.setRowCount(len(self.cfg.time_slots))
            for r, ts in enumerate(self.cfg.time_slots):
                self.tbl_slots.setItem(r, 0, QTableWidgetItem(str(ts.index)))
                self.tbl_slots.setItem(r, 1, QTableWidgetItem(ts.start))
                self.tbl_slots.setItem(r, 2, QTableWidgetItem(ts.end))

            # Öğretmenler
            self.tbl_teachers.setRowCount(len(self.cfg.teachers))
            for r, t in enumerate(self.cfg.teachers):
                self.tbl_teachers.setItem(r, 0, QTableWidgetItem(t.name))
                self.tbl_teachers.setItem(r, 1, QTableWidgetItem(t.abbr))
                self.tbl_teachers.setItem(r, 2, QTableWidgetItem(", ".join(t.subjects)))
                self.tbl_teachers.setItem(r, 3, QTableWidgetItem(", ".join(t.unavailable_days)))
                self.tbl_teachers.setItem(r, 4, QTableWidgetItem(t.default_room))

            # Dersler
            self.tbl_subjects.setRowCount(len(self.cfg.subjects))
            for r, s in enumerate(self.cfg.subjects):
                self.tbl_subjects.setItem(r, 0, QTableWidgetItem(s.code))
                self.tbl_subjects.setItem(r, 1, QTableWidgetItem(s.name))
                self.tbl_subjects.setItem(r, 2, QTableWidgetItem(str(s.score)))
                self.tbl_subjects.setItem(r, 3, QTableWidgetItem(s.category))
                self.tbl_subjects.setItem(r, 4, QTableWidgetItem(str(s.preferred_block)))
                self.tbl_subjects.setItem(r, 5, QTableWidgetItem(s.linked_subject))

            # Sınıflar
            cur_row = max(0, self.lst_classes.currentRow())
            self.lst_classes.clear()
            for c in self.cfg.classes:
                self.lst_classes.addItem(c.class_name)
            if self.cfg.classes:
                self.lst_classes.setCurrentRow(min(cur_row, len(self.cfg.classes) - 1))

            self.cmb_homeroom.clear()
            for t in self.cfg.teachers:
                self.cmb_homeroom.addItem(t.name)

            self._load_selected_class_assignments()
        finally:
            self._loading = False

    def _save_school_fields(self) -> None:
        if self._loading:
            return
        self.cfg.tc_text = self.edt_tc.text().strip()
        self.cfg.district_text = self.edt_district.text().strip()
        self.cfg.school_name = self.edt_school.text().strip()
        self.cfg.city_district_line = self.edt_city.text().strip()
        self.cfg.principal_name = self.edt_principal.text().strip()
        self.cfg.principal_title = self.edt_principal_title.text().strip()
        self.cfg.creation_date = self.edt_date.text().strip()

    def _on_slot_changed(self, row: int, col: int) -> None:
        if self._loading or row >= len(self.cfg.time_slots):
            return
        txt = self.tbl_slots.item(row, col).text().strip()
        ts = self.cfg.time_slots[row]
        if col == 0:
            try:
                ts.index = int(txt)
            except ValueError:
                pass
        elif col == 1:
            ts.start = txt
        elif col == 2:
            ts.end = txt

    def _add_slot(self) -> None:
        idx = len(self.cfg.time_slots) + 1
        self.cfg.time_slots.append(TimeSlot(idx, "15:20", "16:00"))
        self.refresh_all()

    def _del_slot(self) -> None:
        if len(self.cfg.time_slots) > 1:
            self.cfg.time_slots.pop()
            self.refresh_all()

    def _fetch_from_url(self) -> None:
        url = self.edt_meb_url.text().strip()
        if not url:
            return
        try:
            res = fetch_meb_staff(url)
            if res.school_name:
                self.cfg.school_name = res.school_name.upper()
            if res.city_district:
                self.cfg.city_district_line = res.city_district.replace("/", "-").strip()
            if res.principal_name:
                self.cfg.principal_name = res.principal_name
            if res.teachers:
                self.cfg.teachers = res.teachers
            self.refresh_all()
            QMessageBox.information(
                self,
                "Kadro Çekildi",
                f"Okul: {res.school_name}\nMüdür: {res.principal_name}\nÇekilen Öğretmen Sayısı: {len(res.teachers)}",
            )
        except Exception as exc:
            QMessageBox.critical(self, "Bağlantı Hatası", f"Kadro çekilemedi:\n{exc}")

    def _on_teacher_changed(self, row: int, col: int) -> None:
        if self._loading or row >= len(self.cfg.teachers):
            return
        txt = self.tbl_teachers.item(row, col).text().strip()
        t = self.cfg.teachers[row]
        if col == 0:
            t.name = txt
            if not t.abbr:
                t.abbr = make_teacher_abbr(txt)
        elif col == 1:
            t.abbr = txt
        elif col == 2:
            t.subjects = [x.strip() for x in txt.split(",") if x.strip()]
        elif col == 3:
            t.unavailable_days = [x.strip() for x in txt.split(",") if x.strip()]
        elif col == 4:
            t.default_room = txt

    def _add_teacher(self) -> None:
        self.cfg.teachers.append(Teacher("YENİ ÖĞRETMEN", "Y.ÖĞR"))
        self.refresh_all()

    def _bulk_add_teachers(self) -> None:
        text, ok = QInputDialog.getMultiLineText(
            self,
            "Toplu Öğretmen Ekle",
            "Her satıra bir öğretmen yazın (isteğe bağlı: Ad Soyad ; DersKodu ; BoşGün):",
        )
        if not ok or not text.strip():
            return
        for line in text.splitlines():
            parts = [p.strip() for p in line.split(";")]
            name = parts[0] if parts else ""
            if not name:
                continue
            subjs = [s.strip() for s in parts[1].split(",")] if len(parts) > 1 and parts[1] else []
            unavail = [u.strip() for u in parts[2].split(",")] if len(parts) > 2 and parts[2] else []
            self.cfg.teachers.append(Teacher(name=name, subjects=subjs, unavailable_days=unavail))
        self.refresh_all()

    def _del_teacher(self) -> None:
        r = self.tbl_teachers.currentRow()
        if 0 <= r < len(self.cfg.teachers):
            self.cfg.teachers.pop(r)
            self.refresh_all()

    def _on_subject_changed(self, row: int, col: int) -> None:
        if self._loading or row >= len(self.cfg.subjects):
            return
        txt = self.tbl_subjects.item(row, col).text().strip()
        s = self.cfg.subjects[row]
        if col == 0:
            s.code = txt
        elif col == 1:
            s.name = txt
        elif col == 2:
            try:
                s.score = max(1, min(10, int(txt)))
            except ValueError:
                pass
        elif col == 3:
            s.category = txt
        elif col == 4:
            try:
                s.preferred_block = max(1, min(2, int(txt)))
            except ValueError:
                pass
        elif col == 5:
            s.linked_subject = txt.upper()

    def _auto_link_electives(self) -> None:
        """Aynı öğretmenin girdiği seçmeli ve ana dersleri otomatik olarak birbirine bağlar."""
        smap = self.cfg.subjects_map()
        linked_count = 0
        for cls in self.cfg.classes:
            by_teacher = {}
            for a in cls.assignments:
                if a.teacher_name.strip():
                    by_teacher.setdefault(a.teacher_name.strip().upper(), []).append(a.subject_code)
            for codes in by_teacher.values():
                if len(codes) < 2:
                    continue
                mains = [c for c in codes if smap.get(c) and smap[c].category in ("ana", "sanat_spor")]
                elecs = [c for c in codes if smap.get(c) and smap[c].category == "secmeli"]
                if mains and elecs:
                    target_main = mains[0]
                    for ec in elecs:
                        if smap[ec].linked_subject != target_main:
                            smap[ec].linked_subject = target_main
                            linked_count += 1
        self.refresh_all()
        QMessageBox.information(
            self,
            "Seçmeliler Bağlandı",
            f"{linked_count} seçmeli ders, aynı öğretmenin girdiği ana dersle eşleştirildi.",
        )

    def _load_level_subjects(self) -> None:
        from ..models import default_subjects
        lvl = self.cmb_level.currentText()
        self.cfg.education_level = lvl
        self.cfg.subjects = default_subjects(lvl)
        self.refresh_all()
        QMessageBox.information(self, "Müfredat Yüklendi", f"{lvl} varsayılan ders listesi yüklendi.")

    def _add_subject(self) -> None:
        self.cfg.subjects.append(Subject("YENI", "YENİ DERS", 5, "ana", 2))
        self.refresh_all()

    def _del_subject(self) -> None:
        r = self.tbl_subjects.currentRow()
        if 0 <= r < len(self.cfg.subjects):
            self.cfg.subjects.pop(r)
            self.refresh_all()

    def _on_class_selected(self, _row: int) -> None:
        if self._loading:
            return
        self._load_selected_class_assignments()

    def _teachers_for_subject(self, subject_code: str) -> List[Teacher]:
        """Seçili ders koduna (veya bağlı ana dersine) uygun branş öğretmenlerini döndürür."""
        code_up = subject_code.strip().upper()
        if not code_up:
            return list(self.cfg.teachers)
        smap = self.cfg.subjects_map()
        subj = smap.get(subject_code.strip()) or smap.get(code_up)
        target_codes = {code_up, code_up.split()[0]}
        if subj and subj.linked_subject.strip():
            target_codes.add(subj.linked_subject.strip().upper())

        matched = [
            t
            for t in self.cfg.teachers
            if any(tc.strip().upper() in target_codes or tc.strip().upper().startswith(code_up.split()[0]) for tc in t.subjects)
        ]
        return matched if matched else list(self.cfg.teachers)

    def _populate_teacher_combo(self, cmb_t: QComboBox, subject_code: str, current_teacher: str, is_exception: bool = False) -> None:
        cmb_t.blockSignals(True)
        try:
            cmb_t.clear()
            teachers = list(self.cfg.teachers) if is_exception else self._teachers_for_subject(subject_code)
            for t in teachers:
                cmb_t.addItem(t.name)
            cmb_t.setCurrentText(current_teacher)
        finally:
            cmb_t.blockSignals(False)

    def _load_selected_class_assignments(self) -> None:
        row = self.lst_classes.currentRow()
        if not (0 <= row < len(self.cfg.classes)):
            self.tbl_cls_assign.setRowCount(0)
            return
        cls = self.cfg.classes[row]
        self._loading = True
        try:
            self.cmb_homeroom.setCurrentText(cls.homeroom_teacher)
            self.tbl_cls_assign.setRowCount(len(cls.assignments))
            for r, a in enumerate(cls.assignments):
                cmb_s = QComboBox()
                cmb_s.setEditable(True)
                for s in self.cfg.subjects:
                    cmb_s.addItem(s.code)
                cmb_s.setCurrentText(a.subject_code)
                cmb_s.currentTextChanged.connect(lambda val, idx=r: self._update_cls_assign_subj(idx, val))
                self.tbl_cls_assign.setCellWidget(r, 0, cmb_s)

                edt_name = QLineEdit(a.subject_name)
                edt_name.editingFinished.connect(lambda idx=r, w=edt_name: self._update_cls_assign_field(idx, "subject_name", w.text()))
                self.tbl_cls_assign.setCellWidget(r, 1, edt_name)

                spn_h = QSpinBox()
                spn_h.setRange(1, 15)
                spn_h.setValue(max(1, a.weekly_hours))
                spn_h.valueChanged.connect(lambda val, idx=r: self._update_cls_assign_field(idx, "weekly_hours", val))
                self.tbl_cls_assign.setCellWidget(r, 2, spn_h)

                cmb_t = QComboBox()
                cmb_t.setEditable(True)
                self._populate_teacher_combo(cmb_t, a.subject_code, a.teacher_name, a.is_exception)
                cmb_t.currentTextChanged.connect(lambda val, idx=r: self._update_cls_assign_teacher(idx, val))
                self.tbl_cls_assign.setCellWidget(r, 3, cmb_t)

                chk_exc = QCheckBox()
                chk_exc.setChecked(a.is_exception)
                chk_exc.setToolTip("İşaretlenirse tüm kadrodaki öğretmenlerden seçim yapılabilir")
                chk_exc.toggled.connect(lambda checked, idx=r: self._toggle_cls_assign_exception(idx, checked))
                w_chk = QWidget()
                lay_chk = QHBoxLayout(w_chk)
                lay_chk.setContentsMargins(0, 0, 0, 0)
                lay_chk.setAlignment(Qt.AlignCenter)
                lay_chk.addWidget(chk_exc)
                self.tbl_cls_assign.setCellWidget(r, 4, w_chk)

                edt_r = QLineEdit(a.room)
                edt_r.editingFinished.connect(lambda idx=r, w=edt_r: self._update_cls_assign_field(idx, "room", w.text()))
                self.tbl_cls_assign.setCellWidget(r, 5, edt_r)
        finally:
            self._loading = False

    def _update_cls_assign_subj(self, idx: int, code: str) -> None:
        crow = self.lst_classes.currentRow()
        if not (0 <= crow < len(self.cfg.classes)):
            return
        a = self.cfg.classes[crow].assignments[idx]
        a.subject_code = code.strip()
        subj = self.cfg.subjects_map().get(a.subject_code)
        if subj:
            a.subject_name = subj.name
            w_name = self.tbl_cls_assign.cellWidget(idx, 1)
            if isinstance(w_name, QLineEdit):
                w_name.setText(subj.name)
        w_t = self.tbl_cls_assign.cellWidget(idx, 3)
        if isinstance(w_t, QComboBox):
            self._populate_teacher_combo(w_t, a.subject_code, a.teacher_name, a.is_exception)

    def _toggle_cls_assign_exception(self, idx: int, checked: bool) -> None:
        crow = self.lst_classes.currentRow()
        if not (0 <= crow < len(self.cfg.classes)):
            return
        a = self.cfg.classes[crow].assignments[idx]
        a.is_exception = bool(checked)
        w_t = self.tbl_cls_assign.cellWidget(idx, 3)
        if isinstance(w_t, QComboBox):
            self._populate_teacher_combo(w_t, a.subject_code, a.teacher_name, a.is_exception)

    def _on_avoid_pe_toggled(self, checked: bool) -> None:
        if not self._loading:
            self.cfg.avoid_pe_overlap = bool(checked)

    def _on_block_three_toggled(self, checked: bool) -> None:
        if not self._loading:
            self.cfg.block_three_consecutive = bool(checked)

    def _show_pe_overlap_panel(self) -> None:
        overlaps = compute_pe_overlaps(self.cfg)
        dlg = QDialog(self)
        dlg.setWindowTitle("Beden Eğitimi / Spor Çakışma Paneli")
        dlg.resize(820, 480)
        lay = QVBoxLayout(dlg)

        if not overlaps:
            lay.addWidget(QLabel("Şu anda farklı sınıfların beden/spor dersleri aynı gün-saatte çakışmıyor."))
            tbl = None
        else:
            lay.addWidget(QLabel(
                f"Toplam {len(overlaps)} farklı gün-saatte Beden Eğitimi / Spor dersi çakışıyor. "
                "Aşağıdaki tabloda hangi sınıfların kesiştiğini görebilirsiniz."
            ))
            tbl = QTableWidget(len(overlaps), 5)
            tbl.setHorizontalHeaderLabels(["Gün", "Ders No", "Saat", "Çakışan Sınıflar", "Dersler"])
            tbl.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            tbl.setEditTriggers(QTableWidget.NoEditTriggers)
            for r, ov in enumerate(overlaps):
                saat = f"{ov['start']} - {ov['end']}" if ov["start"] or ov["end"] else ""
                vals = [
                    ov["day"],
                    str(ov["period"]),
                    saat,
                    ", ".join(ov["classes"]),
                    ", ".join(ov["subjects"]),
                ]
                for c, val in enumerate(vals):
                    tbl.setItem(r, c, QTableWidgetItem(val))
            lay.addWidget(tbl, 1)

        btns = QDialogButtonBox(QDialogButtonBox.Close)
        btns.rejected.connect(dlg.reject)
        btns.accepted.connect(dlg.accept)
        lay.addWidget(btns)
        dlg.exec()

    def _update_cls_assign_teacher(self, idx: int, tname: str) -> None:
        crow = self.lst_classes.currentRow()
        if not (0 <= crow < len(self.cfg.classes)):
            return
        a = self.cfg.classes[crow].assignments[idx]
        a.teacher_name = tname.strip()
        t_obj = self.cfg.teachers_map().get(a.teacher_name)
        a.teacher_abbr = t_obj.abbr if t_obj else make_teacher_abbr(a.teacher_name)

    def _update_cls_assign_field(self, idx: int, field: str, val) -> None:
        crow = self.lst_classes.currentRow()
        if not (0 <= crow < len(self.cfg.classes)):
            return
        setattr(self.cfg.classes[crow].assignments[idx], field, val)

    def _on_homeroom_changed(self, txt: str) -> None:
        if self._loading:
            return
        crow = self.lst_classes.currentRow()
        if 0 <= crow < len(self.cfg.classes):
            self.cfg.classes[crow].homeroom_teacher = txt.strip()

    def _add_class(self) -> None:
        name, ok = QInputDialog.getText(self, "Yeni Sınıf", "Sınıf Adı (ör. 7/A):")
        if ok and name.strip():
            c = ClassSchedule(class_name=name.strip())
            c.ensure_grid(len(self.cfg.days), len(self.cfg.time_slots))
            self.cfg.classes.append(c)
            self.refresh_all()
            self.lst_classes.setCurrentRow(len(self.cfg.classes) - 1)

    def _del_class(self) -> None:
        r = self.lst_classes.currentRow()
        if 0 <= r < len(self.cfg.classes) and len(self.cfg.classes) > 1:
            self.cfg.classes.pop(r)
            self.refresh_all()

    def _bulk_create_classes(self) -> None:
        """Örn. 8. sınıflar için A'dan F'ye kadar toplu sınıf oluşturur."""
        dlg = QDialog(self)
        dlg.setWindowTitle("Toplu Sınıf Oluştur (Örn. 8/A - 8/F)")
        form = QFormLayout(dlg)

        spn_grade = QSpinBox()
        spn_grade.setRange(1, 12)
        spn_grade.setValue(8)

        edt_start = QLineEdit("A")
        edt_start.setMaxLength(1)
        edt_end = QLineEdit("F")
        edt_end.setMaxLength(1)

        chk_copy = QCheckBox("Seçili sınıfın ders ve öğretmenlerini kopyala (sınıf öğretmeni hariç)")
        chk_copy.setChecked(True)

        form.addRow("Sınıf Seviyesi:", spn_grade)
        form.addRow("Başlangıç Şubesi:", edt_start)
        form.addRow("Bitiş Şubesi:", edt_end)
        form.addRow(chk_copy)

        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        form.addRow(btns)

        if dlg.exec() != QDialog.Accepted:
            return

        grade = spn_grade.value()
        s_ch = (edt_start.text().strip().upper() or "A")[0]
        e_ch = (edt_end.text().strip().upper() or "F")[0]
        if ord(s_ch) > ord(e_ch):
            s_ch, e_ch = e_ch, s_ch

        crow = self.lst_classes.currentRow()
        template_assigns = (
            self.cfg.classes[crow].assignments
            if chk_copy.isChecked() and 0 <= crow < len(self.cfg.classes)
            else []
        )
        existing_names = {c.class_name.strip().upper() for c in self.cfg.classes}
        created = 0
        for code in range(ord(s_ch), ord(e_ch) + 1):
            cname = f"{grade}/{chr(code)}"
            if cname.upper() in existing_names:
                continue
            nc = ClassSchedule(class_name=cname, homeroom_teacher="")
            nc.assignments = [LessonAssignment.from_dict(a.to_dict()) for a in template_assigns]
            nc.ensure_grid(len(self.cfg.days), len(self.cfg.time_slots))
            self.cfg.classes.append(nc)
            existing_names.add(cname.upper())
            created += 1

        self.refresh_all()
        QMessageBox.information(self, "Toplu Sınıf Oluşturuldu", f"{created} yeni şube ({grade}/{s_ch} - {grade}/{e_ch}) eklendi.")

    def _copy_selected_class(self) -> None:
        """Seçili sınıfın ders ve öğretmen atamalarını kopyalar (sınıf öğretmeni hariç)."""
        crow = self.lst_classes.currentRow()
        if not (0 <= crow < len(self.cfg.classes)):
            return
        src = self.cfg.classes[crow]
        self._copied_assignments = [LessonAssignment.from_dict(a.to_dict()) for a in src.assignments]
        QMessageBox.information(
            self,
            "Sınıf Kopyalandı",
            f"{src.class_name} sınıfının {len(self._copied_assignments)} dersi ve öğretmenleri kopyalandı (sınıf öğretmeni hariç).",
        )

    def _paste_to_selected_class(self) -> None:
        """Kopyalanan ders ve öğretmenleri seçili sınıfa yapıştırır (sınıf öğretmeni değişmez)."""
        if not self._copied_assignments:
            QMessageBox.warning(self, "Pano Boş", "Önce bir sınıfı 'Sınıfı Kopyala' ile kopyalayın.")
            return
        crow = self.lst_classes.currentRow()
        if not (0 <= crow < len(self.cfg.classes)):
            return
        target = self.cfg.classes[crow]
        target.assignments = [LessonAssignment.from_dict(a.to_dict()) for a in self._copied_assignments]
        self._load_selected_class_assignments()
        QMessageBox.information(
            self,
            "Yapıştırıldı",
            f"Ders ve öğretmenler {target.class_name} sınıfına yapıştırıldı (sınıf öğretmeni korundu).",
        )

    def _add_class_assignment(self) -> None:
        crow = self.lst_classes.currentRow()
        if not (0 <= crow < len(self.cfg.classes)):
            return
        first_s = self.cfg.subjects[0] if self.cfg.subjects else Subject("MAT", "MATEMATİK")
        first_t = self.cfg.teachers[0] if self.cfg.teachers else Teacher("ÖĞRETMEN", "Ö.GR")
        self.cfg.classes[crow].assignments.append(
            LessonAssignment(first_s.code, first_s.name, 2, first_t.name, first_t.abbr)
        )
        self._load_selected_class_assignments()

    def _del_class_assignment(self) -> None:
        crow = self.lst_classes.currentRow()
        r = self.tbl_cls_assign.currentRow()
        if 0 <= crow < len(self.cfg.classes) and 0 <= r < len(self.cfg.classes[crow].assignments):
            self.cfg.classes[crow].assignments.pop(r)
            self._load_selected_class_assignments()

    def _copy_assignments_to_all(self) -> None:
        crow = self.lst_classes.currentRow()
        if not (0 <= crow < len(self.cfg.classes)):
            return
        src = self.cfg.classes[crow].assignments
        for idx, c in enumerate(self.cfg.classes):
            if idx != crow:
                c.assignments = [LessonAssignment.from_dict(a.to_dict()) for a in src]
        QMessageBox.information(self, "Kopyalandı", "Ders yapısı diğer tüm sınıflara kopyalandı. Öğretmenleri sınıf bazında değiştirebilirsiniz.")

    def _run_smart_scheduler(self) -> None:
        report = generate_smart_schedules(self.cfg)
        lines: List[str] = []
        for cname, scores in report.class_daily_scores.items():
            std = report.class_balance_std.get(cname, 0.0)
            day_pairs = ", ".join(f"{self.cfg.days[i][:3]}:{s}" for i, s in enumerate(scores))
            lines.append(f"[{cname}] Günlük Uğraş Puanları -> {day_pairs} (Sapma: {std})")
        if report.warnings:
            lines.append("\n--- UYARILAR ---")
            lines.extend(report.warnings)
        else:
            lines.append("\nTüm sınıflar çakışmasız ve dengeli biçimde yerleştirildi!")
        overlaps = compute_pe_overlaps(self.cfg)
        if overlaps:
            lines.append(
                f"\nBeden/Spor çakışması: {len(overlaps)} gün-saat. "
                "Detaylar için 'Beden Çakışma Paneli' düğmesini kullanın."
            )
        self.txt_report.setPlainText("\n".join(lines))
        self.schedulesGenerated.emit()
