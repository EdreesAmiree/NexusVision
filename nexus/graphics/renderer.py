"""Compatibility-profile OpenGL scene renderer with genuine 3D mesh geometry."""
from __future__ import annotations

import math
import time
from typing import Any

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QMouseEvent, QPainter, QSurfaceFormat, QWheelEvent
from PySide6.QtOpenGLWidgets import QOpenGLWidget

from .geometry import mesh_for
from .scenes import SCENE_CLASSES, SCENE_NAMES

try:
    from OpenGL.GL import *  # type: ignore  # noqa: F401,F403
    from OpenGL.GLU import gluLookAt, gluPerspective
    _OPENGL_AVAILABLE = True
except Exception:
    _OPENGL_AVAILABLE = False


class SceneRenderer(QOpenGLWidget):
    """Render 20 dedicated procedural scenes and accept mouse/hand camera input."""
    virtual_key_selected = Signal(str)
    def __init__(self, parent: Any = None, quality: int = 2) -> None:
        fmt = QSurfaceFormat()
        fmt.setVersion(2, 1)
        fmt.setProfile(QSurfaceFormat.OpenGLContextProfile.CompatibilityProfile)
        fmt.setDepthBufferSize(24)
        fmt.setSamples(4)
        self._format = fmt
        super().__init__(parent)
        self.setFormat(fmt)
        self.setMinimumSize(520, 360)
        self.quality = max(1, min(3, int(quality)))
        self.scene_index = 0
        self.scene = SCENE_CLASSES[0]()
        self._started = time.monotonic()
        self.yaw, self.pitch, self.zoom = 0.0, 0.0, 1.0
        self._dragging = False
        self._last_mouse = None
        self._last_hand_center: tuple[float, float] | None = None
        self._hands: tuple[Any, ...] = ()
        self._zoom_delta = 0.0
        self._two_hand_rotation = 0.0
        self._key_pinch_down: dict[int, bool] = {}
        self._selected_key: str | None = None
        self._error = ""
        self._last_frame = None
        self._display_lists: dict[tuple[str, int], int] = {}
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.update)
        self._timer.setInterval(16)

    def showEvent(self,event) -> None:
        super().showEvent(event)
        if not self._timer.isActive(): self._timer.start()

    def hideEvent(self,event) -> None:
        self._timer.stop()
        super().hideEvent(event)

    @staticmethod
    def scene_names() -> tuple[str, ...]:
        return SCENE_NAMES

    def set_scene(self, index: int) -> None:
        if 0 <= int(index) < len(SCENE_CLASSES):
            self.scene_index = int(index)
            self.scene = SCENE_CLASSES[self.scene_index]()
            self._started = time.monotonic()
            self.update()

    def set_quality(self, value: int) -> None:
        self.quality = max(1, min(3, int(value)))
        self.update()

    @staticmethod
    def _key_at(point: tuple[float, float]) -> str | None:
        x, y = point
        if 0.595 <= y <= 0.665:
            if x < 0.43:
                return "SHIFT"
            if x <= 0.58:
                return "SPACE"
            if x <= 0.70:
                return "BACKSPACE"
            return None
        rows = ("QWERTYUIOP", "ASDFGHJKL", "ZXCVBNM")
        bands = ((.395, .465), (.465, .535), (.535, .600))
        row = next((i for i, (low, high) in enumerate(bands) if low <= y < high), None)
        if row is None:
            return None
        start, width = ((.357, .286), (.399, .202), (.428, .144))[row]
        if x < start or x > start + width:
            return None
        col = min(len(rows[row]) - 1, int((x - start) / width * len(rows[row])))
        return rows[row][col]

    def clear_tracking(self) -> None:
        self._hands=(); self._zoom_delta=0.0; self._two_hand_rotation=0.0
        self._last_hand_center=None; self._key_pinch_down.clear()

    def update_tracking(self, snapshot: object) -> None:
        hands = tuple(sorted(getattr(snapshot, "hands", ()), key=lambda h: h.track_id))
        zoom_delta = float(getattr(snapshot, "zoom_delta", 0.0))
        self._hands = hands
        self._zoom_delta = zoom_delta
        self._two_hand_rotation = float(getattr(snapshot, "two_hand_rotation", 0.0))
        if len(hands) >= 2:
            midpoint = ((hands[0].center[0] + hands[1].center[0]) * 0.5,
                        (hands[0].center[1] + hands[1].center[1]) * 0.5)
            if self._last_hand_center is not None:
                dx, dy = midpoint[0] - self._last_hand_center[0], midpoint[1] - self._last_hand_center[1]
                self.yaw += dx * 230.0 + math.degrees(self._two_hand_rotation) * 0.75
                self.pitch = max(-80.0, min(80.0, self.pitch + dy * 210.0))
            self._last_hand_center = midpoint
        elif hands:
            hand = hands[0]
            if hand.stable_gesture == "pinch_index":
                if self._last_hand_center is not None:
                    dx, dy = hand.center[0] - self._last_hand_center[0], hand.center[1] - self._last_hand_center[1]
                    self.yaw += dx * 250.0
                    self.pitch = max(-80.0, min(80.0, self.pitch + dy * 240.0))
                self._last_hand_center = hand.center
            else:
                self._last_hand_center = None
        else:
            self._last_hand_center = None
        if self.scene_index == 8:
            visible = set()
            for hand in hands:
                visible.add(hand.track_id)
                pinched = hand.stable_gesture == "pinch_index"
                rising = pinched and not self._key_pinch_down.get(hand.track_id, False)
                self._key_pinch_down[hand.track_id] = pinched
                hover = self._key_at(hand.index_tip)
                if hover:
                    self._selected_key = hover
                if rising and hover:
                    self.virtual_key_selected.emit(hover)
            self._key_pinch_down = {k: v for k, v in self._key_pinch_down.items() if k in visible}
        else:
            self._key_pinch_down.clear()
        if zoom_delta:
            self.zoom = max(0.55, min(2.5, self.zoom * (1.0 + zoom_delta)))
        self.update()

    def initializeGL(self) -> None:
        if not _OPENGL_AVAILABLE:
            self._error = "PyOpenGL is not available. Install requirements.txt to enable the 3D renderer."
            return
        self._display_lists.clear()
        glClearColor(0.012, 0.020, 0.038, 1.0)
        glEnable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        glEnable(GL_NORMALIZE)
        glShadeModel(GL_SMOOTH)
        glLightfv(GL_LIGHT0, GL_POSITION, (4.0, 6.0, 8.0, 1.0))
        glLightfv(GL_LIGHT0, GL_DIFFUSE, (0.78, 0.91, 1.0, 1.0))
        glLightfv(GL_LIGHT0, GL_AMBIENT, (0.14, 0.18, 0.26, 1.0))
        glEnable(GL_COLOR_MATERIAL)

    def resizeGL(self, width: int, height: int) -> None:
        if not _OPENGL_AVAILABLE:
            return
        glViewport(0, 0, max(1, width), max(1, height))

    def _draw_mesh(self, name: str) -> None:
        key=(name,self.quality)
        display_list=self._display_lists.get(key)
        if display_list is None:
            display_list=int(glGenLists(1))
            glNewList(display_list,GL_COMPILE)
            mesh=mesh_for(name,self.quality).vertices
            glBegin(GL_TRIANGLES)
            for vertex in mesh:
                glNormal3f(float(vertex[3]),float(vertex[4]),float(vertex[5]))
                glVertex3f(float(vertex[0]),float(vertex[1]),float(vertex[2]))
            glEnd()
            glEndList()
            self._display_lists[key]=display_list
        glCallList(display_list)

    def paintGL(self) -> None:
        if not _OPENGL_AVAILABLE:
            painter = QPainter(self)
            painter.fillRect(self.rect(), QColor("#07101b"))
            painter.setPen(QColor("#8da4bd"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, self._error or "OpenGL unavailable")
            painter.end()
            return
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        width, height = max(1, self.width()), max(1, self.height())
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(42.0, width / height, 0.1, 100.0)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        gluLookAt(0.0, 0.0, 12.0 / self.zoom, 0.0, 0.0, 0.0, 0.0, 1.0, 0.0)
        glRotatef(self.pitch, 1.0, 0.0, 0.0)
        glRotatef(self.yaw, 0.0, 1.0, 0.0)
        elapsed = time.monotonic() - self._started
        interaction = {"hands": self._hands, "zoom_delta": self._zoom_delta,
                       "two_hand_rotation": self._two_hand_rotation,
                       "selected_key": self._selected_key, "quality": self.quality}
        frame = self.scene.build(elapsed, interaction)
        self._last_frame = frame
        for item in frame.objects:
            glPushMatrix()
            glTranslatef(*item.position)
            glRotatef(item.rotation[0], 1.0, 0.0, 0.0)
            glRotatef(item.rotation[1], 0.0, 1.0, 0.0)
            glRotatef(item.rotation[2], 0.0, 0.0, 1.0)
            glScalef(*item.scale)
            r, g, b = item.color
            alpha = max(0.0, min(1.0, item.alpha))
            glColor4f(r, g, b, alpha)
            glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, (r * item.emissive, g * item.emissive,
                                                         b * item.emissive, alpha))
            self._draw_mesh(item.mesh)
            glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, (0.0, 0.0, 0.0, 1.0))
            glPopMatrix()
        glDisable(GL_LIGHTING)
        for line in frame.lines:
            if len(line.points) < 2:
                continue
            glColor4f(*line.color, line.alpha)
            glLineWidth(max(1.0, min(4.0, line.width)))
            glBegin(GL_LINE_STRIP)
            for point in line.points:
                glVertex3f(*point)
            glEnd()
        glPointSize(4.0)
        if frame.points:
            glBegin(GL_POINTS)
            for pos, color, size in frame.points:
                glColor4f(*color, 0.9)
                glVertex3f(*pos)
            glEnd()
        glEnable(GL_LIGHTING)
        # Minimal HUD is painted after the GL pass.
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        painter.setPen(QColor("#e4f7ff"))
        painter.drawText(18, 28, frame.title)
        painter.setPen(QColor("#7f9ab5"))
        painter.drawText(18, 48, frame.subtitle)
        painter.setPen(QColor("#42dff7"))
        painter.drawText(18, self.height() - 18, "PINCH + MOVE: rotate   ·   TWO HANDS: orbit / zoom   ·   DRAG: manual orbit")
        painter.end()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._last_mouse = event.position().toPoint()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._dragging and self._last_mouse is not None:
            current = event.position().toPoint()
            delta = current - self._last_mouse
            self.yaw += delta.x() * 0.65
            self.pitch = max(-80.0, min(80.0, self.pitch + delta.y() * 0.55))
            self._last_mouse = current
            self.update()
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = False
            self._last_mouse = None
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event: QWheelEvent) -> None:
        self.zoom = max(0.55, min(2.5, self.zoom * (1.0 + event.angleDelta().y() / 1800.0)))
        self.update()
