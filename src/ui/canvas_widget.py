from __future__ import annotations

import json
from typing import Any, List, Optional
from PySide6.QtCore import QMimeData, QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QDragEnterEvent, QDropEvent, QMouseEvent, QPainter
from PySide6.QtWidgets import QWidget

from ..models import ClassSchedule, SchoolConfig
from ..renderer import HitBox, ScheduleRenderer, page_aspect_ratio


class ScheduleCanvasWidget(QWidget):
    """Canva tarzı tıklanabilir ve sürükle-bırak destekli canlı A4 ders programı tuvali."""

    itemSelected = Signal(str, object)          # kind, payload
    teacherDroppedOnCell = Signal(int, int, dict)  # day_idx, period_idx, payload_dict
    cellSwapped = Signal(int, int, int, int)    # d1, p1, d2, p2

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.cfg: Optional[SchoolConfig] = None
        self.cls: Optional[ClassSchedule] = None
        self.renderer = ScheduleRenderer()
        self.hitboxes: List[HitBox] = []
        self.selected_kind: Optional[str] = None
        self.selected_payload: Any = None
        self.zoom_factor: float = 1.0
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setMinimumSize(520, 680)

    def set_data(self, cfg: SchoolConfig, cls: ClassSchedule) -> None:
        self.cfg = cfg
        self.cls = cls
        self.update_canvas_size()
        self.update()

    def set_zoom(self, zoom: float) -> None:
        self.zoom_factor = max(0.45, min(2.0, zoom))
        self.update_canvas_size()
        self.update()

    def update_canvas_size(self) -> None:
        if not self.cfg:
            return
        w_mm, h_mm = page_aspect_ratio(self.cfg.style_id)
        base_px_per_mm = 3.2 * self.zoom_factor
        w = int(round(w_mm * base_px_per_mm)) + 40
        h = int(round(h_mm * base_px_per_mm)) + 40
        self.setFixedSize(QSize(w, h))

    def _page_rect(self) -> QRectF:
        if not self.cfg:
            return QRectF(20, 20, self.width() - 40, self.height() - 40)
        w_mm, h_mm = page_aspect_ratio(self.cfg.style_id)
        avail_w = max(100.0, self.width() - 40.0)
        avail_h = max(100.0, self.height() - 40.0)
        scale = min(avail_w / w_mm, avail_h / h_mm)
        pw = w_mm * scale
        ph = h_mm * scale
        px = (self.width() - pw) / 2.0
        py = (self.height() - ph) / 2.0
        return QRectF(px, py, pw, ph)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor("#E2E8F0"))

        if not self.cfg or not self.cls:
            painter.end()
            return

        pr = self._page_rect()
        # Kağıt gölgesi
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor(15, 23, 42, 35))
        painter.drawRect(pr.translated(4, 5))

        self.hitboxes = self.renderer.render(
            painter,
            pr,
            self.cfg,
            self.cls,
            selected_kind=self.selected_kind,
            selected_payload=self.selected_payload,
        )
        painter.end()

    def _find_hit(self, pos: QPointF) -> Optional[HitBox]:
        # Öncelik en küçük/spesifik kutuda (sondan başa tara)
        for hb in reversed(self.hitboxes):
            if hb.rect.contains(pos):
                return hb
        return None

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.LeftButton:
            hb = self._find_hit(event.position())
            if hb:
                self.selected_kind = hb.kind
                self.selected_payload = hb.payload
                self.update()
                self.itemSelected.emit(hb.kind, hb.payload)
        super().mousePressEvent(event)

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasFormat("application/x-ders-programi-item"):
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event) -> None:
        if event.mimeData().hasFormat("application/x-ders-programi-item"):
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent) -> None:
        md: QMimeData = event.mimeData()
        if not md.hasFormat("application/x-ders-programi-item"):
            return
        raw = bytes(md.data("application/x-ders-programi-item")).decode("utf-8")
        try:
            data = json.loads(raw)
        except Exception:
            return
        hb = self._find_hit(event.position())
        if hb and hb.kind == "cell":
            d_idx, p_idx = hb.payload
            self.selected_kind = "cell"
            self.selected_payload = (d_idx, p_idx)
            self.teacherDroppedOnCell.emit(d_idx, p_idx, data)
            self.update()
            event.acceptProposedAction()
