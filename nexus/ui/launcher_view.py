"""User-configured application launcher with two-stage pinch confirmation."""
from __future__ import annotations
import time
from pathlib import Path
from PySide6.QtCore import Qt, QFileInfo
from PySide6.QtWidgets import (QFileDialog, QFileIconProvider, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QMessageBox, QPushButton, QVBoxLayout, QWidget)
from ..config import Settings
from ..control.application_launcher import ApplicationLauncher
from .widgets import Panel


class LauncherPage(QWidget):
    def __init__(self,settings:Settings,parent=None):
        super().__init__(parent); self.settings=settings; self.launcher=ApplicationLauncher(settings.applications)
        self._pending_path=None; self._pending_time=0.; self._pinch_down={}
        self._icon_provider=QFileIconProvider()
        root=QVBoxLayout(self); root.setContentsMargins(24,20,24,22); root.setSpacing(14)
        title=QLabel("Application launcher"); title.setProperty("class","Heading")
        sub=QLabel("Only paths you add are launchable. A first pinch selects; a second pinch asks for confirmation.")
        sub.setProperty("class","Subheading"); root.addWidget(title); root.addWidget(sub)
        panel=Panel("Configured applications")
        controls=QHBoxLayout(); self.search=QLineEdit(); self.search.setPlaceholderText("Search configured applications…"); self.search.textChanged.connect(self._filter)
        self.add_button=QPushButton("Add executable"); self.add_button.clicked.connect(self.add_application)
        controls.addWidget(self.search,1); controls.addWidget(self.add_button); panel.layout_box.addLayout(controls)
        self.list=QListWidget(); self.list.setMinimumHeight(280); self.list.itemDoubleClicked.connect(self._launch_selected)
        panel.layout_box.addWidget(self.list,1)
        buttons=QHBoxLayout(); self.launch_button=QPushButton("Launch selected…"); self.launch_button.setObjectName("PrimaryButton"); self.launch_button.clicked.connect(self._launch_selected)
        self.remove_button=QPushButton("Remove"); self.remove_button.clicked.connect(self.remove_selected)
        buttons.addWidget(self.launch_button); buttons.addWidget(self.remove_button); buttons.addStretch(1); panel.layout_box.addLayout(buttons)
        self.status=QLabel("Add applications using the file picker. No default or machine-specific paths are assumed."); self.status.setWordWrap(True); self.status.setProperty("class","Muted")
        panel.layout_box.addWidget(self.status)
        self.recent=QLabel(self._recent_text()); self.recent.setWordWrap(True); self.recent.setProperty("class","Muted")
        panel.layout_box.addWidget(self.recent); root.addWidget(panel,1)
        self._refresh()

    def _recent_text(self):
        names=[]
        for path in self.settings.recent_applications[:5]:
            app=next((item for item in self.launcher.applications if item.executable==path),None)
            names.append(app.name if app else Path(path).stem)
        return "Recent: " + (" · ".join(names) if names else "none yet")

    def _refresh(self):
        self.list.clear()
        for app in self.launcher.applications:
            item=QListWidgetItem(f"{app.name}\n{app.executable}")
            item.setIcon(self._icon_provider.icon(QFileInfo(app.executable)))
            item.setData(Qt.ItemDataRole.UserRole,app.executable); self.list.addItem(item)
        self._filter(self.search.text())

    def _filter(self,text):
        query=text.casefold()
        for i in range(self.list.count()):
            item=self.list.item(i); item.setHidden(query not in item.text().casefold())

    def add_application(self):
        path,_=QFileDialog.getOpenFileName(self,"Choose an application executable",str(Path.home()),"Applications (*.exe);;All files (*)")
        if not path: return
        try:
            name=Path(path).stem.replace("_"," ").replace("-"," ").title()
            self.launcher.add(name,path)
            self.settings.applications=self.launcher.to_settings(); self.settings.save(); self._refresh()
            self.status.setText(f"Added {name}. Launch requires the button or a two-stage gesture.")
        except ValueError as exc: QMessageBox.warning(self,"Invalid application",str(exc))

    def remove_selected(self):
        item=self.list.currentItem()
        if not item: return
        self.launcher.remove(item.data(Qt.ItemDataRole.UserRole)); self.settings.applications=self.launcher.to_settings(); self.settings.save(); self._refresh()

    def confirm_selected_by_gesture(self):
        """Open the same explicit confirmation used by the launch button."""
        self._launch_selected()

    def _launch_selected(self,*args):
        item=self.list.currentItem()
        if not item: return
        path=item.data(Qt.ItemDataRole.UserRole); app=next((a for a in self.launcher.applications if a.executable==path),None)
        if app is None: return
        answer=QMessageBox.question(self,"Confirm launch",f"Open {app.name}?\n\n{app.executable}",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)
        if answer!=QMessageBox.StandardButton.Yes: return
        self._launch(app)

    def _launch(self,app):
        try:
            self.launcher.launch(app,confirmed=True)
            recents=[app.executable]+[p for p in self.settings.recent_applications if p!=app.executable]
            self.settings.recent_applications=recents[:8]; self.settings.save()
            self.recent.setText(self._recent_text())
            self.status.setText(f"Launch request sent to {app.name}.")
        except Exception as exc: QMessageBox.warning(self,"Launch failed",str(exc))

    def reset_tracking(self):
        self._pinch_down.clear(); self._pending_path=None; self._pending_time=0.0

    def set_snapshot(self,snapshot):
        for hand in getattr(snapshot,"hands",()):
            pinched=hand.stable_gesture=="pinch_index"
            previous=self._pinch_down.get(hand.track_id,False)
            self._pinch_down[hand.track_id]=pinched
            if pinched and not previous:
                x,y=hand.index_tip
                item=self.list.itemAt(int(x*self.list.viewport().width()),int(y*self.list.viewport().height()))
                if not item: continue
                self.list.setCurrentItem(item)
                path=item.data(Qt.ItemDataRole.UserRole); now=time.monotonic()
                if path==self._pending_path and now-self._pending_time<4.0:
                    app=next((a for a in self.launcher.applications if a.executable==path),None)
                    if app:
                        answer=QMessageBox.question(self,"Confirm gesture launch",f"Two pinches selected {app.name}. Launch this configured application?",QMessageBox.StandardButton.Yes|QMessageBox.StandardButton.No,QMessageBox.StandardButton.No)
                        if answer==QMessageBox.StandardButton.Yes: self._launch(app)
                        self._pending_path=None
                else:
                    self._pending_path=path; self._pending_time=now
                    self.status.setText(f"Selected {item.text().splitlines()[0]}. Pinch the same item again within 4 seconds to confirm.")
        active={h.track_id for h in getattr(snapshot,"hands",())}
        self._pinch_down={k:v for k,v in self._pinch_down.items() if k in active}
