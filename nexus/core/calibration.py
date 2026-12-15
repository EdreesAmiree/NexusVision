"""Screen mapping and a compact two-corner calibration helper."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

import numpy as np


@dataclass
class ScreenCalibration:
    x_min: float = 0.08
    y_min: float = 0.08
    x_max: float = 0.92
    y_max: float = 0.92
    sensitivity: float = 1.0
    dead_zone: float = 0.012
    invert_x: bool = False
    invert_y: bool = False
    last_input: tuple[float, float] | None = None
    last_output: tuple[int, int] | None = None

    @classmethod
    def from_bounds(cls, bounds: Iterable[float], sensitivity: float = 1.0,
                    dead_zone: float = 0.012, invert_x: bool = False,
                    invert_y: bool = False) -> "ScreenCalibration":
        values = list(bounds)
        if len(values) != 4:
            raise ValueError("bounds must contain x_min, y_min, x_max, y_max")
        return cls(*map(float, values), sensitivity=float(sensitivity), dead_zone=float(dead_zone),
                   invert_x=bool(invert_x), invert_y=bool(invert_y))

    def map_point(self, x: float, y: float, screen_width: int, screen_height: int,
                  *, mirror: bool = False) -> tuple[int, int]:
        if screen_width <= 0 or screen_height <= 0:
            raise ValueError("screen dimensions must be positive")
        x, y = float(x), float(y)
        if mirror:
            x = 1.0 - x
        if self.last_input is not None and self.last_output is not None:
            dx, dy = x - self.last_input[0], y - self.last_input[1]
            if abs(dx) < self.dead_zone and abs(dy) < self.dead_zone:
                return self.last_output
        # Sensitivity scales around the calibrated center while the final
        # clamp guarantees the pointer cannot escape the desktop.
        x = 0.5 + (x - 0.5) * self.sensitivity
        y = 0.5 + (y - 0.5) * self.sensitivity
        nx = (x - self.x_min) / max(1e-6, self.x_max - self.x_min)
        ny = (y - self.y_min) / max(1e-6, self.y_max - self.y_min)
        if self.invert_x:
            nx = 1.0 - nx
        if self.invert_y:
            ny = 1.0 - ny
        px = int(round(np.clip(nx, 0.0, 1.0) * (screen_width - 1)))
        py = int(round(np.clip(ny, 0.0, 1.0) * (screen_height - 1)))
        self.last_input = (float(x), float(y))
        self.last_output = (px, py)
        return px, py

    def reset_motion(self) -> None:
        self.last_input = self.last_output = None


@dataclass
class CalibrationSession:
    """Collect visible hand positions at screen targets and fit an affine map."""
    samples: list[tuple[tuple[float, float], tuple[float, float]]] = field(default_factory=list)

    def add_sample(self, camera_point: tuple[float, float], target_point: tuple[float, float]) -> None:
        self.samples.append((tuple(map(float, camera_point)), tuple(map(float, target_point))))

    def fit(self) -> np.ndarray:
        """Return a 2x3 affine map from normalized camera coordinates to screen.

        At least three non-collinear samples are required; four corners are
        recommended. Callers can persist the resulting matrix if desired.
        """
        if len(self.samples) < 3:
            raise ValueError("at least three calibration samples are required")
        src = np.array([[x, y, 1.0] for (x, y), _ in self.samples], dtype=float)
        dst = np.array([target for _, target in self.samples], dtype=float)
        if np.linalg.matrix_rank(src) < 3:
            raise ValueError("calibration samples are collinear")
        coeff, *_ = np.linalg.lstsq(src, dst, rcond=None)
        return coeff.T

    @staticmethod
    def apply(matrix: np.ndarray, point: tuple[float, float]) -> tuple[float, float]:
        result = np.asarray(matrix, dtype=float) @ np.array([point[0], point[1], 1.0])
        return float(result[0]), float(result[1])
