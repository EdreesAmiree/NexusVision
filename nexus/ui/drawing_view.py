"""Gesture-controlled drawing studio with smooth strokes, tools and PNG export."""
from __future__ import annotations
import math
from PySide6.QtCore import Qt, QPointF, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QLinearGradient, QMouseEvent
from PySide6.QtWidgets import (QColorDialog, QComboBox, QFileDialog, QHBoxLayout, QLabel,
                               QMessageBox, QPushButton, QSlider, QVBoxLayout, QWidget)
from ..config import Settings
from ..drawing.drawing_engine import DrawingEngine, Stroke
from ..drawing.export import export_png
from .widgets import Panel


class DrawingCanvas(QWidget):
    def __init__(self,engine:DrawingEngine,parent=None):
        super().__init__(parent); self.engine=engine; self.setMinimumSize(520,360); self.setMouseTracking(True); self._mouse_down=False
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
    def _point(self,stroke:Stroke,index:int):
        x,y=stroke.points[index]; return QPointF(x,y)
    def _path(self,stroke:Stroke):
        path=QPainterPath()
        if not stroke.points:return path
        path.moveTo(*stroke.points[0])
        if len(stroke.points)==2:
            path.lineTo(*stroke.points[1]); return path
        for i in range(1,len(stroke.points)-1):
            p=stroke.points[i]; nextp=stroke.points[i+1]; mid=((p[0]+nextp[0])*.5,(p[1]+nextp[1])*.5)
            path.quadTo(QPointF(*p),QPointF(*mid))
        path.lineTo(*stroke.points[-1]); return path
    def paintEvent(self,event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing)
        grad=QLinearGradient(0,0,self.width(),self.height()); grad.setColorAt(0,QColor("#08111d")); grad.setColorAt(1,QColor("#0b1624")); p.fillRect(self.rect(),grad)
        p.setPen(QPen(QColor(34,65,88,55),1))
        for x in range(0,self.width(),32): p.drawLine(x,0,x,self.height())
        for y in range(0,self.height(),32): p.drawLine(0,y,self.width(),y)
        p.setPen(QPen(QColor("#263c50"),1)); p.setBrush(Qt.BrushStyle.NoBrush); p.drawRoundedRect(self.rect().adjusted(1,1,-2,-2),12,12)
        for stroke in self.engine.all_strokes():
            if not stroke.points:continue
            path=self._path(stroke); color=QColor(stroke.color)
            if stroke.glow:
                glow=QColor(color); glow.setAlpha(38); p.setPen(QPen(glow,stroke.width*3.4,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin)); p.drawPath(path)
                glow.setAlpha(75); p.setPen(QPen(glow,stroke.width*1.8,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin)); p.drawPath(path)
            p.setPen(QPen(color,stroke.width,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin)); p.drawPath(path)
        p.end()
    def mousePressEvent(self,event:QMouseEvent):
        if event.button()==Qt.MouseButton.LeftButton:
            self._mouse_down=True; pos=event.position(); self.engine.begin_stroke(-1,(pos.x(),pos.y()),tool="pen"); self.update()
    def mouseMoveEvent(self,event:QMouseEvent):
        if self._mouse_down:
            pos=event.position(); self.engine.add_point(-1,(pos.x(),pos.y())); self.update()
    def mouseReleaseEvent(self,event:QMouseEvent):
        if event.button()==Qt.MouseButton.LeftButton and self._mouse_down:
            self._mouse_down=False; self.engine.end_stroke(-1); self.update()


