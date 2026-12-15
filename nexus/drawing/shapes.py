"""Polyline simplification and conservative shape recognition."""
from __future__ import annotations

from dataclasses import dataclass
import math
import numpy as np


@dataclass(frozen=True)
class ShapeResult:
    kind: str
    points: tuple[tuple[float, float], ...]
    confidence: float


def _rdp(points: np.ndarray, epsilon: float) -> np.ndarray:
    if len(points) <= 2:
        return points
    start, end = points[0], points[-1]
    line = end - start
    denom = float(np.linalg.norm(line))
    if denom < 1e-9:
        distances = np.linalg.norm(points[1:-1] - start, axis=1)
    else:
        rel = points[1:-1] - start
        distances = np.abs(line[0] * rel[:, 1] - line[1] * rel[:, 0]) / denom
    if len(distances) == 0 or float(np.max(distances)) <= epsilon:
        return np.vstack((start, end))
    idx = int(np.argmax(distances)) + 1
    left = _rdp(points[:idx + 1], epsilon)
    right = _rdp(points[idx:], epsilon)
    return np.vstack((left[:-1], right))


def _point_tuple(point) -> tuple[float, float]:
    return float(point[0]), float(point[1])


def _resample_ellipse(x0: float, y0: float, x1: float, y1: float, count: int = 48) -> tuple[tuple[float, float], ...]:
    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    rx, ry = max(1.0, (x1 - x0) * 0.5), max(1.0, (y1 - y0) * 0.5)
    return tuple((cx + rx * math.cos(i * 2 * math.pi / count),
                  cy + ry * math.sin(i * 2 * math.pi / count)) for i in range(count + 1))


def recognize_shape(points: list[tuple[float, float]] | np.ndarray) -> ShapeResult | None:
    """Recognize lines, circles/ellipses, triangles, rectangles and arrows.

    The recognizer abstains on uncertain paths; hand-drawn freeform art is not
    forcibly snapped to a primitive.
    """
    p = np.asarray(points, dtype=float)
    if p.ndim != 2 or p.shape[0] < 6 or p.shape[1] != 2:
        return None
    mins, maxs = p.min(axis=0), p.max(axis=0)
    width, height = maxs - mins
    diagonal = float(np.linalg.norm(maxs - mins))
    if diagonal < 8:
        return None
    closed = float(np.linalg.norm(p[0] - p[-1])) < 0.16 * diagonal
    simplified = _rdp(p, max(2.0, diagonal * 0.035))
    if not closed:
        chord = float(np.linalg.norm(p[-1] - p[0]))
        path_len = float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum())
        if chord > 0 and path_len / chord < 1.14:
            return ShapeResult("line", (_point_tuple(p[0]), _point_tuple(p[-1])), 0.86)
        # An arrow is commonly drawn as shaft to tip, then two short wings.
        if len(simplified) >= 4 and path_len > 1.2 * chord:
            return ShapeResult("arrow", tuple(_point_tuple(v) for v in simplified), 0.70)
        return None

    aspect = width / max(height, 1e-6)
    # A circle/ellipse has a smooth closed contour and no strong corners.
    center = (mins + maxs) * 0.5
    radii = np.maximum((maxs - mins) * 0.5, 1e-6)
    norm = np.sqrt(np.sum(((p - center) / radii) ** 2, axis=1))
    radial_error = float(np.mean(np.abs(norm - 1.0)))
    if 0.45 <= aspect <= 2.2 and radial_error < 0.30 and len(simplified) > 5:
        ellipse = _resample_ellipse(float(mins[0]), float(mins[1]), float(maxs[0]), float(maxs[1]))
        return ShapeResult("circle", ellipse, max(0.62, 0.94 - radial_error))

    vertices = simplified[:-1] if len(simplified) > 3 and np.linalg.norm(simplified[0] - simplified[-1]) < 0.18 * diagonal else simplified
    if len(vertices) == 3:
        closed_points = tuple(_point_tuple(v) for v in np.vstack((vertices, vertices[0])))
        return ShapeResult("triangle", closed_points, 0.78)
    if len(vertices) == 4:
        return ShapeResult("rectangle", tuple(_point_tuple(v) for v in np.vstack((vertices, vertices[0]))), 0.75)
    return None
