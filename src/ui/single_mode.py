from __future__ import annotations

import json
from typing import Any, Optional
from PySide6.QtCore import QMimeData, Qt, Signal
from PySide6.QtGui import QDrag
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QSplitter,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..models import ClassSchedule, LessonAssignment, ScheduleCell, SchoolConfig
from .canvas_widget import ScheduleCanvasWidget


class DraggablePaletteList(QListWidget):
    """Öğretmen/Ders öğelerini tuvale sürükleyip bırakmayı sağlayan liste."""

    def startDrag(self, supportedActions) -> None:
        item = self.currentItem()
        if not item:
            return
        payload = item.data(Qt.UserRole)
        if not payload:
            return
        mime = QMimeData()
        mime.setData("application/x-ders-programi-item", json.dumps(payload).encode("utf-8"))
        drag = QDrag(self)
        drag.setMimeData(mime)
        drag.exec(Qt.CopyAction)


class SingleModeWidget(QWidget):
    """
    Canva tarzı Tekli (Single) Düzenleme Modu:
    - Sol panel: Sürükle-bırak Ders/Öğretmen paleti + Stil & Kenar Boşluğu ayarları
    - Orta: Canlı A4 önizleme tuvali (tıklanabilir, zoomlu)
    - Sağ: Seçili öğeye göre bağlamsal denetçi + Dinamik Alt Öğretmen Tablosu düzenleyici
    """

    configChanged = Signal()

    def __init__(self, cfg: SchoolConfig, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.cfg = cfg
        self.current_class_idx = 0
        self._loading = False
        self._selected_kind: Optional[str] = None
        self._selected_payload: Any = None
        self._build_ui()
        self.refresh_all()

    def _current_class(self) -> ClassSchedule:
        if not self.cfg.classes:
            c = ClassSchedule(class_name="5/A")
            c.ensure_grid(len(self.cfg.days), len(self.cfg.time_slots))
            self.cfg.classes.append(c)
        self.current_class_idx = max(0, min(self.current_class_idx, len(self.cfg.classes) - 1))
        return self.cfg.classes[self.current_class_idx]

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)

        # Üst araç çubuğu
        bar = QHBoxLayout()
        bar.addWidget(QLabel("Sınıf:"))
        self.cmb_class = QComboBox()
        self.cmb_class.setMinimumWidth(110)
        self.cmb_class.currentIndexChanged.connect(self._on_class_changed)
        bar.addWidget(self.cmb_class)

        bar.addWidget(QLabel("Stil:"))
        self.cmb_style = QComboBox()
        self.cmb_style.addItem("1. MEB Klasik", 1)
        self.cmb_style.addItem("2. aSc Tarzı (Reklamsız)", 2)
        self.cmb_style.addItem("3. Modern Radiuslu", 3)
        self.cmb_style.currentIndexChanged.connect(self._on_style_changed)
        bar.addWidget(self.cmb_style)

        bar.addWidget(QLabel("Yakınlaştır:"))
        self.sld_zoom = QSlider(Qt.Horizontal)
        self.sld_zoom.setRange(50, 160)
        self.sld_zoom.setValue(95)
        self.sld_zoom.setFixedWidth(120)
        self.sld_zoom.valueChanged.connect(lambda v: self.canvas.set_zoom(v / 100.0))
        bar.addWidget(self.sld_zoom)

        btn_sync = QPushButton("Alt Tabloyu Programdan Güncelle")
        btn_sync.setToolTip("Üst ders tablosundaki derslere göre S.No tablosunu otomatik yeniden oluşturur")
        btn_sync.clicked.connect(self._sync_assignments_from_grid)
        bar.addWidget(btn_sync)

        bar.addStretch()
        root.addLayout(bar)

        splitter = QSplitter(Qt.Horizontal)

        # --- SOL PANEL: Palet + Genel Belge & Margin Ayarları ---
        left_w = QWidget()
        left_w.setMinimumWidth(240)
        left_w.setMaximumWidth(300)
        left_lay = QVBoxLayout(left_w)
        left_lay.setContentsMargins(0, 0, 0, 0)

        grp_pal = QGroupBox("Sürükle-Bırak Ders & Öğretmen")
        pal_lay = QVBoxLayout(grp_pal)
        pal_lay.addWidget(QLabel("Tuvaldeki bir hücreye sürükleyin:"))
        self.palette = DraggablePaletteList()
        self.palette.setDragEnabled(True)
        self.palette.setSelectionMode(QAbstractItemView.SingleSelection)
        pal_lay.addWidget(self.palette)
        left_lay.addWidget(grp_pal, 2)

        grp_margin = QGroupBox("Kenar Boşlukları (Tam Sayı mm)")
        m_form = QFormLayout(grp_margin)
        self.spn_m_top = self._make_margin_spin()
        self.spn_m_bot = self._make_margin_spin()
        self.spn_m_left = self._make_margin_spin()
        self.spn_m_right = self._make_margin_spin()
        m_form.addRow("Üst (mm):", self.spn_m_top)
        m_form.addRow("Alt (mm):", self.spn_m_bot)
        m_form.addRow("Sol (mm):", self.spn_m_left)
        m_form.addRow("Sağ (mm):", self.spn_m_right)
        left_lay.addWidget(grp_margin, 1)

        splitter.addWidget(left_w)

        # --- ORTA PANEL: Canva Tarzı Önizleme Tuvali ---
        scroll = QScrollArea()
        scroll.setWidgetResizable(False)
        scroll.setAlignment(Qt.AlignCenter)
        self.canvas = ScheduleCanvasWidget()
        self.canvas.itemSelected.connect(self._on_canvas_item_selected)
        self.canvas.teacherDroppedOnCell.connect(self._on_drop_on_cell)
        scroll.setWidget(self.canvas)
        splitter.addWidget(scroll)

        # --- SAĞ PANEL: Bağlamsal Denetçi + Alt Tablo Düzenleyici ---
        right_w = QWidget()
        right_w.setMinimumWidth(300)
        right_lay = QVBoxLayout(right_w)
        right_lay.setContentsMargins(0, 0, 0, 0)

        grp_insp = QGroupBox("Seçili Öğe Düzenleyici")
        insp_lay = QVBoxLayout(grp_insp)
        self.lbl_sel_info = QLabel("Düzenlemek için tuvalden bir alana tıklayın.")
        self.lbl_sel_info.setWordWrap(True)
        insp_lay.addWidget(self.lbl_sel_info)

        self.insp_stack = QStackedWidget()
        self.insp_empty = QWidget()
        self.insp_stack.addWidget(self.insp_empty)

        # 1) Hücre düzenleyici
        self.insp_cell = QWidget()
        f_cell = QFormLayout(self.insp_cell)
        self.cmb_cell_subj = QComboBox()
        self.cmb_cell_subj.setEditable(True)
        self.cmb_cell_teacher = QComboBox()
        self.cmb_cell_teacher.setEditable(True)
        self.edt_cell_room = QLineEdit()
        btn_apply_cell = QPushButton("Hücreyi Güncelle")
        btn_apply_cell.clicked.connect(self._apply_cell_edit)
        btn_clear_cell = QPushButton("Hücreyi Temizle")
        btn_clear_cell.clicked.connect(self._clear_cell_edit)
        f_cell.addRow("Ders Kodu:", self.cmb_cell_subj)
        f_cell.addRow("Öğretmen (Kısa):", self.cmb_cell_teacher)
        f_cell.addRow("Yer:", self.edt_cell_room)
        h_cbtn = QHBoxLayout()
        h_cbtn.addWidget(btn_apply_cell)
        h_cbtn.addWidget(btn_clear_cell)
        f_cell.addRow(h_cbtn)
        self.insp_stack.addWidget(self.insp_cell)

        # 2) Başlık / Tarih / Müdür / Sınıf düzenleyici
        self.insp_meta = QWidget()
        f_meta = QFormLayout(self.insp_meta)
        self.edt_meta_val1 = QLineEdit()
        self.edt_meta_val2 = QLineEdit()
        self.lbl_meta_1 = QLabel("Değer 1:")
        self.lbl_meta_2 = QLabel("Değer 2:")
        btn_apply_meta = QPushButton("Değişikliği Uygula")
        btn_apply_meta.clicked.connect(self._apply_meta_edit)
        f_meta.addRow(self.lbl_meta_1, self.edt_meta_val1)
        f_meta.addRow(self.lbl_meta_2, self.edt_meta_val2)
        f_meta.addRow(btn_apply_meta)
        self.insp_stack.addWidget(self.insp_meta)

        # 3) Ders Saati düzenleyici
        self.insp_time = QWidget()
        f_time = QFormLayout(self.insp_time)
        self.edt_ts_start = QLineEdit()
        self.edt_ts_end = QLineEdit()
        btn_apply_ts = QPushButton("Ders Saatini Güncelle")
        btn_apply_ts.clicked.connect(self._apply_time_edit)
        f_time.addRow("Başlangıç:", self.edt_ts_start)
        f_time.addRow("Bitiş:", self.edt_ts_end)
        f_time.addRow(btn_apply_ts)
        self.insp_stack.addWidget(self.insp_time)

        insp_lay.addWidget(self.insp_stack)
        right_lay.addWidget(grp_insp)

        # Dinamik Alt Tablo (S.No, Ders, Ders Adı, Hs, Yer, Öğretmen, Veli Gör. Yeri)
        grp_assign = QGroupBox("Ders ve Öğretmen Dağılım Tablosu (Dinamik S.No)")
        a_lay = QVBoxLayout(grp_assign)
        self.tbl_assign = QTableWidget(0, 6)
        self.tbl_assign.setHorizontalHeaderLabels(["Ders", "Dersin Adı", "Hs", "Yer", "Dersin Öğretmeni", "Veli Gör. Yeri"])
        self.tbl_assign.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tbl_assign.cellChanged.connect(self._on_assign_table_changed)
        a_lay.addWidget(self.tbl_assign)

        h_abtn = QHBoxLayout()
        btn_add_row = QPushButton("+ Satır Ekle")
        btn_add_row.clicked.connect(self._add_assign_row)
        btn_del_row = QPushButton("- Seçili Satırı Sil")
        btn_del_row.clicked.connect(self._del_assign_row)
        h_abtn.addWidget(btn_add_row)
        h_abtn.addWidget(btn_del_row)
        a_lay.addLayout(h_abtn)
        right_lay.addWidget(grp_assign, 1)

        splitter.addWidget(right_w)
        splitter.setSizes([250, 660, 350])
        root.addWidget(splitter, 1)

    def _make_margin_spin(self) -> QSpinBox:
        sp = QSpinBox()
        sp.setRange(5, 35)
        sp.setSuffix(" mm")
        sp.valueChanged.connect(self._on_margin_changed)
        return sp

    def refresh_all(self) -> None:
        self._loading = True
        try:
            self.cmb_class.clear()
            for c in self.cfg.classes:
                self.cmb_class.addItem(c.class_name)
            if self.cfg.classes:
                self.current_class_idx = max(0, min(self.current_class_idx, len(self.cfg.classes) - 1))
                self.cmb_class.setCurrentIndex(self.current_class_idx)

            idx_style = self.cmb_style.findData(self.cfg.style_id)
            if idx_style >= 0:
                self.cmb_style.setCurrentIndex(idx_style)

            self.cfg.normalize_margins()
            self.spn_m_top.setValue(self.cfg.margin_top_mm)
            self.spn_m_bot.setValue(self.cfg.margin_bottom_mm)
            self.spn_m_left.setValue(self.cfg.margin_left_mm)
            self.spn_m_right.setValue(self.cfg.margin_right_mm)

            # Paleti doldur
            self.palette.clear()
            for a in self._current_class().assignments:
                txt = f"{a.subject_code} — {a.teacher_abbr} ({a.teacher_name})"
                it = QListWidgetItem(txt)
                it.setData(Qt.UserRole, {
                    "subject_code": a.subject_code,
                    "teacher_abbr": a.teacher_abbr,
                    "teacher_name": a.teacher_name,
                    "room": a.room,
                })
                self.palette.addItem(it)
            # Ayrıca tüm okul öğretmenlerini de palete ekle
            for t in self.cfg.teachers:
                subj_code = t.subjects[0] if t.subjects else ""
                txt = f"[Öğretmen] {t.name} ({t.abbr})" + (f" [{subj_code}]" if subj_code else "")
                it = QListWidgetItem(txt)
                it.setData(Qt.UserRole, {
                    "subject_code": subj_code,
                    "teacher_abbr": t.abbr,
                    "teacher_name": t.name,
                    "room": t.default_room,
                })
                self.palette.addItem(it)

            # Hücre kombolarını güncelle
            self.cmb_cell_subj.clear()
            for s in self.cfg.subjects:
                self.cmb_cell_subj.addItem(s.code)
            self.cmb_cell_teacher.clear()
            for t in self.cfg.teachers:
                self.cmb_cell_teacher.addItem(t.abbr)

            self._reload_assign_table()
            self.canvas.set_data(self.cfg, self._current_class())
        finally:
            self._loading = False

    def _reload_assign_table(self) -> None:
        self._loading = True
        try:
            cls = self._current_class()
            self.tbl_assign.setRowCount(len(cls.assignments))
            for r, a in enumerate(cls.assignments):
                vals = [a.subject_code, a.subject_name, str(a.weekly_hours), a.room, a.teacher_name, a.meeting_place]
                for c, val in enumerate(vals):
                    self.tbl_assign.setItem(r, c, QTableWidgetItem(val))
        finally:
            self._loading = False

    def _on_class_changed(self, idx: int) -> None:
        if self._loading or idx < 0:
            return
        self.current_class_idx = idx
        self.refresh_all()

    def _on_style_changed(self, _idx: int) -> None:
        if self._loading:
            return
        self.cfg.style_id = int(self.cmb_style.currentData())
        self.canvas.set_data(self.cfg, self._current_class())
        self.configChanged.emit()

    def _on_margin_changed(self) -> None:
        if self._loading:
            return
        self.cfg.margin_top_mm = self.spn_m_top.value()
        self.cfg.margin_bottom_mm = self.spn_m_bot.value()
        self.cfg.margin_left_mm = self.spn_m_left.value()
        self.cfg.margin_right_mm = self.spn_m_right.value()
        self.cfg.normalize_margins()
        self.canvas.update()
        self.configChanged.emit()

    def _on_canvas_item_selected(self, kind: str, payload: Any) -> None:
        self._selected_kind = kind
        self._selected_payload = payload
        cls = self._current_class()

        if kind == "cell":
            d_idx, p_idx = payload
            cell = cls.grid[d_idx][p_idx]
            day_name = self.cfg.days[d_idx] if d_idx < len(self.cfg.days) else f"Gün {d_idx + 1}"
            self.lbl_sel_info.setText(f"Seçili Hücre: {day_name} - {p_idx + 1}. Ders")
            self.cmb_cell_subj.setCurrentText(cell.subject_code)
            self.cmb_cell_teacher.setCurrentText(cell.teacher_abbr)
            self.edt_cell_room.setText(cell.room)
            self.insp_stack.setCurrentWidget(self.insp_cell)

        elif kind == "time_slot":
            p_idx = int(payload)
            ts = self.cfg.time_slots[p_idx]
            self.lbl_sel_info.setText(f"Seçili Ders Saati: {ts.index}. Ders")
            self.edt_ts_start.setText(ts.start)
            self.edt_ts_end.setText(ts.end)
            self.insp_stack.setCurrentWidget(self.insp_time)

        elif kind in ("header_tc", "header_district", "header_school", "class_name", "homeroom_teacher", "footer_date", "footer_principal"):
            self.insp_stack.setCurrentWidget(self.insp_meta)
            self.lbl_meta_2.setVisible(False)
            self.edt_meta_val2.setVisible(False)
            if kind == "header_tc":
                self.lbl_sel_info.setText("Üst Başlık (T.C.)")
                self.lbl_meta_1.setText("Başlık:")
                self.edt_meta_val1.setText(self.cfg.tc_text)
            elif kind == "header_district":
                self.lbl_sel_info.setText("Kaymakamlık / Kurum İbaresi")
                self.lbl_meta_1.setText("Kaymakamlık:")
                self.edt_meta_val1.setText(self.cfg.district_text)
            elif kind == "header_school":
                self.lbl_sel_info.setText("Okul Adı & İl/İlçe")
                self.lbl_meta_1.setText("Okul Adı:")
                self.edt_meta_val1.setText(self.cfg.school_name)
                self.lbl_meta_2.setVisible(True)
                self.edt_meta_val2.setVisible(True)
                self.lbl_meta_2.setText("İl / İlçe:")
                self.edt_meta_val2.setText(self.cfg.city_district_line)
            elif kind == "class_name":
                self.lbl_sel_info.setText("Sınıf Adı")
                self.lbl_meta_1.setText("Sınıf:")
                self.edt_meta_val1.setText(cls.class_name)
            elif kind == "homeroom_teacher":
                self.lbl_sel_info.setText("Sınıf Öğretmeni")
                self.lbl_meta_1.setText("Sınıf Öğretmeni:")
                self.edt_meta_val1.setText(cls.homeroom_teacher)
            elif kind == "footer_date":
                self.lbl_sel_info.setText("Oluşturulma Tarihi")
                self.lbl_meta_1.setText("Tarih:")
                self.edt_meta_val1.setText(self.cfg.creation_date)
            elif kind == "footer_principal":
                self.lbl_sel_info.setText("Okul Müdürü")
                self.lbl_meta_1.setText("Müdür Adı:")
                self.edt_meta_val1.setText(self.cfg.principal_name)
                self.lbl_meta_2.setVisible(True)
                self.edt_meta_val2.setVisible(True)
                self.lbl_meta_2.setText("Ünvan:")
                self.edt_meta_val2.setText(self.cfg.principal_title)

    def _apply_cell_edit(self) -> None:
        if self._selected_kind != "cell":
            return
        d_idx, p_idx = self._selected_payload
        cls = self._current_class()
        cls.grid[d_idx][p_idx] = ScheduleCell(
            subject_code=self.cmb_cell_subj.currentText().strip(),
            teacher_abbr=self.cmb_cell_teacher.currentText().strip(),
            room=self.edt_cell_room.text().strip(),
        )
        self.canvas.update()
        self.configChanged.emit()

    def _clear_cell_edit(self) -> None:
        if self._selected_kind != "cell":
            return
        d_idx, p_idx = self._selected_payload
        self._current_class().grid[d_idx][p_idx] = ScheduleCell()
        self.cmb_cell_subj.setCurrentText("")
        self.cmb_cell_teacher.setCurrentText("")
        self.edt_cell_room.setText("")
        self.canvas.update()
        self.configChanged.emit()

    def _apply_meta_edit(self) -> None:
        kind = self._selected_kind
        cls = self._current_class()
        v1 = self.edt_meta_val1.text().strip()
        v2 = self.edt_meta_val2.text().strip()
        if kind == "header_tc":
            self.cfg.tc_text = v1
        elif kind == "header_district":
            self.cfg.district_text = v1
        elif kind == "header_school":
            self.cfg.school_name = v1
            self.cfg.city_district_line = v2
        elif kind == "class_name":
            cls.class_name = v1
            self.cmb_class.setItemText(self.current_class_idx, v1)
        elif kind == "homeroom_teacher":
            cls.homeroom_teacher = v1
        elif kind == "footer_date":
            self.cfg.creation_date = v1
        elif kind == "footer_principal":
            self.cfg.principal_name = v1
            self.cfg.principal_title = v2
        self.canvas.update()
        self.configChanged.emit()

    def _apply_time_edit(self) -> None:
        if self._selected_kind != "time_slot":
            return
        p_idx = int(self._selected_payload)
        self.cfg.time_slots[p_idx].start = self.edt_ts_start.text().strip()
        self.cfg.time_slots[p_idx].end = self.edt_ts_end.text().strip()
        self.canvas.update()
        self.configChanged.emit()

    def _on_drop_on_cell(self, d_idx: int, p_idx: int, data: dict) -> None:
        cls = self._current_class()
        cls.grid[d_idx][p_idx] = ScheduleCell(
            subject_code=data.get("subject_code", ""),
            teacher_abbr=data.get("teacher_abbr", ""),
            teacher_name=data.get("teacher_name", ""),
            room=data.get("room", ""),
        )
        self._on_canvas_item_selected("cell", (d_idx, p_idx))
        self.canvas.update()
        self.configChanged.emit()

    def _on_assign_table_changed(self, row: int, col: int) -> None:
        if self._loading:
            return
        cls = self._current_class()
        if row >= len(cls.assignments):
            return
        a = cls.assignments[row]
        txt = self.tbl_assign.item(row, col).text().strip() if self.tbl_assign.item(row, col) else ""
        if col == 0:
            a.subject_code = txt
        elif col == 1:
            a.subject_name = txt
        elif col == 2:
            try:
                a.weekly_hours = int(txt)
            except ValueError:
                pass
        elif col == 3:
            a.room = txt
        elif col == 4:
            a.teacher_name = txt
        elif col == 5:
            a.meeting_place = txt
        self.canvas.update()
        self.configChanged.emit()

    def _add_assign_row(self) -> None:
        cls = self._current_class()
        cls.assignments.append(LessonAssignment("DERS", "YENİ DERS", 2, ""))
        self._reload_assign_table()
        self.canvas.update()
        self.configChanged.emit()

    def _del_assign_row(self) -> None:
        row = self.tbl_assign.currentRow()
        cls = self._current_class()
        if 0 <= row < len(cls.assignments):
            cls.assignments.pop(row)
            self._reload_assign_table()
            self.canvas.update()
            self.configChanged.emit()

    def _sync_assignments_from_grid(self) -> None:
        cls = self._current_class()
        cls.rebuild_assignments_from_grid(self.cfg.subjects_map(), self.cfg.teachers_map())
        self.refresh_all()
        self.configChanged.emit()
