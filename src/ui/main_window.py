from __future__ import annotations

import os
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QFileDialog,
    QInputDialog,
    QMainWindow,
    QMessageBox,
    QTabWidget,
    QToolBar,
)

from ..exporter import export_all_images, export_to_excel, export_to_image, export_to_pdf
from ..models import SchoolConfig, create_sample_config
from ..ocr_importer import import_schedule_via_ocr
from .multi_mode import MultiModeWidget
from .single_mode import SingleModeWidget


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Akıllı Ders Programı Oluşturucu")
        self.resize(1380, 860)

        self.configs_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "configs")
        os.makedirs(self.configs_dir, exist_ok=True)
        self.default_internal_path = os.path.join(self.configs_dir, "son_okul_ayarlari.json")

        if os.path.exists(self.default_internal_path):
            try:
                self.cfg = SchoolConfig.load_json(self.default_internal_path)
            except Exception:
                self.cfg = create_sample_config()
        else:
            self.cfg = create_sample_config()
        self._build_toolbar()

        self.mode_tabs = QTabWidget()
        self.single_mode = SingleModeWidget(self.cfg)
        self.multi_mode = MultiModeWidget(self.cfg)

        self.mode_tabs.addTab(self.single_mode, "Tekli (Single) Mod — Canva Tarzı Düzenleyici")
        self.mode_tabs.addTab(self.multi_mode, "Çoklu (Multi) Mod — Akıllı Okul Planlayıcı")
        self.mode_tabs.currentChanged.connect(self._on_tab_switched)

        self.multi_mode.schedulesGenerated.connect(self._on_schedules_generated)
        self.setCentralWidget(self.mode_tabs)

    def _build_toolbar(self) -> None:
        tb = QToolBar("Ana Araç Çubuğu")
        tb.setMovable(False)
        self.addToolBar(tb)

        act_open = QAction("Proje Aç (JSON)", self)
        act_open.triggered.connect(self._open_json)
        tb.addAction(act_open)

        act_save = QAction("Ayrı Dosya Kaydet (JSON)", self)
        act_save.triggered.connect(self._save_json)
        tb.addAction(act_save)

        act_int_save = QAction("Uygulama İçi Kaydet", self)
        act_int_save.triggered.connect(self._save_internal_config)
        tb.addAction(act_int_save)

        act_int_load = QAction("Uygulamadan Yükle", self)
        act_int_load.triggered.connect(self._load_internal_config)
        tb.addAction(act_int_load)

        tb.addSeparator()

        act_ocr = QAction("Görsel/PDF'den Aktar (OCR)", self)
        act_ocr.triggered.connect(self._import_ocr)
        tb.addAction(act_ocr)

        tb.addSeparator()

        act_pdf = QAction("PDF Dışa Aktar (Varsayılan)", self)
        act_pdf.triggered.connect(self._export_pdf)
        tb.addAction(act_pdf)

        act_img = QAction("PNG / JPG Dışa Aktar", self)
        act_img.triggered.connect(self._export_images)
        tb.addAction(act_img)

        act_xls = QAction("Excel (.xlsx) Dışa Aktar", self)
        act_xls.triggered.connect(self._export_excel)
        tb.addAction(act_xls)

    def _on_tab_switched(self, idx: int) -> None:
        if idx == 0:
            self.single_mode.refresh_all()
        else:
            self.multi_mode.refresh_all()

    def _on_schedules_generated(self) -> None:
        self.single_mode.refresh_all()
        QMessageBox.information(
            self,
            "Tamamlandı",
            "Akıllı ders programları oluşturuldu! Tekli (Single) Moda geçip sonuçları görsel olarak inceleyebilirsiniz.",
        )

    def _open_json(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Proje Aç", "", "JSON Dosyası (*.json)")
        if not path:
            return
        try:
            loaded = SchoolConfig.load_json(path)
            self.cfg = loaded
            self.single_mode.cfg = loaded
            self.multi_mode.cfg = loaded
            self.single_mode.refresh_all()
            self.multi_mode.refresh_all()
        except Exception as exc:
            QMessageBox.critical(self, "Hata", f"Dosya açılamadı:\n{exc}")

    def _save_json(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Proje Kaydet", "ders_programi.json", "JSON Dosyası (*.json)")
        if not path:
            return
        if not path.lower().endswith(".json"):
            path += ".json"
        self.cfg.save_json(path)
        QMessageBox.information(self, "Kaydedildi", f"Proje ayrı dosya olarak kaydedildi:\n{path}")

    def _save_internal_config(self) -> None:
        os.makedirs(self.configs_dir, exist_ok=True)
        name, ok = QInputDialog.getText(
            self,
            "Uygulama İçi Kaydet",
            "Kayıt profili adı (varsayılan açılış için 'son_okul_ayarlari' bırakın):",
            text="son_okul_ayarlari",
        )
        if not ok or not name.strip():
            return
        fname = name.strip()
        if not fname.lower().endswith(".json"):
            fname += ".json"
        path = os.path.join(self.configs_dir, fname)
        self.cfg.save_json(path)
        # Her zaman son_okul_ayarlari.json'u da güncelle ki sonraki açılışta hazır gelsin
        if path != self.default_internal_path:
            self.cfg.save_json(self.default_internal_path)
        QMessageBox.information(self, "Uygulama İçi Kaydedildi", f"Konfigürasyon uygulama içine kaydedildi:\n{path}")

    def _load_internal_config(self) -> None:
        os.makedirs(self.configs_dir, exist_ok=True)
        files = sorted(f for f in os.listdir(self.configs_dir) if f.lower().endswith(".json"))
        if not files:
            QMessageBox.information(self, "Kayıt Yok", "Uygulama içinde henüz kayıtlı bir okul profili yok.")
            return
        choice, ok = QInputDialog.getItem(self, "Uygulamadan Yükle", "Kayıtlı Okul Profili Seçin:", files, 0, False)
        if not ok or not choice:
            return
        path = os.path.join(self.configs_dir, choice)
        loaded = SchoolConfig.load_json(path)
        self.cfg = loaded
        self.single_mode.cfg = loaded
        self.multi_mode.cfg = loaded
        self.single_mode.refresh_all()
        self.multi_mode.refresh_all()
        QMessageBox.information(self, "Yüklendi", f"Profil yüklendi:\n{choice}")

    def _import_ocr(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Ders Programı Görseli veya PDF Seç",
            "",
            "Görsel veya PDF (*.png *.jpg *.jpeg *.pdf)",
        )
        if not path:
            return
        try:
            new_cfg, new_cls = import_schedule_via_ocr(path)
            # Mevcut konfigürasyonu güncelle
            if new_cfg.school_name:
                self.cfg.school_name = new_cfg.school_name
            if new_cfg.district_text:
                self.cfg.district_text = new_cfg.district_text
            if new_cfg.time_slots:
                self.cfg.time_slots = new_cfg.time_slots
            self.cfg.classes.append(new_cls)
            self.single_mode.current_class_idx = len(self.cfg.classes) - 1
            self.single_mode.refresh_all()
            self.multi_mode.refresh_all()
            self.mode_tabs.setCurrentIndex(0)
            QMessageBox.information(
                self,
                "OCR Aktarımı Tamamlandı",
                f"{new_cls.class_name} sınıfı okundu ve Tekli Moda aktarıldı.\nGerekirse küçük OCR düzeltmelerini tuval üzerinden yapabilirsiniz.",
            )
        except Exception as exc:
            QMessageBox.critical(self, "OCR Hatası", f"Program okunamadı:\n{exc}")

    def _export_pdf(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "PDF Olarak Kaydet", "ders_programlari.pdf", "PDF (*.pdf)")
        if not path:
            return
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        export_to_pdf(self.cfg, self.cfg.classes, path)
        QMessageBox.information(self, "PDF Hazır", f"Tüm sınıflar PDF olarak kaydedildi:\n{path}")

    def _export_images(self) -> None:
        if len(self.cfg.classes) <= 1:
            path, _ = QFileDialog.getSaveFileName(
                self, "Görsel Olarak Kaydet", "ders_programi.png", "PNG (*.png);;JPEG (*.jpg)"
            )
            if not path:
                return
            export_to_image(self.cfg, self.cfg.classes[0], path)
            QMessageBox.information(self, "Görsel Hazır", f"Kaydedildi:\n{path}")
        else:
            folder = QFileDialog.getExistingDirectory(self, "Görsellerin Kaydedileceği Klasörü Seç")
            if not folder:
                return
            paths = export_all_images(self.cfg, self.cfg.classes, folder, ext="png")
            QMessageBox.information(self, "Görseller Hazır", f"{len(paths)} sınıf görseli kaydedildi:\n{folder}")

    def _export_excel(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Excel Olarak Kaydet", "ders_programlari.xlsx", "Excel (*.xlsx)")
        if not path:
            return
        if not path.lower().endswith(".xlsx"):
            path += ".xlsx"
        export_to_excel(self.cfg, self.cfg.classes, path)
        QMessageBox.information(self, "Excel Hazır", f"Tüm sınıflar Excel olarak kaydedildi:\n{path}")
