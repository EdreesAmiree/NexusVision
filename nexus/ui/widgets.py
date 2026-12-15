"""Reusable polished panels, telemetry cards and a local camera/landmark preview."""
from __future__ import annotations
from collections import defaultdict, deque
from typing import Any

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QImage, QPainter, QPen, QFont
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

from ..core.landmarks import HAND_CONNECTIONS


class Panel(QFrame):
    def __init__(self, title: str | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Panel")
        self.layout_box = QVBoxLayout(self)
        self.layout_box.setContentsMargins(18, 16, 18, 16)
        self.layout_box.setSpacing(12)
        if title:
            label = QLabel(title.upper())
            label.setStyleSheet("color:#819ab2;font-size:8pt;font-weight:700;letter-spacing:1.2px;")
            self.layout_box.addWidget(label)


class MetricCard(QFrame):
    def __init__(self, title: str, value: str = "—", subtitle: str = "", color: str = "#47d9ef") -> None:
        super().__init__()
        self.setObjectName("MetricCard")
        self.setMinimumHeight(104)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 13, 15, 13)
        layout.setSpacing(3)
        self.title_label = QLabel(title.upper())
        self.title_label.setProperty("class", "MetricTitle")
        self.value_label = QLabel(value)
        self.value_label.setProperty("class", "MetricValue")
        self.value_label.setStyleSheet(f"color:{color};")
        self.subtitle_label = QLabel(subtitle)
        self.subtitle_label.setProperty("class", "Muted")
        layout.addWidget(self.title_label)
        layout.addWidget(self.value_label)
        layout.addWidget(self.subtitle_label)
        layout.addStretch(1)

    def set_value(self, value: str, subtitle: str | None = None) -> None:
        self.value_label.setText(str(value))
        if subtitle is not None:
            self.subtitle_label.setText(subtitle)


