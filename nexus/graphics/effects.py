"""Stateful, hand-reactive particle trails and activation waves."""
from __future__ import annotations

from dataclasses import dataclass
import math
import random
import time


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    hue: float


class EffectsEngine:
    def __init__(self, seed: int = 42, max_particles: int = 420) -> None:
        self._rng = random.Random(seed)
        self.max_particles = max_particles
        self.particles: list[Particle] = []
        self.waves: list[tuple[float, float, float, float]] = []
        self._previous: dict[int, tuple[float, float]] = {}
        self._last_event: dict[int, float] = {}
        self.intensity = 0.75
        self.enabled = True

    def update(self, snapshot: object, dt: float | None = None) -> None:
        now = float(getattr(snapshot, "timestamp", time.monotonic()))
        dt = max(0.0, min(0.06, float(dt if dt is not None else 1 / 30)))
        if not self.enabled:
            self.particles.clear()
            self.waves.clear()
            return
        active_ids=set()
        for hand in getattr(snapshot, "hands", ()):
            active_ids.add(hand.track_id)
            tip = hand.index_tip
            previous = self._previous.get(hand.track_id)
            if previous is not None:
                dx, dy = tip[0] - previous[0], tip[1] - previous[1]
                speed = math.hypot(dx, dy)
                count = min(10, int(speed * 180 * self.intensity))
                for _ in range(count):
                    jitter = 0.003 + speed * 0.02
                    self.particles.append(Particle(
                        tip[0] + self._rng.uniform(-jitter, jitter),
                        tip[1] + self._rng.uniform(-jitter, jitter),
                        dx * self._rng.uniform(-0.3, 0.3), dy * self._rng.uniform(-0.3, 0.3),
                        self._rng.uniform(0.35, 0.95), self._rng.uniform(0.48, 0.72)))
            self._previous[hand.track_id] = tip
            if hand.stable_gesture.startswith("pinch") and now - self._last_event.get(hand.track_id, -1e9) > 0.45:
                self.waves.append((tip[0], tip[1], 0.0, 0.9))
                self._last_event[hand.track_id] = now
        for track_id in set(self._previous) - active_ids:
            self._previous.pop(track_id,None)
            self._last_event.pop(track_id,None)
        self.particles = [p for p in self.particles if p.life > 0.0][-self.max_particles:]
        for p in self.particles:
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.life -= dt
            p.vx *= 0.985
            p.vy *= 0.985
        self.waves = [(x, y, radius + dt * 0.55, life - dt) for x, y, radius, life in self.waves if life > dt]

    def reset(self) -> None:
        self.particles.clear(); self.waves.clear(); self._previous.clear(); self._last_event.clear()

    def normalized_particles(self) -> tuple[tuple[float, float, float], ...]:
        return tuple((p.x, p.y, max(0.0, p.life)) for p in self.particles)
