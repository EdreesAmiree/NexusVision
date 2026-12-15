"""Camera worker lifecycle and reconnection integration with fake devices."""
from __future__ import annotations
import os
import time
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")

import numpy as np
import pytest
pytest.importorskip("PySide6")
from PySide6.QtWidgets import QApplication
from nexus.config import Settings
from nexus.core.camera import CameraWorker


class FakeCapture:
    def __init__(self,connected=True):
        self.released=False
        self.read_count=0
        self.connected=connected
    def set(self,*args): return True
    def read(self):
        self.read_count+=1
        if not self.connected:return False,None
        return True,np.zeros((240,320,3),dtype=np.uint8)
    def release(self): self.released=True


def _worker_with_fake_tracker():
    settings=Settings(camera_width=320,camera_height=240,target_processing_fps=60)
    worker=CameraWorker(settings)
    worker._tracker.initialize=lambda:None
    worker._tracker.process=lambda frame,now:[]
    worker._tracker.close=lambda:None
    return worker


def _pump_until_stopped(app,worker,timeout=6):
    deadline=time.monotonic()+timeout
    while worker.isRunning() and time.monotonic()<deadline:
        app.processEvents()
        time.sleep(.01)
    worker.wait(1000); app.processEvents()
    assert not worker.isRunning(),"camera worker failed to stop before timeout"


def test_camera_worker_processes_local_frames_and_releases_device():
    app=QApplication.instance() or QApplication([])
    worker=_worker_with_fake_tracker(); capture=FakeCapture()
    worker._open_camera=lambda:capture
    frames=[]; statuses=[]
    def got_frame(image,snapshot):
        frames.append((image.width(),image.height(),snapshot.fps))
        if len(frames)>=2: worker.stop()
    worker.frame_ready.connect(got_frame)
    worker.status_changed.connect(statuses.append)
    worker.start(); _pump_until_stopped(app,worker)
    assert len(frames)>=2
    assert frames[0][:2]==(320,240) and frames[0][2]>0
    assert capture.released
    assert any("Camera active" in status for status in statuses)
    assert statuses[-1]=="Camera off"


def test_camera_worker_recovers_after_a_disconnected_device():
    app=QApplication.instance() or QApplication([])
    worker=_worker_with_fake_tracker()
    disconnected=FakeCapture(connected=False); reconnected=FakeCapture(connected=True)
    opened=[]
    def open_next():
        capture=disconnected if not opened else reconnected
        opened.append(capture)
        return capture
    worker._open_camera=open_next
    frames=[]; statuses=[]
    def got_frame(image,snapshot):
        frames.append(snapshot.fps)
        worker.stop()
    worker.frame_ready.connect(got_frame)
    worker.status_changed.connect(statuses.append)
    worker.start(); _pump_until_stopped(app,worker)
    assert len(opened)>=2
    assert disconnected.released and reconnected.released
    assert any("interrupted" in status.lower() for status in statuses)
    assert any("active" in status.lower() for status in statuses)
    assert frames and frames[0]>0