class CameraPreview(QWidget):
    """Aspect-fit preview with glow skeletons, fingertip trails and pinch rings."""
    def __init__(self, parent: QWidget | None = None, show_landmarks: bool = True) -> None:
        super().__init__(parent)
        self.setMinimumSize(300, 190)
        self.setAutoFillBackground(False)
        self.image: QImage | None = None
        self.snapshot: Any = None
        self.status = "Camera off"
        self.show_landmarks = show_landmarks
        self._trails: dict[int, deque[tuple[float, float]]] = defaultdict(lambda: deque(maxlen=18))
        self.setToolTip("Camera frames are processed locally and are never uploaded or recorded.")

    def set_frame(self, image: QImage, snapshot: Any) -> None:
        self.image = image
        self.snapshot = snapshot
        seen = set()
        if snapshot is not None:
            for hand in getattr(snapshot, "hands", ()):
                seen.add(hand.track_id)
                self._trails[hand.track_id].append(hand.index_tip)
        for track_id in list(self._trails):
            if track_id not in seen:
                self._trails.pop(track_id, None)
        self.update()

    def clear_frame(self) -> None:
        self.image=None; self.snapshot=None; self._trails.clear(); self.update()

    def set_status(self, status: str) -> None:
        self.status = status
        self.update()

    def set_landmarks_visible(self, visible: bool) -> None:
        self.show_landmarks = bool(visible)
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.fillRect(self.rect(), QColor("#050a12"))
        target = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        if self.image is not None and not self.image.isNull():
            src_w, src_h = self.image.width(), self.image.height()
            scale = min(target.width() / src_w, target.height() / src_h)
            w, h = src_w * scale, src_h * scale
            image_rect = QRectF(target.center().x() - w / 2, target.center().y() - h / 2, w, h)
            painter.drawImage(image_rect, self.image)
            painter.setPen(QPen(QColor("#1d3a4d"), 1))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(target, 12, 12)
            if self.snapshot is not None and self.show_landmarks:
                self._draw_hands(painter, image_rect, src_w, src_h)
        else:
            painter.setPen(QPen(QColor("#223549"), 1))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(target, 12, 12)
            center = target.center()
            painter.setPen(QPen(QColor("#1e3b52"), 1.2))
            painter.drawEllipse(center, 36, 36)
            painter.drawEllipse(center, 24, 24)
            painter.setPen(QColor("#5b7992"))
            painter.setFont(QFont("Segoe UI", 10, QFont.Weight.DemiBold))
            painter.drawText(target, Qt.AlignmentFlag.AlignCenter, "CAMERA STANDBY\n\nEnable camera to begin local tracking")
        # Local privacy/status capsule.
        status_color = QColor("#42dfbb") if self.image is not None else QColor("#91a6bb")
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(5, 13, 23, 215))
        painter.drawRoundedRect(QRectF(12, 12, 154, 28), 8, 8)
        painter.setBrush(status_color)
        painter.drawEllipse(QPointF(25, 26), 4, 4)
        painter.setPen(QColor("#d4e2f0"))
        painter.setFont(QFont("Segoe UI", 8, QFont.Weight.DemiBold))
        painter.drawText(QRectF(36, 12, 126, 28), Qt.AlignmentFlag.AlignVCenter, self.status[:24])
        painter.end()

    def _draw_hands(self, painter: QPainter, image_rect: QRectF, src_w: int, src_h: int) -> None:
        hands = getattr(self.snapshot, "hands", ())
        for idx, hand in enumerate(hands):
            color = QColor("#45e4ff") if hand.handedness.lower() == "right" else QColor("#be80ff")
            points = [QPointF(image_rect.left() + float(p[0]) * image_rect.width(),
                              image_rect.top() + float(p[1]) * image_rect.height())
                      for p in hand.landmarks]
            # Soft offset stroke then crisp inner links produce a restrained glow.
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(color.red(), color.green(), color.blue(), 42), 7.0,
                                Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            for a, b in HAND_CONNECTIONS:
                painter.drawLine(points[a], points[b])
            painter.setPen(QPen(color, 1.45, Qt.PenStyle.SolidLine,
                                Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            for a, b in HAND_CONNECTIONS:
                painter.drawLine(points[a], points[b])
            for i, point in enumerate(points):
                radius = 5.2 if i in (4, 8, 12, 16, 20) else 2.7
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(color.red(), color.green(), color.blue(), 42))
                painter.drawEllipse(point, radius + 4, radius + 4)
                painter.setBrush(color)
                painter.drawEllipse(point, radius, radius)
            if hand.pinch_index or hand.pinch_middle:
                tip = points[8] if hand.pinch_index else points[12]
                thumb = points[4]
                mid = QPointF((tip.x() + thumb.x()) / 2, (tip.y() + thumb.y()) / 2)
                radius = max(12, (abs(tip.x() - thumb.x()) + abs(tip.y() - thumb.y())) * .65)
                painter.setPen(QPen(QColor("#78f8ff"), 2.0))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawEllipse(mid, radius, radius)
            # Fading fingertip trail tracks actual movement.
            trail = list(self._trails.get(hand.track_id, ()))
            for i in range(1, len(trail)):
                alpha = int(150 * i / len(trail))
                painter.setPen(QPen(QColor(color.red(), color.green(), color.blue(), alpha),
                                    1.0 + 3.0 * i / len(trail), Qt.PenStyle.SolidLine,
                                    Qt.PenCapStyle.RoundCap))
                p0 = QPointF(image_rect.left() + trail[i-1][0] * image_rect.width(),
                             image_rect.top() + trail[i-1][1] * image_rect.height())
                p1 = QPointF(image_rect.left() + trail[i][0] * image_rect.width(),
                             image_rect.top() + trail[i][1] * image_rect.height())
                painter.drawLine(p0, p1)
            painter.setPen(QColor("#ecf7ff"))
            painter.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            painter.drawText(points[0] + QPointF(7, -6), f"{hand.handedness} · {hand.confidence:.0%}")
