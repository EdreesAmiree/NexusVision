"""Persistent camera, tracking, input, drawing and rendering preferences."""
from __future__ import annotations
from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QHBoxLayout, QLabel,
                               QPushButton, QScrollArea, QSlider, QSpinBox, QVBoxLayout, QWidget)
from ..config import Settings
from .widgets import Panel


class SettingsPage(QWidget):
    settingsApplied=Signal()
    def __init__(self,settings:Settings,parent=None):
        super().__init__(parent); self.settings=settings
        root=QVBoxLayout(self); root.setContentsMargins(24,20,24,22); root.setSpacing(14)
        title=QLabel("Settings"); title.setProperty("class","Heading")
        sub=QLabel("Changes are written to the per-user NEXUS settings file. Mouse input stays disarmed on startup.")
        sub.setProperty("class","Subheading"); root.addWidget(title); root.addWidget(sub)
        scroll=QScrollArea(); scroll.setWidgetResizable(True); body=QWidget(); col=QVBoxLayout(body); col.setSpacing(12)
        camera=Panel("Camera & tracking"); form=QFormLayout(); form.setVerticalSpacing(11)
        self.camera_index=QSpinBox(); self.camera_index.setRange(0,32); self.camera_index.setValue(settings.camera_index)
        self.resolution=QComboBox(); self.resolution.addItems(["640 × 480","1280 × 720","1920 × 1080"]); self.resolution.setCurrentText(f"{settings.camera_width} × {settings.camera_height}")
        self.target_fps=QSpinBox(); self.target_fps.setRange(5,60); self.target_fps.setValue(settings.target_processing_fps)
        self.mirror=QCheckBox("Mirror preview and control coordinates"); self.mirror.setChecked(settings.mirror_camera)
        self.landmarks=QCheckBox("Draw hand skeleton and landmarks"); self.landmarks.setChecked(settings.show_landmarks)
        self.track_sensitivity=self._slider(25,250,int(settings.tracking_sensitivity*100),"×")
        self.smoothing=self._slider(1,100,int(settings.smoothing_beta*1000)," β")
        self.gesture_frames=QSpinBox(); self.gesture_frames.setRange(1,12); self.gesture_frames.setValue(settings.gesture_min_frames)
        self.pinch_enter=QSlider(Qt.Orientation.Horizontal); self.pinch_enter.setRange(12,70); self.pinch_enter.setValue(round(settings.pinch_enter_ratio*100))
        self.pinch_exit=QSlider(Qt.Orientation.Horizontal); self.pinch_exit.setRange(16,100); self.pinch_exit.setValue(round(settings.pinch_exit_ratio*100))
        self.pinch_enter.valueChanged.connect(lambda value:self.pinch_exit.setMinimum(min(96,value+4)))
        form.addRow("Camera device index",self.camera_index); form.addRow("Resolution",self.resolution); form.addRow("Processing FPS cap",self.target_fps); form.addRow("",self.mirror); form.addRow("",self.landmarks)
        form.addRow("Tracking sensitivity",self.track_sensitivity); form.addRow("Adaptive smoothing beta",self.smoothing); form.addRow("Gesture validation frames",self.gesture_frames)
        form.addRow("Pinch engage threshold",self.pinch_enter); form.addRow("Pinch release threshold",self.pinch_exit)
        camera.layout_box.addLayout(form); col.addWidget(camera)
        control=Panel("Desktop control & drawing"); f2=QFormLayout()
        self.mouse_sensitivity=self._slider(20,300,int(settings.mouse_sensitivity*100),"×")
        self.dead_zone=self._slider(0,100,int(settings.mouse_dead_zone*1000)," px")
        self.drag_hold=QSlider(Qt.Orientation.Horizontal); self.drag_hold.setRange(20,120); self.drag_hold.setValue(int(settings.drag_hold_seconds*100)); self.drag_hold_label=QLabel(f"{settings.drag_hold_seconds:.2f} s"); self.drag_hold.valueChanged.connect(lambda v:self.drag_hold_label.setText(f"{v/100:.2f} s"))
        self.click_cooldown=QSlider(Qt.Orientation.Horizontal); self.click_cooldown.setRange(5,100); self.click_cooldown.setValue(int(settings.click_cooldown_seconds*100)); self.click_label=QLabel(f"{settings.click_cooldown_seconds:.2f} s"); self.click_cooldown.valueChanged.connect(lambda v:self.click_label.setText(f"{v/100:.2f} s"))
        self.brush=QSlider(Qt.Orientation.Horizontal); self.brush.setRange(1,80); self.brush.setValue(settings.brush_size); self.brush_label=QLabel(str(settings.brush_size)); self.brush.valueChanged.connect(lambda v:self.brush_label.setText(str(v)))
        self.auto_shape=QCheckBox("Correct confident freehand shapes"); self.auto_shape.setChecked(settings.auto_shape_correction)
        self.neon=QCheckBox("Enable neon drawing glow"); self.neon.setChecked(settings.neon_drawing)
        f2.addRow("Mouse sensitivity",self.mouse_sensitivity); f2.addRow("Pointer dead zone (normalized ×1000)",self.dead_zone); f2.addRow("Pinch hold for drag",self._with_label(self.drag_hold,self.drag_hold_label)); f2.addRow("Click cooldown",self._with_label(self.click_cooldown,self.click_label)); f2.addRow("Brush size",self._with_label(self.brush,self.brush_label)); f2.addRow("",self.auto_shape); f2.addRow("",self.neon)
        control.layout_box.addLayout(f2); col.addWidget(control)
        render=Panel("Rendering & effects"); f3=QFormLayout()
        self.quality=QComboBox(); self.quality.addItems(["Low · 1","Balanced · 2","High · 3"]); self.quality.setCurrentIndex(settings.render_quality-1)
        self.intensity=self._slider(0,100,int(settings.effects_intensity*100)," %")
        f3.addRow("3D scene quality",self.quality); f3.addRow("Visual effect intensity",self.intensity); render.layout_box.addLayout(f3); col.addWidget(render)
        col.addStretch(1); scroll.setWidget(body); root.addWidget(scroll,1)
        bottom=QHBoxLayout(); self.save_button=QPushButton("Save & apply settings"); self.save_button.setObjectName("PrimaryButton"); self.save_button.clicked.connect(self.save_settings)
        self.status=QLabel(""); self.status.setProperty("class","Muted"); bottom.addWidget(self.save_button); bottom.addWidget(self.status,1); root.addLayout(bottom)

    @staticmethod
    def _slider(minimum,maximum,value,suffix):
        slider=QSlider(Qt.Orientation.Horizontal); slider.setRange(minimum,maximum); slider.setValue(value); slider.setMinimumWidth(150); slider.setToolTip(f"Value: {value}{suffix}"); return slider
    @staticmethod
    def _with_label(widget,label):
        row=QHBoxLayout(); row.addWidget(widget,1); row.addWidget(label); container=QWidget(); container.setLayout(row); return container

    def save_settings(self):
        self.settings.camera_index=self.camera_index.value()
        width,height=map(int,self.resolution.currentText().replace("×","x").split("x")); self.settings.camera_width=width; self.settings.camera_height=height
        self.settings.target_processing_fps=self.target_fps.value()
        self.settings.mirror_camera=self.mirror.isChecked(); self.settings.show_landmarks=self.landmarks.isChecked()
        self.settings.tracking_sensitivity=self.track_sensitivity.value()/100
        self.settings.smoothing_beta=self.smoothing.value()/1000
        self.settings.gesture_min_frames=self.gesture_frames.value()
        self.settings.pinch_enter_ratio=self.pinch_enter.value()/100
        self.settings.pinch_exit_ratio=self.pinch_exit.value()/100
        self.settings.mouse_sensitivity=self.mouse_sensitivity.value()/100
        self.settings.mouse_dead_zone=self.dead_zone.value()/1000
        self.settings.drag_hold_seconds=self.drag_hold.value()/100
        self.settings.click_cooldown_seconds=self.click_cooldown.value()/100
        self.settings.brush_size=self.brush.value(); self.settings.auto_shape_correction=self.auto_shape.isChecked(); self.settings.neon_drawing=self.neon.isChecked()
        self.settings.render_quality=self.quality.currentIndex()+1; self.settings.effects_intensity=self.intensity.value()/100
        self.settings.validate(); self.settings.save()
        self.status.setText("Saved. Restart the camera to apply capture settings.")
        self.settingsApplied.emit()
