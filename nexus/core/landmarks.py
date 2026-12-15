"""Landmark math and immutable-ish hand observation records."""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from typing import Iterable

import numpy as np


# MediaPipe Hands landmark indices: wrist, then thumb/index/middle/ring/pinky.
HAND_CONNECTIONS: tuple[tuple[int, int], ...] = (
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20), (0, 17),
)
FINGERTIP_INDICES = (4, 8, 12, 16, 20)


def _distance(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.linalg.norm(np.asarray(a, dtype=float)[:2] - np.asarray(b, dtype=float)[:2]))


def joint_angle(a: np.ndarray, b: np.ndarray, c: np.ndarray) -> float:
    """Angle ABC in degrees, robust to degenerate/occluded points."""
    va = np.asarray(a, dtype=float)[:2] - np.asarray(b, dtype=float)[:2]
    vc = np.asarray(c, dtype=float)[:2] - np.asarray(b, dtype=float)[:2]
    denom = float(np.linalg.norm(va) * np.linalg.norm(vc))
    if denom < 1e-9:
        return 0.0
    cosine = float(np.clip(np.dot(va, vc) / denom, -1.0, 1.0))
    return math.degrees(math.acos(cosine))


def finger_extension_states(landmarks: np.ndarray | Iterable[Iterable[float]]) -> tuple[bool, bool, bool, bool, bool]:
    """Return thumb/index/middle/ring/pinky extension using joint geometry.

    The four long fingers use a straightness test at the PIP joint plus a
    reach test relative to the MCP. This is substantially less sensitive to
    camera rotation than testing image-space y coordinates alone.
    """
    p = np.asarray(landmarks, dtype=float).reshape(21, -1)
    palm_width = max(_distance(p[5], p[17]), 1e-5)
    thumb_open = (
        joint_angle(p[1], p[2], p[3]) > 125.0
        and _distance(p[4], p[5]) > 0.48 * palm_width
    )
    states = [thumb_open]
    for mcp, pip, dip, tip in ((5, 6, 7, 8), (9, 10, 11, 12),
                               (13, 14, 15, 16), (17, 18, 19, 20)):
        angle = joint_angle(p[mcp], p[pip], p[dip])
        reach = _distance(p[tip], p[mcp])
        segment = max(_distance(p[pip], p[mcp]), 1e-5)
        states.append(angle >= 148.0 and reach >= 0.85 * segment)
    return tuple(bool(v) for v in states)  # type: ignore[return-value]


def pinch_ratio(landmarks: np.ndarray, fingertip_index: int) -> float:
    p = np.asarray(landmarks, dtype=float).reshape(21, -1)
    palm_width = max(_distance(p[5], p[17]), 1e-5)
    return _distance(p[4], p[fingertip_index]) / palm_width


def classify_hand_gesture(fingers: tuple[bool, bool, bool, bool, bool],
                          index_pinch: bool = False,
                          middle_pinch: bool = False,
                          ring_pinch: bool = False) -> str:
    """Static gesture candidate, with explicit pinches taking precedence."""
    if index_pinch:
        return "pinch_index"
    if middle_pinch:
        return "pinch_middle"
    if ring_pinch:
        return "pinch_ring"
    count = sum(fingers)
    if count == 0:
        return "closed_fist"
    if count == 5:
        return "open_palm"
    if fingers == (False, True, False, False, False):
        return "one_finger"
    if fingers == (False, True, True, False, False):
        return "two_fingers"
    if fingers == (False, True, True, True, False):
        return "three_fingers"
    if count == 4 and fingers in ((True, True, True, True, False),
                                 (False, True, True, True, True)):
        return "four_fingers"
    names = ("thumb", "index", "middle", "ring", "pinky")
    active = [name for name, is_open in zip(names, fingers) if is_open]
    return "combo_" + "_".join(active) if active else "closed_fist"


