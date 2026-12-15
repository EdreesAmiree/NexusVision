"""Operational dashboard with actual camera, tracking and system telemetry."""
from __future__ import annotations
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from .widgets import CameraPreview, MetricCard, Panel
from ..utils.system_info import system_summary


class DashboardPage(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 22)
        root.setSpacing(17)
        self.title = QLabel("Command overview")
        self.title.setProperty("class", "Heading")
        self.subtitle = QLabel("Local vision pipeline · camera frames are never recorded or uploaded")
        self.subtitle.setProperty("class", "Subheading")
        root.addWidget(self.title)
        root.addWidget(self.subtitle)

        cards = QHBoxLayout(); cards.setSpacing(12)
        self.camera_card = MetricCard("Camera", "OFF", "Awaiting permission", "#98aabd")
        self.hands_card = MetricCard("Hands", "0", "No hands detected")
        self.gesture_card = MetricCard("Gesture", "—", "No active gesture", "#bd8aff")
        self.fps_card = MetricCard("Processing", "—", "Measured FPS", "#78e4aa")
        for card in (self.camera_card, self.hands_card, self.gesture_card, self.fps_card):
            cards.addWidget(card)
        root.addLayout(cards)

        content = QHBoxLayout(); content.setSpacing(14)
        preview_panel = Panel("Live camera preview")
        self.preview = CameraPreview(show_landmarks=True)
        self.preview.setMinimumHeight(310)
        preview_panel.layout_box.addWidget(self.preview, 1)
        content.addWidget(preview_panel, 7)

        side = QVBoxLayout(); side.setSpacing(14)
        state_panel = Panel("Tracking confidence")
        self.confidence_value = QLabel("—")
        self.confidence_value.setStyleSheet("font-size:26pt;font-weight:700;color:#55e4fa;")
        self.confidence_hint = QLabel("Confidence is computed from the detector's handedness score.")
        self.confidence_hint.setWordWrap(True); self.confidence_hint.setProperty("class", "Muted")
        self.active_mode = QLabel("Mode: monitor only")
        self.active_mode.setStyleSheet("color:#8ba3bb;font-weight:600;")
        state_panel.layout_box.addWidget(self.confidence_value)
        state_panel.layout_box.addWidget(self.confidence_hint)
        state_panel.layout_box.addSpacing(6)
        state_panel.layout_box.addWidget(self.active_mode)
        side.addWidget(state_panel, 1)

        system_panel = Panel("System")
        self.system_cpu = QLabel("CPU: checking…")
        self.system_gpu = QLabel("GPU: checking…")
        self.system_mem = QLabel("GPU memory: —")
        for label in (self.system_cpu, self.system_gpu, self.system_mem):
            label.setProperty("class", "Muted")
            system_panel.layout_box.addWidget(label)
        side.addWidget(system_panel, 1)
        content.addLayout(side, 3)
        root.addLayout(content, 1)
        self.update_system()

    def update_system(self) -> None:
        info = system_summary()
        self.system_cpu.setText(f"CPU: {info.get('cpu', '—')} · {info.get('cores', '—')} logical cores · {info.get('cpu_load', '—')}")
        self.system_gpu.setText(f"GPU: {info.get('gpu', 'Unavailable')}")
        self.system_mem.setText(f"GPU utilization / memory: {info.get('gpu_load', '—')} · {info.get('gpu_memory', '—')}")

    def set_status(self, text: str) -> None:
        self.preview.set_status(text)
        if "active" in text.lower():
            self.camera_card.set_value("ACTIVE", "Local camera stream")
        elif "off" in text.lower() or "stopped" in text.lower():
            self.camera_card.set_value("OFF", text[:35])
        else:
            self.camera_card.set_value("WAIT", text[:35])

    def set_frame(self, image, snapshot: Any) -> None:
        self.preview.set_frame(image, snapshot)
        hands = getattr(snapshot, "hands", ())
        self.hands_card.set_value(str(len(hands)), "One-hand" if len(hands) == 1 else "Dual-hand" if len(hands) > 1 else "Waiting for hands")
        self.gesture_card.set_value(getattr(snapshot, "active_gesture", "—").replace("_", " ").title(), "Validated gesture state")
        fps = float(getattr(snapshot, "fps", 0.0))
        self.fps_card.set_value(f"{fps:.1f}", "Measured camera processing FPS")
        confidence = float(getattr(snapshot, "confidence", 0.0))
        self.confidence_value.setText(f"{confidence:.0%}" if hands else "—")
        self.active_mode.setText("Mode: mouse control armed" if getattr(self, "mouse_armed", False) else "Mode: monitor only")

    def set_mouse_armed(self, armed: bool) -> None:
        self.mouse_armed = bool(armed)
        self.active_mode.setText("Mode: mouse control armed" if armed else "Mode: monitor only")
