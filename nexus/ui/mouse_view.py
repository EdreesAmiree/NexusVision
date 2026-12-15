"""Dedicated mouse-control page, safety controls and two-point boundary calibration."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
                               QWidget, QProgressBar, QMessageBox)

from ..config import Settings
from ..core.calibration import ScreenCalibration
from ..control.mouse_controller import MouseController
from .widgets import Panel


class CalibrationDialog(QDialog):
    def __init__(self, current_bounds, invert_x, invert_y, apply_callback, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Screen boundary calibration")
        self.setMinimumWidth(430)
        self.setModal(True)
        self.apply_callback = apply_callback
        self.bounds = current_bounds
        self.invert_x = bool(invert_x); self.invert_y = bool(invert_y)
        self.current_tip = None
        self.samples = []
        root=QVBoxLayout(self)
        title=QLabel("Calibrate cursor workspace"); title.setStyleSheet("font-size:16pt;font-weight:700;color:#eaf7ff;")
        help_label=QLabel("Stand comfortably in view. Move your index fingertip to the camera position that corresponds to the top-left edge of your usable screen, then capture. Repeat for bottom-right. The mapping is clamped to the desktop.")
        help_label.setWordWrap(True); help_label.setProperty("class","Muted")
        self.position=QLabel("Waiting for a tracked hand…"); self.position.setStyleSheet("color:#49def2;font-size:12pt;")
        self.step=QLabel("1 of 2 · Top-left screen edge")
        self.capture=QPushButton("Capture top-left")
        self.capture.setObjectName("PrimaryButton")
        self.capture.clicked.connect(self.capture_point)
        self.cancel=QPushButton("Cancel"); self.cancel.clicked.connect(self.reject)
        buttons=QHBoxLayout(); buttons.addWidget(self.cancel); buttons.addStretch(1); buttons.addWidget(self.capture)
        root.addWidget(title); root.addWidget(help_label); root.addSpacing(10); root.addWidget(self.position); root.addWidget(self.step); root.addLayout(buttons)

    def set_snapshot(self,snapshot):
        hands=getattr(snapshot,"hands",())
        if hands:
            hand=max(hands,key=lambda h:h.confidence)
            self.current_tip=hand.index_tip
            self.position.setText(f"Live fingertip: x {self.current_tip[0]:.3f} · y {self.current_tip[1]:.3f}")
        else:
            self.current_tip=None
            self.position.setText("No hand visible — present a hand to the camera.")

    def capture_point(self):
        if self.current_tip is None:
            QMessageBox.information(self,"No tracked hand","Wait for the camera to detect a hand before capturing.")
            return
        self.samples.append(self.current_tip)
        if len(self.samples)==1:
            self.step.setText("2 of 2 · Bottom-right screen edge")
            self.capture.setText("Capture bottom-right")
            return
        (x0,y0),(x1,y1)=self.samples
        self.invert_x = x1 < x0
        self.invert_y = y1 < y0
        x_min,x_max=sorted((x0,x1)); y_min,y_max=sorted((y0,y1))
        if x_max-x_min<0.12 or y_max-y_min<0.12:
            self.samples.clear()
            self.step.setText("Points were too close. Capture the top-left and bottom-right edges again.")
            self.capture.setText("Capture top-left")
            return
        bounds=[max(0.,x_min),max(0.,y_min),min(1.,x_max),min(1.,y_max)]
        self.apply_callback(bounds,self.invert_x,self.invert_y)
        self.accept()


class MousePage(QWidget):
    def __init__(self, controller: MouseController, settings: Settings, parent=None):
        super().__init__(parent)
        self.controller=controller; self.settings=settings; self.dialog=None
        root=QVBoxLayout(self); root.setContentsMargins(24,20,24,22); root.setSpacing(15)
        title=QLabel("Mouse control"); title.setProperty("class","Heading")
        sub=QLabel("Opt-in desktop input · pinch actions are debounced · lost tracking always releases buttons")
        sub.setProperty("class","Subheading")
        root.addWidget(title); root.addWidget(sub)
        row=QHBoxLayout(); row.setSpacing(14)
        mode=Panel("Control state")
        self.state=QLabel("DISARMED"); self.state.setStyleSheet("font-size:20pt;font-weight:700;color:#9aafc3;")
        self.message=QLabel("Mouse control is off. Arm explicitly to enable simulated input."); self.message.setWordWrap(True); self.message.setProperty("class","Muted")
        self.cursor_label=QLabel("Cursor preview: —"); self.cursor_label.setStyleSheet("color:#48d9ef;font-size:10pt;font-weight:600;")
        self.arm_button=QPushButton("Arm mouse control"); self.arm_button.setObjectName("PrimaryButton"); self.arm_button.clicked.connect(self.arm)
        self.disarm_button=QPushButton("Disarm"); self.disarm_button.clicked.connect(lambda:self.controller.disarm("Disarmed from Mouse Control"))
        self.emergency_button=QPushButton("Emergency stop  ·  Ctrl+Alt+Shift+X"); self.emergency_button.setObjectName("DangerButton"); self.emergency_button.clicked.connect(self.controller.emergency_stop)
        mode.layout_box.addWidget(self.state); mode.layout_box.addWidget(self.message); mode.layout_box.addWidget(self.cursor_label); mode.layout_box.addSpacing(8)
        buttons=QHBoxLayout(); buttons.addWidget(self.arm_button); buttons.addWidget(self.disarm_button)
        mode.layout_box.addLayout(buttons); mode.layout_box.addWidget(self.emergency_button); row.addWidget(mode,6)
        gestures=Panel("Control gestures")
        for text in ("Index point  ·  move cursor", "Thumb + index pinch  ·  left click", "Hold index pinch  ·  drag", "Thumb + middle pinch  ·  right click", "Two fingers + vertical motion  ·  scroll", "Open palm  ·  pause cursor", "Sustained fist  ·  lock input"):
            label=QLabel("•  "+text); label.setWordWrap(True); label.setStyleSheet("color:#adc1d4;padding:3px 0;"); gestures.layout_box.addWidget(label)
        row.addWidget(gestures,5); root.addLayout(row)
        calibration=Panel("Cursor workspace")
        self.bounds_label=QLabel(self._bounds_text()); self.bounds_label.setProperty("class","Muted")
        self.calibrate_button=QPushButton("Calibrate screen boundaries"); self.calibrate_button.clicked.connect(self.open_calibration)
        calibration.layout_box.addWidget(self.bounds_label); calibration.layout_box.addWidget(self.calibrate_button)
        root.addWidget(calibration); root.addStretch(1)

    def _bounds_text(self):
        b=self.settings.screen_bounds
        return f"Normalized camera bounds: x {b[0]:.2f}–{b[2]:.2f} · y {b[1]:.2f}–{b[3]:.2f}"

    def arm(self):
        try:
            self.controller.arm()
            self.settings.mouse_control_enabled=True
            self.state.setText("ARMED"); self.state.setStyleSheet("font-size:20pt;font-weight:700;color:#57e2b1;")
            self.message.setText("Input is enabled. Point with index finger; open palm pauses. Hold Ctrl+Alt+Shift+X for an immediate emergency stop.")
        except Exception as exc:
            QMessageBox.warning(self,"Could not arm mouse control",str(exc))

    def open_calibration(self):
        self.dialog=CalibrationDialog(self.settings.screen_bounds,self.settings.screen_invert_x,
                                     self.settings.screen_invert_y,self.apply_bounds,self)
        self.dialog.show()

    def apply_bounds(self,bounds,invert_x=False,invert_y=False):
        self.settings.screen_bounds=list(bounds)
        self.settings.screen_invert_x=bool(invert_x); self.settings.screen_invert_y=bool(invert_y)
        self.controller.set_calibration(ScreenCalibration.from_bounds(bounds,self.settings.mouse_sensitivity,
                                                                      self.settings.mouse_dead_zone,invert_x,invert_y))
        self.bounds_label.setText(self._bounds_text())
        self.settings.save()

    def set_paused(self):
        self.message.setText("Desktop input is paused while Drawing Studio, Gesture Studio, the launcher, or the 3D Universe owns hand gestures.")

    def set_snapshot(self,snapshot):
        self.controller.process(snapshot)
        if self.dialog and self.dialog.isVisible(): self.dialog.set_snapshot(snapshot)
        status=self.controller.status
        self.message.setText(status.gesture)
        self.cursor_label.setText(f"Cursor preview: {status.cursor[0]}, {status.cursor[1]}" if status.cursor else "Cursor preview: waiting for a pointing gesture")
        if status.locked:
            self.state.setText("LOCKED"); self.state.setStyleSheet("font-size:20pt;font-weight:700;color:#ff8397;")
        elif status.enabled:
            self.state.setText("ARMED"); self.state.setStyleSheet("font-size:20pt;font-weight:700;color:#57e2b1;")
        else:
            self.state.setText("DISARMED"); self.state.setStyleSheet("font-size:20pt;font-weight:700;color:#9aafc3;")
