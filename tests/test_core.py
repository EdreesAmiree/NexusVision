from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
import math

import numpy as np
import pytest

from nexus.config import Settings
from nexus.core.calibration import CalibrationSession, ScreenCalibration
from nexus.core.gesture_engine import GestureEngine
from nexus.core.gesture_registry import GestureRegistry
from nexus.core.landmarks import (HandState, classify_hand_gesture,
                                  finger_extension_states, make_hand_state)
from nexus.core.smoothing import OneEuroFilter
from nexus.control.application_launcher import ApplicationLauncher
from nexus.control.mouse_controller import MouseController
from nexus.control.safety import SafetyController
from nexus.drawing.drawing_engine import DrawingEngine
from nexus.drawing.shapes import recognize_shape
from nexus.graphics.geometry import mesh_for
from nexus.graphics.scenes import SCENE_CLASSES


def make_open_landmarks() -> np.ndarray:
    p = np.zeros((21, 3), dtype=np.float32)
    p[0] = (.51, .92, 0)
    p[1] = (.47, .78, 0); p[2] = (.42, .72, 0); p[3] = (.34, .65, 0); p[4] = (.25, .61, 0)
    for base, pip, dip, tip, x in [
        (5, 6, 7, 8, .40), (9, 10, 11, 12, .47),
        (13, 14, 15, 16, .55), (17, 18, 19, 20, .63)
    ]:
        p[base] = (x, .62, 0)
        p[pip] = (x, .47, 0)
        p[dip] = (x, .31, 0)
        p[tip] = (x, .13, 0)
    return p


def make_hand(track_id=1, gesture="one_finger", center=(.5, .5),
              fingers=(False, True, False, False, False), confidence=.9):
    points = make_open_landmarks()
    return HandState(track_id, "Right", confidence, points, fingers,
                     raw_gesture=gesture, stable_gesture=gesture, center=center)


def test_finger_extension_uses_joint_geometry():
    fingers = finger_extension_states(make_open_landmarks())
    assert fingers[0] is True
    assert fingers[1:] == (True, True, True, True)


def test_pinch_priority_prevents_conflicting_finger_count():
    assert classify_hand_gesture((False, True, True, True, True), True, False) == "pinch_index"
    assert classify_hand_gesture((False, True, True, False, False), False, True) == "pinch_middle"
    assert classify_hand_gesture((False, True, False, False, False)) == "one_finger"


def test_pinch_hysteresis_and_hand_features():
    points = make_open_landmarks()
    points[4, :2] = points[8, :2] + np.array([.002, .002])
    state = make_hand_state(3, "Right", .95, points, .36, .50)
    assert state.pinch_index
    assert state.raw_gesture == "pinch_index"
    points[4, :2] += np.array([.05, .0])
    held = make_hand_state(3, "Right", .95, points, .36, .50,
                           (True, False, False), state.center, 1 / 30)
    assert held.pinch_index  # remains latched until the wider exit threshold


def test_gesture_stability_requires_multiple_frames():
    engine = GestureEngine(min_frames=3)
    hand = make_hand(gesture="open_palm", fingers=(True, True, True, True, True))
    assert engine.update([hand], 1.0).hands[0].stable_gesture == "unknown"
    assert engine.update([hand], 1.03).hands[0].stable_gesture == "unknown"
    snap = engine.update([hand], 1.06)
    assert snap.active_gesture == "open_palm"
    assert snap.confidence == pytest.approx(.9)


def test_swipe_is_temporal_and_debounced():
    engine = GestureEngine(min_frames=1, swipe_threshold=.20)
    engine.update([make_hand(center=(.10, .50))], 1.0)
    engine.update([make_hand(center=(.24, .50))], 1.12)
    snap = engine.update([make_hand(center=(.38, .51))], 1.24)
    assert "swipe_right" in snap.events
    snap2 = engine.update([make_hand(center=(.52, .5))], 1.34)
    assert "swipe_right" not in snap2.events


