"""Undoable multi-hand drawing state and gesture-driven stroke interpolation."""
from __future__ import annotations

from dataclasses import dataclass, field
import copy
import math
from typing import Iterable

from .shapes import recognize_shape


@dataclass
class Stroke:
    points: list[tuple[float, float]]
    color: str
    width: float
    tool: str = "pen"
    glow: bool = False
    owner_id: int = 0
    recognized_shape: str | None = None


class DrawingEngine:
    def __init__(self, color: str = "#32e6ff", width: float = 7.0,
                 auto_shape: bool = True, neon: bool = True) -> None:
        self.color, self.width = color, float(width)
        self.auto_shape, self.neon = bool(auto_shape), bool(neon)
        self.strokes: list[Stroke] = []
        self._active: dict[int, Stroke] = {}
        self._last_erase: dict[int, tuple[float, float]] = {}
        self._undo: list[list[Stroke]] = []
        self._redo: list[list[Stroke]] = []
        self.max_history = 80

    def _snapshot(self) -> None:
        self._undo.append(copy.deepcopy(self.strokes))
        if len(self._undo) > self.max_history:
            self._undo.pop(0)
        self._redo.clear()

    def begin_stroke(self, owner_id: int, point: tuple[float, float], *,
                     color: str | None = None, width: float | None = None,
                     tool: str = "pen") -> None:
        owner_id = int(owner_id)
        if owner_id in self._active:
            return
        self._snapshot()
        if tool == "eraser":
            self._last_erase[owner_id] = tuple(map(float, point))
            self.erase_at(point, width or self.width * 2.5, record=False)
            return
        stroke = Stroke([tuple(map(float, point))], color or self.color,
                        float(width if width is not None else self.width),
                        tool=tool, glow=self.neon, owner_id=owner_id)
        self._active[owner_id] = stroke

    def add_point(self, owner_id: int, point: tuple[float, float]) -> None:
        owner_id = int(owner_id)
        point = tuple(map(float, point))
        if owner_id in self._last_erase:
            previous = self._last_erase[owner_id]
            distance = math.dist(previous, point)
            steps = max(1, int(distance / max(2.0, self.width)))
            for step in range(1, steps + 1):
                t = step / steps
                self.erase_at((previous[0] + t * (point[0] - previous[0]),
                               previous[1] + t * (point[1] - previous[1])), self.width * 2.5, record=False)
            self._last_erase[owner_id] = point
            return
        stroke = self._active.get(owner_id)
        if stroke is None:
            return
        last = stroke.points[-1]
        distance = math.dist(last, point)
        if distance < max(1.2, stroke.width * 0.12):
            return
        # Interpolate to prevent gaps at high webcam frame rates or fast motion.
        steps = max(1, int(distance / max(2.0, stroke.width * 0.42)))
        for step in range(1, steps + 1):
            t = step / steps
            stroke.points.append((last[0] + (point[0] - last[0]) * t,
                                  last[1] + (point[1] - last[1]) * t))

    def end_stroke(self, owner_id: int) -> Stroke | None:
        owner_id = int(owner_id)
        self._last_erase.pop(owner_id, None)
        stroke = self._active.pop(owner_id, None)
        if stroke is None:
            return None
        if stroke.tool in {"line", "rectangle", "circle", "triangle", "arrow"} and len(stroke.points) >= 2:
            first, last = stroke.points[0], stroke.points[-1]
            x0, y0 = first
            x1, y1 = last
            if stroke.tool == "line":
                stroke.points = [first, last]
            elif stroke.tool == "rectangle":
                stroke.points = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
            elif stroke.tool == "circle":
                cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
                rx, ry = abs(x1 - x0) / 2, abs(y1 - y0) / 2
                stroke.points = [(cx + rx * math.cos(i * math.pi / 24),
                                  cy + ry * math.sin(i * math.pi / 24)) for i in range(49)]
            elif stroke.tool == "triangle":
                stroke.points = [(x0, y1), ((x0 + x1) / 2, y0), (x1, y1), (x0, y1)]
            elif stroke.tool == "arrow":
                dx, dy = x1 - x0, y1 - y0
                length = max(1.0, math.hypot(dx, dy))
                ux, uy = dx / length, dy / length
                head = min(28.0, length * 0.22)
                nx, ny = -uy, ux
                tip = (x1, y1)
                stroke.points = [first, tip,
                                 (x1 - ux * head + nx * head * 0.55, y1 - uy * head + ny * head * 0.55),
                                 tip,
                                 (x1 - ux * head - nx * head * 0.55, y1 - uy * head - ny * head * 0.55)]
        elif self.auto_shape:
            shape = recognize_shape(stroke.points)
            if shape and shape.confidence >= 0.68:
                stroke.points = list(shape.points)
                stroke.recognized_shape = shape.kind
        if len(stroke.points) >= 1:
            self.strokes.append(stroke)
            return stroke
        return None

    def erase_at(self, point: tuple[float, float], radius: float, *, record: bool = True) -> int:
        if record:
            self._snapshot()
        x, y = point
        before = len(self.strokes)
        kept: list[Stroke] = []
        for stroke in self.strokes:
            threshold = radius + stroke.width * 0.5
            if len(stroke.points) == 1:
                hit = math.dist(stroke.points[0], (x, y)) <= threshold
            else:
                hit = False
                for a, b in zip(stroke.points, stroke.points[1:]):
                    dx, dy = b[0] - a[0], b[1] - a[1]
                    length2 = dx * dx + dy * dy
                    if length2 <= 1e-9:
                        distance = math.dist(a, (x, y))
                    else:
                        t = max(0.0, min(1.0, ((x - a[0]) * dx + (y - a[1]) * dy) / length2))
                        projection = (a[0] + t * dx, a[1] + t * dy)
                        distance = math.dist(projection, (x, y))
                    if distance <= threshold:
                        hit = True
                        break
            if hit:
                continue
            kept.append(stroke)
        self.strokes = kept
        return before - len(kept)

    def clear(self) -> None:
        if self.strokes or self._active:
            self._snapshot()
            self.strokes.clear()
            self._active.clear()
            self._last_erase.clear()

    def undo(self) -> bool:
        if not self._undo:
            return False
        self._redo.append(copy.deepcopy(self.strokes))
        self.strokes = self._undo.pop()
        self._active.clear()
        self._last_erase.clear()
        return True

    def redo(self) -> bool:
        if not self._redo:
            return False
        self._undo.append(copy.deepcopy(self.strokes))
        self.strokes = self._redo.pop()
        self._active.clear()
        return True

    def all_strokes(self) -> tuple[Stroke, ...]:
        return tuple(self.strokes) + tuple(self._active.values())
