"""Temporally validated static and dynamic hand gesture recognition."""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
import math
import time
from typing import Iterable

import numpy as np

from .landmarks import HandState


@dataclass(slots=True)
class GestureSnapshot:
    hands: tuple[HandState, ...]
    active_gesture: str
    events: tuple[str, ...]
    zoom_delta: float = 0.0
    confidence: float = 0.0
    timestamp: float = 0.0
    fps: float = 0.0
    two_hand_rotation: float = 0.0


class _Stability:
    def __init__(self) -> None:
        self.candidate = "unknown"
        self.count = 0
        self.stable = "unknown"

    def update(self, value: str, required: int) -> str:
        if value == self.candidate:
            self.count += 1
        else:
            self.candidate, self.count = value, 1
        if self.count >= required:
            self.stable = value
        return self.stable


class GestureEngine:
    """Adds debounce, motion events, confidence and two-hand deltas."""

    def __init__(self, min_frames: int = 3, swipe_threshold: float = 0.23,
                 debounce_seconds: float = 0.42) -> None:
        self.min_frames = max(1, int(min_frames))
        self.swipe_threshold = float(swipe_threshold)
        self.debounce_seconds = float(debounce_seconds)
        self._stability: dict[int, _Stability] = defaultdict(_Stability)
        self._history: dict[int, deque[tuple[float, float, float]]] = defaultdict(lambda: deque(maxlen=24))
        self._last_angle: dict[int, tuple[float, float]] = {}
        self._last_event: dict[str, float] = {}
        self._last_two_hand_span: float | None = None
        self._last_two_hand_angle: float | None = None
        self._two_hand_anchor: float | None = None
        self._two_hand_direction = 0

    @staticmethod
    def _wrap_angle(angle: float) -> float:
        return (angle + math.pi) % (2.0 * math.pi) - math.pi

    def _emit(self, event: str, now: float) -> bool:
        if now - self._last_event.get(event, -1e9) < self.debounce_seconds:
            return False
        self._last_event[event] = now
        return True

    def reset(self) -> None:
        self._stability.clear()
        self._history.clear()
        self._last_angle.clear()
        self._last_event.clear()
        self._last_two_hand_span = self._last_two_hand_angle = self._two_hand_anchor = None
        self._two_hand_direction = 0

    def update(self, hands: Iterable[HandState], timestamp: float | None = None) -> GestureSnapshot:
        now = float(timestamp if timestamp is not None else time.monotonic())
        current = tuple(hands)
        seen: set[int] = set()
        stable_hands: list[HandState] = []
        events: list[str] = []

        for hand in current:
            seen.add(hand.track_id)
            stable = self._stability[hand.track_id].update(hand.raw_gesture, self.min_frames)
            stable_hands.append(hand.with_stable_gesture(stable))
            history = self._history[hand.track_id]
            history.append((now, hand.center[0], hand.center[1]))
            # Circular motion is checked before a swipe; a loop has a large
            # path length but a small net chord and must not become a swipe.
            circular = False
            if len(history) >= 8:
                trail = np.asarray([(x, y) for _, x, y in history], dtype=float)
                age = now - history[0][0]
                center = np.mean(trail, axis=0)
                radii = np.linalg.norm(trail - center, axis=1)
                mean_radius = float(np.mean(radii))
                if 0.38 <= age <= 0.72 and mean_radius > 0.035:
                    angles = np.arctan2(trail[:, 1] - center[1], trail[:, 0] - center[0])
                    turns = sum(self._wrap_angle(float(b - a)) for a, b in zip(angles, angles[1:]))
                    radial_cv = float(np.std(radii) / max(mean_radius, 1e-6))
                    if abs(turns) >= 2.7 and radial_cv < 0.78:
                        if self._emit("circular_motion", now):
                            events.append("circular_motion")
                        history.clear()
                        circular = True
            # A deliberate swipe is validated over a short, mostly straight
            # trajectory, not a noisy single-frame velocity spike.
            if not circular and len(history) >= 3:
                old = history[0]
                age = now - old[0]
                if 0.12 <= age <= 0.65:
                    dx, dy = hand.center[0] - old[1], hand.center[1] - old[2]
                    trail = np.asarray([(x, y) for _, x, y in history], dtype=float)
                    path_length = float(np.linalg.norm(np.diff(trail, axis=0), axis=1).sum())
                    chord = max(1e-4, math.hypot(dx, dy))
                    straightness = path_length / chord
                    if straightness < 1.38 and abs(dx) >= self.swipe_threshold and abs(dx) > 1.25 * abs(dy):
                        event = "swipe_right" if dx > 0 else "swipe_left"
                        if self._emit(event, now):
                            events.append(event)
                        history.clear()
                    elif straightness < 1.38 and abs(dy) >= self.swipe_threshold and abs(dy) > 1.25 * abs(dx):
                        event = "swipe_down" if dy > 0 else "swipe_up"
                        if self._emit(event, now):
                            events.append(event)
                        history.clear()
                elif age > 0.72:
                    history.popleft()

            previous = self._last_angle.get(hand.track_id)
            if previous is not None:
                old_t, old_a = previous
                dt = now - old_t
                da = self._wrap_angle(hand.palm_angle - old_a)
                if dt > 0.02 and abs(da / dt) > 1.55:
                    event = "palm_rotate_left" if da < 0 else "palm_rotate_right"
                    if self._emit(event, now):
                        events.append(event)
            self._last_angle[hand.track_id] = (now, hand.palm_angle)

        # Remove stale temporal state to prevent IDs from inheriting old poses.
        for track_id in list(self._stability):
            if track_id not in seen:
                self._stability.pop(track_id, None)
                self._history.pop(track_id, None)
                self._last_angle.pop(track_id, None)

        zoom_delta = 0.0
        two_hand_rotation = 0.0
        if len(stable_hands) >= 2:
            a, b = stable_hands[:2]
            dx_h, dy_h = b.center[0] - a.center[0], b.center[1] - a.center[1]
            span = math.hypot(dx_h, dy_h)
            pair_angle = math.atan2(dy_h, dx_h)
            if self._last_two_hand_span is not None:
                delta = span - self._last_two_hand_span
                zoom_delta = float(np.clip(delta * 4.0, -0.15, 0.15))
                direction = 1 if delta > 0.012 else (-1 if delta < -0.012 else 0)
                if direction and direction != self._two_hand_direction:
                    self._two_hand_anchor = span
                self._two_hand_direction = direction
                if self._two_hand_anchor is not None:
                    total = span - self._two_hand_anchor
                    if total > 0.10 and self._emit("two_hand_separate", now):
                        events.append("two_hand_separate")
                        self._two_hand_anchor = span
                    elif total < -0.10 and self._emit("two_hand_join", now):
                        events.append("two_hand_join")
                        self._two_hand_anchor = span
            if self._last_two_hand_angle is not None:
                two_hand_rotation = self._wrap_angle(pair_angle - self._last_two_hand_angle)
                if abs(two_hand_rotation) > 0.18:
                    event = "two_hand_rotate_left" if two_hand_rotation < 0 else "two_hand_rotate_right"
                    if self._emit(event, now):
                        events.append(event)
            self._last_two_hand_span = span
            self._last_two_hand_angle = pair_angle
        else:
            self._last_two_hand_span = self._last_two_hand_angle = self._two_hand_anchor = None
            self._two_hand_direction = 0

        # The more confident hand is the active one; dynamic events override
        # static labels for the brief frame on which they occur.
        active = "Tracking lost" if not stable_hands else max(stable_hands, key=lambda h: h.confidence).stable_gesture
        if events:
            active = events[-1].replace("_", " ").title()
        confidence = float(np.mean([h.confidence for h in stable_hands])) if stable_hands else 0.0
        return GestureSnapshot(tuple(stable_hands), active, tuple(events), zoom_delta,
                               confidence, now, two_hand_rotation=two_hand_rotation)