def test_circular_motion_and_two_hand_rotation_are_recognized():
    engine = GestureEngine(min_frames=1, debounce_seconds=.1)
    circle_event = False
    for i in range(20):
        angle = i * math.tau / 20
        snap = engine.update([make_hand(center=(.5+.08*math.cos(angle), .5+.08*math.sin(angle)))],
                             1.0+i*.04)
        circle_event = circle_event or "circular_motion" in snap.events
    assert circle_event
    engine = GestureEngine(min_frames=1)
    engine.update([make_hand(1,center=(.3,.5)),make_hand(2,center=(.7,.5))],2.0)
    rotated = engine.update([make_hand(1,center=(.3,.5)),make_hand(2,center=(.3,.9))],2.1)
    assert rotated.two_hand_rotation == pytest.approx(math.pi/2)
    assert "two_hand_rotate_right" in rotated.events


def test_one_euro_smoothing_reduces_stationary_noise_and_tracks_motion():
    filt = OneEuroFilter(min_cutoff=1.0, beta=0.0)
    assert filt.filter(0.0, 1.0) == 0.0
    moved = filt.filter(10.0, 1.05)
    assert 0.0 < moved < 10.0
    later = filt.filter(10.0, 1.5)
    assert later > moved


def test_screen_mapping_clamps_and_maps_calibrated_bounds():
    cal = ScreenCalibration(.1, .2, .9, .8, sensitivity=1.0, dead_zone=0.0)
    assert cal.map_point(.1, .2, 1000, 500) == (0, 0)
    assert cal.map_point(.9, .8, 1000, 500) == (999, 499)
    assert cal.map_point(-10, 10, 1000, 500) == (0, 499)
    inverted=ScreenCalibration.from_bounds([.1,.2,.9,.8],invert_x=True,invert_y=True,dead_zone=0)
    assert inverted.map_point(.1,.2,100,50)==(99,49)


def test_affine_calibration_fit():
    session = CalibrationSession()
    session.add_sample((0, 0), (10, 20))
    session.add_sample((1, 0), (110, 20))
    session.add_sample((0, 1), (10, 220))
    matrix = session.fit()
    assert session.apply(matrix, (.5, .5)) == pytest.approx((60, 120))
    with pytest.raises(ValueError):
        CalibrationSession().fit()


def test_shape_recognition_corrects_circle_and_line():
    circle = [(100 + 40 * math.cos(i * math.tau / 80),
               80 + 40 * math.sin(i * math.tau / 80)) for i in range(81)]
    result = recognize_shape(circle)
    assert result is not None and result.kind == "circle"
    line = [(i * 5.0, i * 2.0 + math.sin(i) * .2) for i in range(20)]
    result = recognize_shape(line)
    assert result is not None and result.kind == "line"


def test_drawing_engine_tools_interpolation_undo_redo_and_eraser():
    engine = DrawingEngine(color="#ffffff", width=4, auto_shape=True)
    engine.begin_stroke(1, (10, 10), tool="pen")
    engine.add_point(1, (50, 10))
    assert len(engine.all_strokes()[0].points) > 2
    stroke = engine.end_stroke(1)
    assert stroke is not None and stroke.recognized_shape == "line"
    assert engine.undo() and len(engine.strokes) == 0
    assert engine.redo() and len(engine.strokes) == 1
    engine.begin_stroke(1, (10, 10), tool="rectangle")
    engine.add_point(1, (60, 45))
    rect = engine.end_stroke(1)
    assert rect is not None and rect.tool == "rectangle" and len(rect.points) == 5
    engine.clear()
    engine.begin_stroke(2, (10, 10), tool="rectangle")
    engine.add_point(2, (60, 45))
    engine.end_stroke(2)
    engine.begin_stroke(3, (100, 100), tool="eraser", width=4)
    engine.end_stroke(3)
    assert len(engine.strokes) == 1
    engine.begin_stroke(4, (35, 30), tool="eraser", width=20)
    engine.end_stroke(4)
    assert len(engine.strokes) == 0


