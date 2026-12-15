"""Scene gallery with 20 dedicated OpenGL models and hand-controlled orbit."""
from __future__ import annotations
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSlider, QVBoxLayout, QWidget
from ..graphics.renderer import SceneRenderer
from .widgets import Panel


class ScenePage(QWidget):
    def __init__(self, quality: int = 2, parent=None):
        super().__init__(parent)
        root=QVBoxLayout(self); root.setContentsMargins(24,20,24,22); root.setSpacing(12)
        title=QLabel("3D universe"); title.setProperty("class","Heading")
        sub=QLabel("20 procedural OpenGL scenes · hand pinch rotates · two hands orbit / zoom")
        sub.setProperty("class","Subheading")
        root.addWidget(title); root.addWidget(sub)
        controls=QHBoxLayout()
        self.scene_combo=QComboBox(); self.scene_combo.addItems(SceneRenderer.scene_names()); self.scene_combo.currentIndexChanged.connect(self._set_scene)
        self.quality=QSlider(Qt.Orientation.Horizontal); self.quality.setRange(1,3); self.quality.setValue(quality); self.quality.setMaximumWidth(150); self.quality.valueChanged.connect(self._quality_changed)
        self.quality_label=QLabel("Quality 2"); self.quality_label.setProperty("class","Muted")
        controls.addWidget(QLabel("Scene")); controls.addWidget(self.scene_combo,1); controls.addSpacing(18); controls.addWidget(self.quality_label); controls.addWidget(self.quality)
        root.addLayout(controls)
        panel=Panel(); panel.layout_box.setContentsMargins(2,2,2,2)
        self.renderer=SceneRenderer(quality=quality); panel.layout_box.addWidget(self.renderer,1)
        root.addWidget(panel,1)
        self.virtual_text=QLineEdit(); self.virtual_text.setPlaceholderText("Virtual Keyboard scene: pinch a spatial key to enter text here (stays in NEXUS)")
        clear_text=QPushButton("Clear field"); clear_text.clicked.connect(self.virtual_text.clear)
        keyboard_row=QHBoxLayout(); keyboard_row.addWidget(self.virtual_text,1); keyboard_row.addWidget(clear_text); root.addLayout(keyboard_row)
        self.renderer.virtual_key_selected.connect(self._virtual_key)
        footer=QLabel("Click-drag or use a visible index-thumb pinch to rotate. Two hands orbit and zoom. The virtual keyboard only types into this local field.")
        footer.setProperty("class","Muted"); root.addWidget(footer)
    def _set_scene(self,index): self.renderer.set_scene(index)
    def _virtual_key(self,key):
        if key == "SPACE": self.virtual_text.insert(" ")
        elif key == "BACKSPACE":
            text=self.virtual_text.text(); self.virtual_text.setText(text[:-1])
        elif key == "SHIFT": pass
        else: self.virtual_text.insert(key.lower())
    def _quality_changed(self,value):
        self.quality_label.setText(f"Quality {value}"); self.renderer.set_quality(value)
    def set_snapshot(self,snapshot): self.renderer.update_tracking(snapshot)
    def set_scene_index(self,index):
        self.scene_combo.setCurrentIndex(index)