class DrawingPage(QWidget):
    def __init__(self,settings:Settings,parent=None):
        super().__init__(parent); self.settings=settings
        self.engine=DrawingEngine(settings.drawing_color,settings.brush_size,settings.auto_shape_correction,settings.neon_drawing)
        self._active_ids=set(); self._hand_colors={}
        root=QVBoxLayout(self); root.setContentsMargins(24,18,24,20); root.setSpacing(10)
        head=QHBoxLayout(); title=QLabel("Drawing studio"); title.setProperty("class","Heading")
        self.status=QLabel("Pinch thumb + index to draw · release to lift the pen"); self.status.setProperty("class","Subheading")
        head.addWidget(title); head.addStretch(1); head.addWidget(self.status); root.addLayout(head)
        bar=Panel("Tool palette"); controls=QHBoxLayout(); controls.setSpacing(7)
        self.tool=QComboBox(); self.tool.addItems(["Freehand pen","Eraser","Line","Circle / ellipse","Rectangle","Triangle","Arrow"])
        self.tool.currentIndexChanged.connect(self._tool_changed)
        controls.addWidget(QLabel("Tool")); controls.addWidget(self.tool)
        self.color_buttons=[]
        for color in ("#eaf7ff","#ff536d","#60ed9c","#4a9cff","#32e6ff","#b577ff","#ffe36e","#ff9d4d"):
            button=QPushButton("●"); button.setFixedWidth(34); button.setStyleSheet(f"color:{color};font-size:15pt;padding:3px;border:1px solid #2b4055;")
            button.clicked.connect(lambda checked=False,c=color:self._set_color(c)); self.color_buttons.append(button); controls.addWidget(button)
        self.custom=QPushButton("Custom color"); self.custom.clicked.connect(self._choose_color); controls.addWidget(self.custom)
        self.brush=QSlider(Qt.Orientation.Horizontal); self.brush.setRange(1,50); self.brush.setValue(settings.brush_size); self.brush.setMaximumWidth(130); self.brush.valueChanged.connect(self._set_width)
        self.brush_label=QLabel(str(settings.brush_size)); controls.addWidget(QLabel("Size")); controls.addWidget(self.brush); controls.addWidget(self.brush_label)
        self.auto=QPushButton("Auto-shape"); self.auto.setCheckable(True); self.auto.setChecked(settings.auto_shape_correction); self.auto.clicked.connect(self._set_auto)
        self.neon=QPushButton("Neon glow"); self.neon.setCheckable(True); self.neon.setChecked(settings.neon_drawing); self.neon.clicked.connect(self._set_neon)
        controls.addWidget(self.auto); controls.addWidget(self.neon)
        for label,fn in (("Undo",self.undo),("Redo",self.redo),("Clear",self.clear),("Export PNG",self.export)):
            button=QPushButton(label); button.clicked.connect(fn); controls.addWidget(button)
        bar.layout_box.addLayout(controls); root.addWidget(bar)
        canvas_panel=Panel(); canvas_panel.layout_box.setContentsMargins(5,5,5,5)
        self.canvas=DrawingCanvas(self.engine); canvas_panel.layout_box.addWidget(self.canvas,1); root.addWidget(canvas_panel,1)
        self._tool_name="pen"

    def _set_color(self,color): self.engine.color=color; self.settings.drawing_color=color
    def _choose_color(self):
        color=QColorDialog.getColor(QColor(self.engine.color),self,"Choose pen color")
        if color.isValid(): self._set_color(color.name())
    def _set_width(self,value): self.engine.width=float(value); self.settings.brush_size=value; self.brush_label.setText(str(value))
    def _set_auto(self,value): self.engine.auto_shape=bool(value); self.settings.auto_shape_correction=bool(value)
    def _set_neon(self,value): self.engine.neon=bool(value); self.settings.neon_drawing=bool(value)
    def _tool_changed(self,index): self._tool_name={0:"pen",1:"eraser",2:"line",3:"circle",4:"rectangle",5:"triangle",6:"arrow"}[index]
    def undo(self): self.engine.undo(); self.canvas.update()
    def redo(self): self.engine.redo(); self.canvas.update()
    def clear(self):
        if QMessageBox.question(self,"Clear drawing","Clear the entire canvas?",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)==QMessageBox.StandardButton.Yes:
            self.engine.clear(); self.canvas.update()
    def export(self):
        path,_=QFileDialog.getSaveFileName(self,"Export drawing",str(__import__('pathlib').Path.home()/"nexus-drawing.png"),"PNG image (*.png)")
        if not path:return
        if not path.lower().endswith(".png"):path+=".png"
        try:
            export_png(self.engine.all_strokes(),path,self.canvas.width(),self.canvas.height(),background="#08111d")
            self.status.setText(f"Exported {path}")
        except Exception as exc: QMessageBox.warning(self,"Export failed",str(exc))
    def finish_active_strokes(self):
        for track_id in tuple(self._active_ids):
            self.engine.end_stroke(track_id)
        self._active_ids.clear()
        self.canvas.update()

    def set_snapshot(self,snapshot):
        hands=getattr(snapshot,"hands",())
        current=set()
        for index,hand in enumerate(hands):
            current.add(hand.track_id)
            if hand.track_id not in self._hand_colors:
                self._hand_colors[hand.track_id]=self.engine.color if index==0 else "#b577ff"
            drawing=hand.stable_gesture=="pinch_index"
            x=hand.index_tip[0]*self.canvas.width(); y=hand.index_tip[1]*self.canvas.height()
            if drawing:
                if hand.track_id not in self._active_ids:
                    self.engine.begin_stroke(hand.track_id,(x,y),color=self._hand_colors[hand.track_id],tool=self._tool_name)
                    self._active_ids.add(hand.track_id)
                else:self.engine.add_point(hand.track_id,(x,y))
            elif hand.track_id in self._active_ids:
                stroke=self.engine.end_stroke(hand.track_id); self._active_ids.discard(hand.track_id)
                if stroke and stroke.recognized_shape:self.status.setText(f"Shape corrected: {stroke.recognized_shape}")
            if drawing:self.status.setText("Two-hand drawing active" if len(self._active_ids)>1 else f"Drawing · track {hand.track_id}")
        lost=self._active_ids-current
        for track_id in lost:self.engine.end_stroke(track_id); self._active_ids.discard(track_id)
        self.canvas.update()
