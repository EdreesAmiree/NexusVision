"""Gesture Studio for validated mappings and live recognition inspection."""
from __future__ import annotations
from PySide6.QtCore import Signal, Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QHBoxLayout, QLabel, QMessageBox,
                               QPushButton, QScrollArea, QVBoxLayout, QWidget, QFrame)
from ..config import Settings
from ..core.gesture_registry import BUILTIN_GESTURES, SAFE_ACTIONS, GestureRegistry
from .widgets import Panel


class GesturePage(QWidget):
    mappingsChanged=Signal(dict)
    def __init__(self, settings: Settings, parent=None):
        super().__init__(parent); self.settings=settings; self.registry=GestureRegistry(settings.gesture_mappings)
        root=QVBoxLayout(self); root.setContentsMargins(24,20,24,22); root.setSpacing(14)
        title=QLabel("Gesture studio"); title.setProperty("class","Heading")
        sub=QLabel("Temporal validation prevents single-frame commands. Mappings are inert until handled by an approved action."); sub.setProperty("class","Subheading")
        root.addWidget(title); root.addWidget(sub)
        row=QHBoxLayout(); row.setSpacing(14)
        live=Panel("Live recognition")
        self.live_gesture=QLabel("Tracking lost"); self.live_gesture.setStyleSheet("font-size:22pt;font-weight:700;color:#5ce4f5;")
        self.live_detail=QLabel("Start the webcam to inspect gestures."); self.live_detail.setWordWrap(True); self.live_detail.setProperty("class","Muted")
        self.event_label=QLabel("Recent event: —"); self.event_label.setStyleSheet("color:#b7c6d8;")
        live.layout_box.addWidget(self.live_gesture); live.layout_box.addWidget(self.live_detail); live.layout_box.addWidget(self.event_label); live.layout_box.addStretch(1)
        row.addWidget(live,4)
        map_panel=Panel("Gesture → approved action")
        self.allow_shortcuts=QCheckBox("Allow mapped keyboard shortcuts (explicit opt-in)")
        self.allow_shortcuts.setChecked(settings.keyboard_shortcuts_enabled)
        map_panel.layout_box.addWidget(self.allow_shortcuts)
        custom_row=QHBoxLayout(); self.custom_fingers={}
        for key,label in (("thumb","T"),("index","I"),("middle","M"),("ring","R"),("pinky","P")):
            check=QCheckBox(label); check.setToolTip(key.title()); self.custom_fingers[key]=check; custom_row.addWidget(check)
        self.custom_action=QComboBox(); self.custom_action.addItems(SAFE_ACTIONS)
        add_combo=QPushButton("Add finger combination"); add_combo.clicked.connect(self.add_custom_combination)
        custom_row.addWidget(self.custom_action,1); custom_row.addWidget(add_combo)
        map_panel.layout_box.addLayout(custom_row)
        self.custom_status=QLabel("Create a custom finger combination and assign a safe action."); self.custom_status.setProperty("class","Muted")
        map_panel.layout_box.addWidget(self.custom_status)
        scroll=QScrollArea(); scroll.setWidgetResizable(True)
        body=QWidget(); self.rows=QVBoxLayout(body); self.rows.setSpacing(5)
        self.combos={}
        configured=settings.gesture_mappings or {}
        for gesture in BUILTIN_GESTURES:
            line=QHBoxLayout(); label=QLabel(gesture.replace("_"," ").title()); label.setMinimumWidth(170)
            combo=QComboBox(); combo.addItems(SAFE_ACTIONS); combo.setCurrentText(configured.get(gesture,"none"))
            self.combos[gesture]=combo; line.addWidget(label); line.addWidget(combo,1); self.rows.addLayout(line)
        self.rows.addStretch(1)
        for gesture,action in configured.items():
            if gesture not in self.combos:self._insert_mapping_row(gesture,action)
        scroll.setWidget(body); map_panel.layout_box.addWidget(scroll,1)
        self.save_button=QPushButton("Save gesture mappings"); self.save_button.setObjectName("PrimaryButton"); self.save_button.clicked.connect(self.save_mappings)
        map_panel.layout_box.addWidget(self.save_button); row.addWidget(map_panel,6)
        root.addLayout(row,1)

    def _insert_mapping_row(self,gesture,action="none"):
        if gesture in self.combos:
            if action in SAFE_ACTIONS:self.combos[gesture].setCurrentText(action)
            return
        line=QHBoxLayout(); label=QLabel(gesture.replace("_"," ").title()); label.setMinimumWidth(170)
        combo=QComboBox(); combo.addItems(SAFE_ACTIONS); combo.setCurrentText(action if action in SAFE_ACTIONS else "none")
        self.combos[gesture]=combo; line.addWidget(label); line.addWidget(combo,1)
        self.rows.insertLayout(max(0,self.rows.count()-1),line)

    def add_custom_combination(self):
        selected=[name for name,check in self.custom_fingers.items() if check.isChecked()]
        if not selected:
            QMessageBox.information(self,"Choose fingers","Select at least one extended finger to create a gesture combination.")
            return
        canonical={("index",):"one_finger",("index","middle"):"two_fingers",
                   ("index","middle","ring"):"three_fingers",
                   ("thumb","index","middle","ring"):"four_fingers",
                   ("index","middle","ring","pinky"):"four_fingers",
                   ("thumb","index","middle","ring","pinky"):"open_palm"}
        gesture=canonical.get(tuple(selected),"combo_"+"_".join(selected))
        self._insert_mapping_row(gesture,self.custom_action.currentText())
        for check in self.custom_fingers.values():check.setChecked(False)
        self.custom_status.setText(f"Added {gesture.replace('_',' ')}. It activates only after temporal validation.")

    def set_snapshot(self,snapshot):
        self.live_gesture.setText(getattr(snapshot,"active_gesture","Tracking lost"))
        hands=getattr(snapshot,"hands",())
        if hands:
            parts=[]
            for h in hands:
                parts.append(f"{h.handedness} · {h.stable_gesture.replace('_',' ')} · {h.confidence:.0%}")
            self.live_detail.setText("\n".join(parts))
        else: self.live_detail.setText("No detected hands. Gesture confidence is detector-derived.")
        events=getattr(snapshot,"events",())
        if events: self.event_label.setText("Recent event: "+", ".join(events))

    def save_mappings(self):
        mappings={gesture:combo.currentText() for gesture,combo in self.combos.items() if combo.currentText()!="none"}
        self.registry=GestureRegistry(mappings); self.settings.gesture_mappings=mappings
        self.settings.keyboard_shortcuts_enabled=self.allow_shortcuts.isChecked(); self.settings.save()
        self.mappingsChanged.emit(mappings)
        self.save_button.setText("Saved ✓")
