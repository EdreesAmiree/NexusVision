"""Interactive 2D holographic effects field driven by live landmark movement."""
from __future__ import annotations
import math
from PySide6.QtCore import Qt, QTimer, QPointF, QRectF
from PySide6.QtGui import QColor, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QSlider, QVBoxLayout, QWidget
from ..graphics.effects import EffectsEngine
from .widgets import CameraPreview, Panel


class EffectsField(QWidget):
    def __init__(self,engine:EffectsEngine,parent=None):
        super().__init__(parent); self.engine=engine; self.setMinimumSize(330,260)
        self.timer=QTimer(self); self.timer.timeout.connect(self.update); self.timer.setInterval(16)
    def showEvent(self,event):
        super().showEvent(event)
        if not self.timer.isActive():self.timer.start()
    def hideEvent(self,event):
        self.timer.stop(); super().hideEvent(event)
    def paintEvent(self,event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.fillRect(self.rect(),QColor("#050a12"))
        rect=self.rect(); p.setPen(QPen(QColor(30,65,88,55),1))
        for x in range(0,rect.width(),32): p.drawLine(x,0,x,rect.height())
        for y in range(0,rect.height(),32): p.drawLine(0,y,rect.width(),y)
        for particle in self.engine.particles:
            x=particle.x*rect.width(); y=particle.y*rect.height(); alpha=int(235*max(0,min(1,particle.life)))
            color=QColor.fromHsvF(particle.hue,0.74,1.0,alpha/255)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(color); p.drawEllipse(QPointF(x,y),2.3,2.3)
        for x,y,radius,life in self.engine.waves:
            p.setPen(QPen(QColor(83,226,255,int(190*max(0,life))),2)); p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(QPointF(x*rect.width(),y*rect.height()),radius*rect.width(),radius*rect.width())
        p.setPen(QPen(QColor(45,205,232,130),1.1))
        previous={}
        for hand in getattr(self.parent(),"latest_hands",()) if self.parent() else ():
            x,y=hand.index_tip; center=QPointF(x*rect.width(),y*rect.height())
            gradient=QRadialGradient(center,35); gradient.setColorAt(0,QColor(39,220,247,180)); gradient.setColorAt(1,QColor(39,220,247,0))
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(gradient); p.drawEllipse(center,35,35)
            p.setBrush(QColor("#8ef5ff")); p.drawEllipse(center,4.5,4.5)
            p.setPen(QPen(QColor(55,205,235,90),1)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawEllipse(center,18,18)
        p.end()

class EffectsPage(QWidget):
    def __init__(self,engine:EffectsEngine,parent=None):
        super().__init__(parent); self.engine=engine; self.latest_hands=()
        root=QVBoxLayout(self); root.setContentsMargins(24,20,24,22); root.setSpacing(14)
        title=QLabel("Visual effects"); title.setProperty("class","Heading")
        sub=QLabel("Landmark-linked particle trails, pinch activation waves and a responsive holographic grid")
        sub.setProperty("class","Subheading"); root.addWidget(title); root.addWidget(sub)
        row=QHBoxLayout(); row.setSpacing(14)
        field_panel=Panel("Gesture-reactive field"); self.field=EffectsField(engine,self); field_panel.layout_box.addWidget(self.field,1); row.addWidget(field_panel,6)
        right=QVBoxLayout(); camera_panel=Panel("Live tracking overlay"); self.preview=CameraPreview(); camera_panel.layout_box.addWidget(self.preview,1); right.addWidget(camera_panel,1)
        controls=Panel("Effect intensity"); self.intensity=QSlider(Qt.Orientation.Horizontal); self.intensity.setRange(0,100); self.intensity.setValue(int(engine.intensity*100)); self.intensity.valueChanged.connect(self._set_intensity)
        self.count=QLabel("0 particles · waiting for movement"); self.count.setProperty("class","Muted")
        self.toggle=QPushButton("Effects enabled"); self.toggle.setCheckable(True); self.toggle.setChecked(True); self.toggle.clicked.connect(self._toggle)
        controls.layout_box.addWidget(self.intensity); controls.layout_box.addWidget(self.count); controls.layout_box.addWidget(self.toggle); right.addWidget(controls)
        row.addLayout(right,4); root.addLayout(row,1)
    def _set_intensity(self,value): self.engine.intensity=value/100
    def _toggle(self,checked): self.engine.enabled=checked; self.toggle.setText("Effects enabled" if checked else "Effects paused")
    def set_snapshot(self,image,snapshot):
        self.latest_hands=getattr(snapshot,"hands",()); self.preview.set_frame(image,snapshot); self.engine.update(snapshot)
        self.count.setText(f"{len(self.engine.particles)} particles · {len(self.engine.waves)} activation wave(s) · {len(self.latest_hands)} hand(s)")
