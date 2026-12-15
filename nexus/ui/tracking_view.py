"""Live tracking diagnostics: annotated camera, per-hand joints and gestures."""
from __future__ import annotations
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget
from .widgets import CameraPreview, Panel


class TrackingPage(QWidget):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        root=QVBoxLayout(self); root.setContentsMargins(24,20,24,22); root.setSpacing(14)
        title=QLabel("Live tracking"); title.setProperty("class","Heading")
        sub=QLabel("21 landmarks per hand · temporal gesture validation · confidence-gated features")
        sub.setProperty("class","Subheading")
        root.addWidget(title); root.addWidget(sub)
        row=QHBoxLayout(); row.setSpacing(14)
        camera=Panel("Tracked camera feed")
        self.preview=CameraPreview(show_landmarks=True); self.preview.setMinimumSize(560,420)
        camera.layout_box.addWidget(self.preview,1); row.addWidget(camera,7)
        details=Panel("Hand diagnostics"); self.details=QVBoxLayout(); details.layout_box.addLayout(self.details); details.layout_box.addStretch(1)
        row.addWidget(details,3); root.addLayout(row,1)
        self.status_label=QLabel("Start the camera to inspect the tracker."); self.status_label.setProperty("class","Muted")
        root.addWidget(self.status_label)
        self._labels=[]

    def set_status(self,text:str)->None:
        self.preview.set_status(text); self.status_label.setText(text)

    def set_frame(self,image,snapshot)->None:
        self.preview.set_frame(image,snapshot)
        for label in self._labels:
            self.details.removeWidget(label); label.deleteLater()
        self._labels=[]
        hands=getattr(snapshot,"hands",())
        if not hands:
            self.status_label.setText("No hands detected — present one or both hands to the webcam.")
            return
        for hand in hands:
            title=QLabel(f"{hand.handedness.upper()} · track {hand.track_id} · {hand.confidence:.0%} confidence")
            title.setStyleSheet("font-size:11pt;font-weight:700;color:#54dff4;")
            fingers="  ".join(f"{name} {'●' if value else '○'}" for name,value in zip(("Thumb","Index","Middle","Ring","Pinky"),hand.fingers))
            finger_label=QLabel(fingers); finger_label.setWordWrap(True); finger_label.setStyleSheet("color:#a9bdd0;")
            gesture=QLabel(f"Gesture: {hand.stable_gesture.replace('_',' ').title()}\nPalm angle: {hand.palm_angle:+.2f} rad\nIndex pinch: {'active' if hand.pinch_index else 'off'} · Middle pinch: {'active' if hand.pinch_middle else 'off'}")
            gesture.setStyleSheet("color:#dceaf8;line-height:1.6;")
            for widget in (title,finger_label,gesture): self.details.addWidget(widget); self._labels.append(widget)
            self.details.addSpacing(14)
        self.status_label.setText(f"{len(hands)} tracked hand(s) · {getattr(snapshot,'active_gesture','—')} · {getattr(snapshot,'fps',0):.1f} FPS")
