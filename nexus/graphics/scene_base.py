"""Scene graph records and compact helpers for procedural 3D scene modules."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class SceneObject:
    mesh: str
    position: tuple[float, float, float]
    scale: tuple[float, float, float]
    color: tuple[float, float, float]
    rotation: tuple[float, float, float] = (0.0, 0.0, 0.0)
    alpha: float = 1.0
    emissive: float = 0.05


@dataclass
class SceneLine:
    points: tuple[tuple[float, float, float], ...]
    color: tuple[float, float, float]
    width: float = 1.5
    alpha: float = 0.8


@dataclass
class SceneFrame:
    objects: list[SceneObject] = field(default_factory=list)
    lines: list[SceneLine] = field(default_factory=list)
    points: list[tuple[tuple[float, float, float], tuple[float, float, float], float]] = field(default_factory=list)
    title: str = ""
    subtitle: str = ""


class SceneBase:
    scene_id = "base"
    title = "Scene"
    subtitle = "Procedural interactive 3D environment"
    accent = (0.10, 0.85, 1.0)

    def __init__(self) -> None:
        self.frame = SceneFrame(title=self.title, subtitle=self.subtitle)

    def begin(self) -> None:
        self.frame = SceneFrame(title=self.title, subtitle=self.subtitle)

    def add(self, mesh: str, position: tuple[float, float, float],
            scale: tuple[float, float, float], color: tuple[float, float, float],
            rotation: tuple[float, float, float] = (0.0, 0.0, 0.0),
            alpha: float = 1.0, emissive: float = 0.05) -> None:
        self.frame.objects.append(SceneObject(mesh, position, scale, color, rotation, alpha, emissive))

    def line(self, points: list[tuple[float, float, float]] | tuple[tuple[float, float, float], ...],
             color: tuple[float, float, float] | None = None,
             width: float = 1.5, alpha: float = 0.8) -> None:
        self.frame.lines.append(SceneLine(tuple(points), color or self.accent, width, alpha))

    def point(self, position: tuple[float, float, float],
              color: tuple[float, float, float] | None = None, size: float = 5.0) -> None:
        self.frame.points.append((position, color or self.accent, size))

    def build(self, elapsed: float, interaction: dict[str, Any] | None = None) -> SceneFrame:
        raise NotImplementedError
