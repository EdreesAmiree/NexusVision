"""Camera acquisition and CPU inference worker, isolated from the Qt UI thread."""
from __future__ import annotations

import os
import threading
import time
from typing import Any

import cv2
import numpy as np

# OpenCV's wheel may point Qt at its bundled platform plugins, which are not
# ABI-compatible with the PySide6 GUI. NEXUS does not use cv2 HighGUI; leave
# plugin discovery to the installed PySide6 runtime.
_qt_plugins=os.environ.get("QT_QPA_PLATFORM_PLUGIN_PATH","").lower()
if "cv2" in _qt_plugins or "opencv" in _qt_plugins:
    os.environ.pop("QT_QPA_PLATFORM_PLUGIN_PATH",None)

from ..config import Settings
from .gesture_engine import GestureEngine
from .hand_tracker import HandTracker

try:
    from PySide6.QtCore import QThread, Signal
    from PySide6.QtGui import QImage
except ImportError:  # Keep the core importable for headless tests.
    QThread = object  # type: ignore[assignment,misc]
    Signal = None  # type: ignore[assignment]
    QImage = None  # type: ignore[assignment]


class CameraWorker(QThread):  # type: ignore[misc]
    """Open a selected webcam, process hands, and emit immutable frame snapshots."""
    if Signal is not None:
        frame_ready = Signal(object, object)
        status_changed = Signal(str)

    def __init__(self, settings: Settings, parent: Any = None) -> None:
        if Signal is None:
            raise RuntimeError("PySide6 is required for CameraWorker")
        super().__init__(parent)
        self.settings = settings
        self._stop_event = threading.Event()
        self._tracker = HandTracker(settings, self._stop_event)
        self._gestures = GestureEngine(settings.gesture_min_frames)
        self._capture = None
        self._fps = 0.0

    def stop(self) -> None:
        self._stop_event.set()
        # Release immediately to unblock some Windows webcam drivers.
        if self._capture is not None:
            try:
                self._capture.release()
            except Exception:
                pass

    def _open_camera(self):
        index = int(self.settings.camera_index)
        if os.name == "nt":
            capture = cv2.VideoCapture(index, cv2.CAP_DSHOW)
            if capture.isOpened():
                return capture
            capture.release()
            capture = cv2.VideoCapture(index, cv2.CAP_MSMF)
        else:
            capture = cv2.VideoCapture(index)
        if not capture.isOpened():
            capture.release()
            raise RuntimeError(f"Could not open webcam index {index}. Check Windows camera privacy settings and close other camera apps.")
        capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.settings.camera_width)
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.settings.camera_height)
        capture.set(cv2.CAP_PROP_FPS, self.settings.target_processing_fps)
        try:
            capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        except Exception:
            pass
        return capture

    def run(self) -> None:
        failure: str | None = None
        try:
            self.status_changed.emit("Loading local hand-tracking model…")
            self._tracker.initialize()
            if self._stop_event.is_set():return
            self.status_changed.emit("Opening camera…")
            self._capture = self._open_camera()
            self.status_changed.emit("Camera active — frames stay on this device")
            previous_time = time.monotonic()
            failed_reads = 0
            retry_after = 0.0
            period = 1.0 / max(5, self.settings.target_processing_fps)
            while not self._stop_event.is_set():
                frame_start = time.monotonic()
                ok, frame = self._capture.read() if self._capture is not None else (False, None)
                if not ok or frame is None:
                    failed_reads += 1
                    if failed_reads >= 5 and frame_start >= retry_after:
                        self.status_changed.emit("Camera interrupted — reconnecting…")
                        try:
                            if self._capture is not None:
                                self._capture.release()
                            self._capture = self._open_camera()
                            failed_reads = 0
                            retry_after = frame_start + 1.0
                            self.status_changed.emit("Camera active — frames stay on this device")
                        except Exception:
                            retry_after = frame_start + 2.0
                    self._stop_event.wait(0.08)
                    continue
                failed_reads = 0
                if self.settings.mirror_camera:
                    frame = cv2.flip(frame, 1)
                now = time.monotonic()
                hands = self._tracker.process(frame, now)
                snapshot = self._gestures.update(hands, now)
                dt = max(1e-4, now - previous_time)
                instant = 1.0 / dt
                self._fps = instant if self._fps == 0 else (0.18 * instant + 0.82 * self._fps)
                previous_time = now
                # Real measured FPS; no synthetic telemetry.
                snapshot_fps = self._fps
                setattr(snapshot, "fps", snapshot_fps)
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                h, w, channels = rgb.shape
                image = QImage(rgb.data, w, h, channels * w, QImage.Format.Format_RGB888).copy()
                self.frame_ready.emit(image, snapshot)
                remaining = period - (time.monotonic() - frame_start)
                if remaining > 0:
                    self._stop_event.wait(remaining)
        except Exception as exc:
            if not self._stop_event.is_set():
                failure = f"Camera stopped: {exc}"
                self.status_changed.emit(failure)
        finally:
            self._tracker.close()
            if self._capture is not None:
                try:
                    self._capture.release()
                except Exception:
                    pass
                self._capture = None
            if failure is None:
                self.status_changed.emit("Camera off")