def test_safety_requires_sustained_fist_and_rearm():
    safety = SafetyController(fist_lock_seconds=1.0)
    safety.arm()
    fist = SimpleNamespace(hands=(make_hand(gesture="closed_fist", fingers=(False,)*5),))
    assert safety.observe(fist, 1.0)
    assert safety.observe(fist, 1.5)
    assert not safety.observe(fist, 2.01)
    assert safety.locked and not safety.ready
    safety.arm()
    assert safety.ready


class FakeMouse:
    def __init__(self): self.events=[]
    def screen_size(self): return 1000, 700
    def move(self,x,y): self.events.append(("move",x,y))
    def button_down(self,b): self.events.append(("down",b))
    def button_up(self,b): self.events.append(("up",b))
    def click(self,b): self.events.append(("click",b))
    def scroll(self,n): self.events.append(("scroll",n))


def test_mouse_click_drag_and_lost_tracking_release():
    backend=FakeMouse(); controller=MouseController(backend,ScreenCalibration(0,0,1,1,dead_zone=0),drag_hold_seconds=.3,click_cooldown_seconds=.01)
    controller.arm()
    pinch=SimpleNamespace(hands=(make_hand(gesture="pinch_index"),),timestamp=1.,events=(),zoom_delta=0.)
    controller.process(pinch,1.0)
    release=SimpleNamespace(hands=(make_hand(gesture="one_finger"),),timestamp=1.1,events=(),zoom_delta=0.)
    controller.process(release,1.1)
    assert ("click","left") in backend.events
    controller.process(pinch,2.0)
    controller.process(pinch,2.35)
    assert ("down","left") in backend.events
    controller.process(SimpleNamespace(hands=(),timestamp=2.4,events=(),zoom_delta=0.),2.4)
    assert backend.events[-1] == ("up","left")


def test_emergency_stop_releases_held_button():
    backend=FakeMouse(); controller=MouseController(backend,drag_hold_seconds=.2)
    controller.arm(); pinch=SimpleNamespace(hands=(make_hand(gesture="pinch_index"),),timestamp=1.,events=(),zoom_delta=0.)
    controller.process(pinch,1.0); controller.process(pinch,1.3)
    controller.emergency_stop()
    assert backend.events[-1] == ("up","left")
    assert not controller.safety.ready


def test_application_launcher_requires_allowlisted_existing_executable(tmp_path:Path):
    exe=tmp_path/"trusted-tool.exe"; exe.write_bytes(b"not launched in unit tests")
    launcher=ApplicationLauncher(); app=launcher.add("Trusted Tool",exe)
    assert launcher.applications[0].executable == str(exe.resolve())
    with pytest.raises(PermissionError): launcher.launch(app,confirmed=False)
    with pytest.raises(ValueError): launcher.add("Missing",tmp_path/"missing.exe")
    with pytest.raises(PermissionError):
        ApplicationLauncher().launch(app,confirmed=True)


def test_settings_round_trip_is_validated(tmp_path:Path):
    path=tmp_path/"settings.json"
    settings=Settings(camera_index=4,mouse_sensitivity=99,brush_size=200)
    settings.validate(); settings.save(path)
    loaded=Settings.load(path)
    assert loaded.camera_index==4
    assert loaded.mouse_sensitivity==3.0
    assert loaded.brush_size==80


def test_all_twenty_scenes_build_real_geometry():
    assert len(SCENE_CLASSES)==20
    for scene_type in SCENE_CLASSES:
        frame=scene_type().build(1.25,{"hands":(),"quality":1})
        assert frame.title
        assert frame.objects or frame.lines or frame.points, scene_type.__name__
    for name in ("box","sphere","cylinder","torus","octahedron"):
        mesh=mesh_for(name,1)
        assert mesh.vertices.ndim==2 and mesh.vertices.shape[1]==6
        assert mesh.vertices.shape[0]>0 and np.isfinite(mesh.vertices).all()


def test_registry_rejects_control_characters_and_preserves_safe_labels():
    registry=GestureRegistry({"swipe_left":"previous_scene"})
    assert registry.resolve("swipe_left")=="previous_scene"
    with pytest.raises(ValueError): registry.bind("bad\nname","none")
