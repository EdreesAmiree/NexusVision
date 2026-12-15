"""Adaptive One Euro filtering for stable, low-latency landmark motion."""
from __future__ import annotations

import math
import time
from typing import Any

import numpy as np


def _alpha(cutoff: float, dt: float) -> float:
    tau = 1.0 / (2.0 * math.pi * max(cutoff, 1e-6))
    return 1.0 / (1.0 + tau / max(dt, 1e-6))


class OneEuroFilter:
    """One Euro filter supporting scalars and NumPy vectors.

    ``min_cutoff`` controls stationary smoothing and ``beta`` increases the
    cutoff with speed, reducing latency during deliberate fast movement.
    """

    def __init__(self, min_cutoff: float = 1.25, beta: float = 0.035,
                 derivative_cutoff: float = 1.0) -> None:
        self.min_cutoff = float(min_cutoff)
        self.beta = float(beta)
        self.derivative_cutoff = float(derivative_cutoff)
        self._x_prev: np.ndarray | float | None = None
        self._dx_prev: np.ndarray | float | None = None
        self._time_prev: float | None = None

    def reset(self) -> None:
        self._x_prev = self._dx_prev = self._time_prev = None

    def __call__(self, value: Any, timestamp: float | None = None) -> Any:
        return self.filter(value, timestamp)

    def filter(self, value: Any, timestamp: float | None = None) -> Any:
        scalar = np.isscalar(value)
        x = float(value) if scalar else np.asarray(value, dtype=np.float64)
        now = float(timestamp if timestamp is not None else time.monotonic())
        if self._x_prev is None or self._time_prev is None:
            self._x_prev = x if scalar else x.copy()
            self._dx_prev = 0.0 if scalar else np.zeros_like(x)
            self._time_prev = now
            return float(x) if scalar else x.copy()

        dt = max(1e-4, min(0.25, now - self._time_prev))
        dx = (x - self._x_prev) / dt
        a_d = _alpha(self.derivative_cutoff, dt)
        dx_hat = a_d * dx + (1.0 - a_d) * self._dx_prev
        cutoff = self.min_cutoff + self.beta * np.abs(dx_hat)
        # Vector-valued signals use a shared cutoff based on vector speed.
        if not scalar:
            cutoff = self.min_cutoff + self.beta * float(np.linalg.norm(dx_hat))
        a = _alpha(float(cutoff) if np.isscalar(cutoff) else cutoff, dt)
        x_hat = a * x + (1.0 - a) * self._x_prev
        self._x_prev = float(x_hat) if scalar else np.asarray(x_hat).copy()
        self._dx_prev = float(dx_hat) if scalar else np.asarray(dx_hat).copy()
        self._time_prev = now
        return float(x_hat) if scalar else np.asarray(x_hat).copy()


class LandmarkSmoother:
    """Per-landmark One Euro filters for an ``N x 3`` point array."""

    def __init__(self, count: int = 21, min_cutoff: float = 1.25, beta: float = 0.035) -> None:
        self.filters = [OneEuroFilter(min_cutoff, beta) for _ in range(count * 3)]
        self.count = count

    def reset(self) -> None:
        for item in self.filters:
            item.reset()

    def filter(self, points: np.ndarray, timestamp: float) -> np.ndarray:
        arr = np.asarray(points, dtype=np.float64).reshape(self.count, 3)
        out = np.empty_like(arr)
        for i, value in enumerate(arr.flat):
            out.flat[i] = self.filters[i].filter(float(value), timestamp)
        return out