@dataclass(slots=True)
class HandState:
    track_id: int
    handedness: str
    confidence: float
    landmarks: np.ndarray
    fingers: tuple[bool, bool, bool, bool, bool]
    pinch_index: bool = False
    pinch_middle: bool = False
    pinch_ring: bool = False
    palm_angle: float = 0.0
    center: tuple[float, float] = (0.5, 0.5)
    velocity: tuple[float, float] = (0.0, 0.0)
    raw_gesture: str = "unknown"
    stable_gesture: str = "unknown"

    def __post_init__(self) -> None:
        self.landmarks = np.asarray(self.landmarks, dtype=np.float32).reshape(21, -1)
        if self.landmarks.shape[1] < 3:
            self.landmarks = np.pad(self.landmarks, ((0, 0), (0, 3 - self.landmarks.shape[1])))
        self.confidence = float(np.clip(self.confidence, 0.0, 1.0))
        self.fingers = tuple(bool(v) for v in self.fingers)  # type: ignore[assignment]

    @property
    def open_palm(self) -> bool:
        return self.stable_gesture == "open_palm" or all(self.fingers)

    @property
    def closed_fist(self) -> bool:
        return self.stable_gesture == "closed_fist" or not any(self.fingers)

    @property
    def pointing(self) -> bool:
        return self.stable_gesture in ("one_finger", "index_pointing") or (
            self.fingers[1] and not any(self.fingers[2:]) and not self.pinch_index
        )

    @property
    def two_finger_scroll(self) -> bool:
        if (self.pinch_index or self.pinch_middle or self.pinch_ring
                or self.stable_gesture.startswith("pinch")):
            return False
        return self.stable_gesture == "two_fingers" or (
            self.fingers[1] and self.fingers[2] and not any(self.fingers[3:])
        )

    @property
    def active_pinch(self) -> str | None:
        if self.pinch_index:
            return "left"
        if self.pinch_middle:
            return "right"
        return None

    @property
    def thumb_tip(self) -> tuple[float, float]:
        return float(self.landmarks[4, 0]), float(self.landmarks[4, 1])

    @property
    def index_tip(self) -> tuple[float, float]:
        return float(self.landmarks[8, 0]), float(self.landmarks[8, 1])

    def with_stable_gesture(self, gesture: str) -> "HandState":
        return replace(self, stable_gesture=gesture)


def make_hand_state(track_id: int, handedness: str, confidence: float,
                    landmarks: np.ndarray, pinch_enter: float = 0.36,
                    pinch_exit: float = 0.50,
                    previous_pinches: tuple[bool, bool, bool] = (False, False, False),
                    previous_center: tuple[float, float] | None = None,
                    dt: float = 1 / 30) -> HandState:
    """Calculate finger, pinch, orientation and motion features for a hand."""
    p = np.asarray(landmarks, dtype=np.float32).reshape(21, -1)
    if p.shape[1] < 3:
        p = np.pad(p, ((0, 0), (0, 3 - p.shape[1])))
    fingers = finger_extension_states(p)
    ratios = (pinch_ratio(p, 8), pinch_ratio(p, 12), pinch_ratio(p, 16))
    pins = tuple(
        ratio <= (pinch_exit if was_on else pinch_enter)
        for ratio, was_on in zip(ratios, previous_pinches)
    )
    # Palm center is the average of wrist and MCP joints; use normalized XY.
    center = np.mean(p[[0, 5, 9, 13, 17], :2], axis=0)
    angle = math.atan2(float(p[5, 1] - p[17, 1]), float(p[5, 0] - p[17, 0]))
    dt = max(1e-3, float(dt))
    if previous_center is None:
        velocity = (0.0, 0.0)
    else:
        velocity = ((float(center[0]) - previous_center[0]) / dt,
                    (float(center[1]) - previous_center[1]) / dt)
    candidate = classify_hand_gesture(fingers, *pins)
    return HandState(
        track_id=track_id,
        handedness=handedness,
        confidence=confidence,
        landmarks=p,
        fingers=fingers,
        pinch_index=pins[0],
        pinch_middle=pins[1],
        pinch_ring=pins[2],
        palm_angle=angle,
        center=(float(center[0]), float(center[1])),
        velocity=velocity,
        raw_gesture=candidate,
        stable_gesture=candidate,
    )
