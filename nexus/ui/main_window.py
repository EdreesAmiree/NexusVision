"""NEXUS native desktop shell: navigation, privacy controls and subsystem integration."""
from __future__ import annotations
import copy

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (QFrame, QHBoxLayout, QLabel, QMainWindow, QMessageBox,
                               QPushButton, QStackedWidget, QVBoxLayout, QWidget)

from ..config import Settings
from ..control.mouse_controller import MouseController
from ..control.keyboard_controller import KeyboardController
from ..control.safety import EmergencyHotkey
from ..core.calibration import ScreenCalibration
from ..core.camera import CameraWorker
from ..core.gesture_registry import GestureRegistry
from ..graphics.effects import EffectsEngine
from .dashboard import DashboardPage
from .drawing_view import DrawingPage
from .effects_view import EffectsPage
from .gesture_view import GesturePage
from .launcher_view import LauncherPage
from .mouse_view import MousePage
from .scene_view import ScenePage
from .settings_view import SettingsPage
from .styles import APP_STYLE
from .tracking_view import TrackingPage


class MainWindow(QMainWindow):
    emergency_signal = Signal()
    def __init__(self, settings: Settings | None = None):
        super().__init__()
        self.settings = settings or Settings.load()
        self.settings.validate()
        self.setWindowTitle("NEXUS · Gesture Control")
        self.setMinimumSize(1120, 720)
        self.resize(1480, 920)
        self.setStyleSheet(APP_STYLE)
        self.worker: CameraWorker | None = None
        self.camera_status = "Camera off"
        self.latest_snapshot = None
        self.latest_image = None
        self._previous_gestures: dict[int, str] = {}
        self.registry = GestureRegistry(self.settings.gesture_mappings)
        self.effects_engine = EffectsEngine()
        self.effects_engine.intensity = self.settings.effects_intensity
        calibration = ScreenCalibration.from_bounds(self.settings.screen_bounds,
                                                    self.settings.mouse_sensitivity,
                                                    self.settings.mouse_dead_zone,
                                                    self.settings.screen_invert_x,
                                                    self.settings.screen_invert_y)
        self.mouse_controller = MouseController(calibration=calibration,
                                                drag_hold_seconds=self.settings.drag_hold_seconds,
                                                click_cooldown_seconds=self.settings.click_cooldown_seconds)
        self.keyboard_controller = KeyboardController()
        self.mouse_controller.safety.fist_lock_enabled = self.settings.gesture_mappings.get("closed_fist") == "interaction_lock"
        self.hotkey = EmergencyHotkey(lambda: self.emergency_signal.emit())
        self.hotkey.start()
        self.emergency_signal.connect(self._emergency_stop)
        self._build_ui()
        for preview in (self.dashboard.preview,self.tracking.preview,self.effects_page.preview):
            preview.set_landmarks_visible(self.settings.show_landmarks)
        self._set_page(0)
        self._system_timer = QTimer(self)
        self._system_timer.timeout.connect(self.dashboard.update_system)
        self._system_timer.start(5000)
        self._shortcut = QShortcut(QKeySequence("Ctrl+Alt+Shift+X"), self)
        self._shortcut.activated.connect(self._emergency_stop)

    def _build_ui(self):
        central=QWidget(); self.setCentralWidget(central)
        shell=QHBoxLayout(central); shell.setContentsMargins(0,0,0,0); shell.setSpacing(0)
        sidebar=QFrame(); sidebar.setObjectName("Sidebar"); sidebar.setFixedWidth(224)
        side=QVBoxLayout(sidebar); side.setContentsMargins(16,21,14,17); side.setSpacing(8)
        brand=QLabel("NEXUS"); brand.setStyleSheet("font-size:23pt;font-weight:800;letter-spacing:3px;color:#eef8ff;")
        brand_sub=QLabel("GESTURE INTERFACE  /  01"); brand_sub.setStyleSheet("font-size:7pt;font-weight:700;letter-spacing:1px;color:#41cfe6;")
        side.addWidget(brand); side.addWidget(brand_sub); side.addSpacing(20)
        self.stack=QStackedWidget()
        self.dashboard=DashboardPage()
        self.tracking=TrackingPage()
        self.mouse_page=MousePage(self.mouse_controller,self.settings)
        self.gesture_page=GesturePage(self.settings)
        self.drawing_page=DrawingPage(self.settings)
        self.scene_page=ScenePage(self.settings.render_quality)
        self.effects_page=EffectsPage(self.effects_engine)
        self.launcher_page=LauncherPage(self.settings)
        self.settings_page=SettingsPage(self.settings)
        self.pages=[self.dashboard,self.tracking,self.mouse_page,self.gesture_page,
                    self.drawing_page,self.scene_page,self.effects_page,self.launcher_page,self.settings_page]
        self.page_names=["Dashboard","Live Tracking","Mouse Control","Gesture Studio",
                         "Drawing Studio","3D Universe","Visual Effects","Application Launcher","Settings"]
        self.nav_buttons=[]
        for index,name in enumerate(self.page_names):
            button=QPushButton(f"{index+1:02d}   {name}"); button.setProperty("class","NavButton"); button.setObjectName("NavButton")
            button.setCheckable(True); button.clicked.connect(lambda checked=False,i=index:self._set_page(i))
            side.addWidget(button); self.nav_buttons.append(button)
        side.addStretch(1)
        privacy=QFrame(); privacy.setStyleSheet("background:#0e1924;border:1px solid #1c3344;border-radius:10px;")
        pbox=QVBoxLayout(privacy); pbox.setContentsMargins(11,10,11,10)
        privacy_title=QLabel("LOCAL BY DESIGN"); privacy_title.setStyleSheet("font-size:8pt;font-weight:700;color:#59dfc0;")
        privacy_copy=QLabel("Camera frames never leave this device. Recording is off."); privacy_copy.setWordWrap(True); privacy_copy.setStyleSheet("font-size:8pt;color:#8199ad;")
        pbox.addWidget(privacy_title); pbox.addWidget(privacy_copy); side.addWidget(privacy)
        side.addSpacing(6); version=QLabel("NEXUS 0.1.0 · Windows 11 target"); version.setStyleSheet("font-size:8pt;color:#556b80;"); side.addWidget(version)
        shell.addWidget(sidebar)
        content=QVBoxLayout(); content.setContentsMargins(0,0,0,0); content.setSpacing(0)
        top=QFrame(); top.setObjectName("Topbar"); top.setFixedHeight(68)
        topbox=QHBoxLayout(top); topbox.setContentsMargins(24,0,24,0)
        self.page_title=QLabel("Dashboard"); self.page_title.setStyleSheet("font-size:13pt;font-weight:700;color:#e6f2ff;")
        self.status_dot=QLabel("●"); self.status_dot.setStyleSheet("color:#7f95aa;font-size:11pt;")
        self.status_text=QLabel("Camera off"); self.status_text.setProperty("class","Muted")
        self.camera_button=QPushButton("Enable camera"); self.camera_button.setObjectName("PrimaryButton"); self.camera_button.clicked.connect(self.toggle_camera)
        self.emergency_button=QPushButton("Emergency stop"); self.emergency_button.setObjectName("DangerButton"); self.emergency_button.setToolTip("Disarm simulated input immediately (Ctrl+Alt+Shift+X)"); self.emergency_button.clicked.connect(self._emergency_stop)
        topbox.addWidget(self.page_title); topbox.addStretch(1); topbox.addWidget(self.status_dot); topbox.addWidget(self.status_text); topbox.addSpacing(8); topbox.addWidget(self.camera_button); topbox.addWidget(self.emergency_button)
        content.addWidget(top); content.addWidget(self.stack,1)
        shell.addLayout(content,1)
        for page in self.pages:self.stack.addWidget(page)
        self.settings_page.settingsApplied.connect(self._apply_settings)
        self.gesture_page.mappingsChanged.connect(self._update_mappings)
        self.mouse_page.arm_button.clicked.connect(self._persist_mouse_arm)
        self.mouse_page.disarm_button.clicked.connect(lambda:self.dashboard.set_mouse_armed(False))

    def _persist_mouse_arm(self):
        armed = self.mouse_controller.safety.ready
        self.dashboard.set_mouse_armed(armed)
        if armed:
            self.settings.mouse_control_enabled=True
            self.settings.save()

    def _set_page(self,index:int):
        if not 0<=index<len(self.pages):return
        if self.stack.count()==0:
            for page in self.pages:self.stack.addWidget(page)
        self.stack.setCurrentIndex(index)
        for i,button in enumerate(self.nav_buttons):button.setChecked(i==index)
        self.page_title.setText(self.page_names[index])
        if index!=4:self.drawing_page.finish_active_strokes()
        if index not in (0,1,2):
            self.mouse_controller.pause_for_mode()
            self.mouse_page.set_paused()
        if self.latest_snapshot is not None and self.latest_image is not None:
            if index==0:self.dashboard.set_frame(self.latest_image,self.latest_snapshot)
            elif index==1:self.tracking.set_frame(self.latest_image,self.latest_snapshot)
            elif index==3:self.gesture_page.set_snapshot(self.latest_snapshot)
            elif index==5:self.scene_page.set_snapshot(self.latest_snapshot)
            elif index==6:self.effects_page.set_snapshot(self.latest_image,self.latest_snapshot)

    def toggle_camera(self):
        if self.worker and self.worker.isRunning():self.stop_camera()
        else:self.start_camera()

    def start_camera(self):
        if self.worker and self.worker.isRunning():return
        self.camera_button.setEnabled(True); self.camera_button.setText("Cancel startup")
        worker=CameraWorker(copy.deepcopy(self.settings),self)
        worker.status_changed.connect(lambda text,w=worker:self._worker_status(w,text))
        worker.frame_ready.connect(lambda image,snapshot,w=worker:self._worker_frame(w,image,snapshot))
        worker.finished.connect(lambda w=worker:self._camera_finished(w))
        self.worker=worker
        worker.start()

    def stop_camera(self):
        worker=self.worker
        if not worker:return
        self._set_camera_status("Stopping camera…")
        self.mouse_controller.disarm("Camera off — input disarmed")
        self.dashboard.set_mouse_armed(False)
        worker.stop()
        worker.wait(7000)
        if worker.isRunning():
            self.status_text.setText("Stopping tracker…")
        else:
            self.worker=None
        self.camera_button.setEnabled(True); self.camera_button.setText("Enable camera")

    def _camera_finished(self,worker=None):
        if worker is not None and self.worker is not worker:return
        self.camera_button.setEnabled(True)
        if not self.worker or not self.worker.isRunning():
            self.camera_button.setText("Enable camera")
            self.worker=None

    def _worker_status(self,worker,text):
        if self.worker is worker:self._set_camera_status(text)

    def _worker_frame(self,worker,image,snapshot):
        if self.worker is worker and worker.isRunning():self._on_frame(image,snapshot)

    def _set_camera_status(self,text:str):
        self.camera_status=text
        self.status_text.setText(text)
        lower=text.lower()
        if any(word in lower for word in ("interrupted","stopping","camera off","camera stopped")):
            self.mouse_controller.disarm("Camera unavailable — simulated input disarmed")
            self.dashboard.set_mouse_armed(False)
            self.latest_image=None; self.latest_snapshot=None; self._previous_gestures.clear()
            for preview in (self.dashboard.preview,self.tracking.preview,self.effects_page.preview):
                preview.clear_frame(); preview.set_status(text)
            self.scene_page.renderer.clear_tracking()
            self.drawing_page.finish_active_strokes()
            self.effects_engine.reset()
            self.launcher_page.reset_tracking()
        if "active" in text.lower():
            self.status_dot.setStyleSheet("color:#45e2b8;font-size:11pt;")
            self.camera_button.setEnabled(True)
            self.camera_button.setText("Disable camera")
            self.dashboard.set_status(text); self.tracking.set_status(text)
        elif "off" in text.lower() or "stopped" in text.lower():
            self.status_dot.setStyleSheet("color:#8296a9;font-size:11pt;")
            self.dashboard.set_status(text); self.tracking.set_status(text)
        else:
            self.status_dot.setStyleSheet("color:#f2b45d;font-size:11pt;")
            self.dashboard.set_status(text); self.tracking.set_status(text)

    def _on_frame(self,image,snapshot):
        self.latest_snapshot=snapshot
        self.latest_image=image
        page=self.stack.currentWidget()
        if page is self.dashboard:self.dashboard.set_frame(image,snapshot)
        elif page is self.tracking:self.tracking.set_frame(image,snapshot)
        elif page is self.mouse_page:self.mouse_page.set_snapshot(snapshot)
        elif page is self.gesture_page:self.gesture_page.set_snapshot(snapshot)
        elif page is self.drawing_page:self.drawing_page.set_snapshot(snapshot)
        elif page is self.scene_page:self.scene_page.set_snapshot(snapshot)
        elif page is self.effects_page:self.effects_page.set_snapshot(image,snapshot)
        elif page is self.launcher_page:self.launcher_page.set_snapshot(snapshot)
        # Desktop input is accepted only on the overview/diagnostics/control
        # pages. All authoring/scene/settings pages own their gesture mode.
        if self.stack.currentIndex() not in (0,1,2):
            self.mouse_controller.pause_for_mode()
            self.mouse_page.set_paused()
        elif page is not self.mouse_page:
            self.mouse_page.set_snapshot(snapshot)
        self._dispatch_gesture_edges(snapshot)

    def _dispatch_gesture_edges(self,snapshot):
        active={}
        for hand in getattr(snapshot,"hands",()):
            gesture=hand.stable_gesture
            active[hand.track_id]=gesture
            previous=self._previous_gestures.get(hand.track_id)
            if gesture not in ("unknown",previous):
                action=self.registry.resolve(gesture)
                if gesture=="open_palm" and action in (None,"pause_pointer"):
                    action=self.registry.resolve("five_fingers") or action
                if not (gesture=="closed_fist" and action=="interaction_lock"):
                    self._dispatch_action(action)
        self._previous_gestures=active
        for event in getattr(snapshot,"events",()):
            self._dispatch_action(self.registry.resolve(event))

    def _dispatch_action(self,action):
        if action=="next_scene":
            self.scene_page.set_scene_index((self.scene_page.renderer.scene_index+1)%20)
        elif action=="previous_scene":
            self.scene_page.set_scene_index((self.scene_page.renderer.scene_index-1)%20)
        elif action=="toggle_effects":
            self.effects_engine.enabled=not self.effects_engine.enabled
            self.effects_page.toggle.setChecked(self.effects_engine.enabled)
            self.effects_page.toggle.setText("Effects enabled" if self.effects_engine.enabled else "Effects paused")
        elif action=="select_item" and self.stack.currentWidget() is self.launcher_page:
            self.launcher_page.confirm_selected_by_gesture()
        elif action=="interaction_lock":
            self.mouse_controller.emergency_stop(); self.dashboard.set_mouse_armed(False)
        elif isinstance(action,str) and action.startswith("shortcut:"):
            if self.settings.keyboard_shortcuts_enabled:
                self.keyboard_controller.press(action.split(":",1)[1],confirmed=True)
        # The closed-fist interaction lock is held for its configured safety
        # interval by SafetyController; it is never triggered on a single edge.
        # pause_pointer is enforced directly by MouseController; selection and
        # any future application actions still require their own confirmation.

    def _update_mappings(self,mappings):
        self.registry=GestureRegistry(mappings)
        self.mouse_controller.safety.fist_lock_enabled = mappings.get("closed_fist") == "interaction_lock"

    def _emergency_stop(self):
        self.mouse_controller.emergency_stop()
        self.dashboard.set_mouse_armed(False)
        self.status_text.setText("EMERGENCY STOP · simulated input disarmed")
        self.status_dot.setStyleSheet("color:#ff718c;font-size:11pt;")

    def _apply_settings(self):
        self.settings.validate()
        self.effects_engine.intensity=self.settings.effects_intensity
        self.dashboard.preview.set_landmarks_visible(self.settings.show_landmarks)
        self.tracking.preview.set_landmarks_visible(self.settings.show_landmarks)
        self.effects_page.preview.set_landmarks_visible(self.settings.show_landmarks)
        self.scene_page.renderer.set_quality(self.settings.render_quality)
        self.mouse_controller.drag_hold_seconds=self.settings.drag_hold_seconds
        self.mouse_controller.click_cooldown_seconds=self.settings.click_cooldown_seconds
        self.mouse_controller.calibration=ScreenCalibration.from_bounds(self.settings.screen_bounds,
                                                                         self.settings.mouse_sensitivity,
                                                                         self.settings.mouse_dead_zone,
                                                                         self.settings.screen_invert_x,
                                                                         self.settings.screen_invert_y)
        self.mouse_controller.calibration.reset_motion()
        self.drawing_page.engine.auto_shape=self.settings.auto_shape_correction
        self.drawing_page.engine.neon=self.settings.neon_drawing
        self.drawing_page.engine.width=self.settings.brush_size
        self.drawing_page.engine.color=self.settings.drawing_color
        if self.worker and self.worker.isRunning():
            self.stop_camera()
            QTimer.singleShot(350,self.start_camera)

    def closeEvent(self,event):
        self.mouse_controller.emergency_stop()
        try:self.settings.save()
        except OSError:pass
        self.hotkey.stop()
        if self.worker and self.worker.isRunning():
            self.worker.stop(); self.worker.wait(8000)
        event.accept()
