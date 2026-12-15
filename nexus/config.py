"""Persistent, validated NEXUS configuration."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
import json
import os
from pathlib import Path
from typing import Any


def user_data_dir() -> Path:
    """Return the per-user writable data directory (never the source tree)."""
    override = os.environ.get("NEXUS_DATA_DIR")
    if override:
        root = Path(override).expanduser()
    elif os.name == "nt":
        root = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / "NEXUS"
    elif os.name == "darwin":
        root = Path.home() / "Library" / "Application Support" / "NEXUS"
    else:
        root = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "nexus"
    root.mkdir(parents=True, exist_ok=True)
    return root


def config_file() -> Path:
    return user_data_dir() / "settings.json"


@dataclass
class Settings:
    # Capture and hand tracking
    camera_index: int = 0
    camera_width: int = 1280
    camera_height: int = 720
    target_processing_fps: int = 30
    mirror_camera: bool = True
    show_landmarks: bool = True
    tracking_sensitivity: float = 1.0
    smoothing_min_cutoff: float = 1.25
    smoothing_beta: float = 0.035
    pinch_enter_ratio: float = 0.36
    pinch_exit_ratio: float = 0.50
    gesture_min_frames: int = 3
    model_path: str = ""

    # Desktop control is deliberately opt-in
    mouse_control_enabled: bool = False
    keyboard_shortcuts_enabled: bool = False
    mouse_sensitivity: float = 1.0
    mouse_dead_zone: float = 0.012
    drag_hold_seconds: float = 0.42
    click_cooldown_seconds: float = 0.14
    cursor_trail: bool = True
    screen_bounds: list[float] = field(default_factory=lambda: [0.08, 0.08, 0.92, 0.92])
    screen_invert_x: bool = False
    screen_invert_y: bool = False

    # Drawing and rendering
    drawing_color: str = "#32e6ff"
    brush_size: int = 7
    auto_shape_correction: bool = True
    neon_drawing: bool = True
    render_quality: int = 2
    effects_intensity: float = 0.75

    # User-managed items. No machine-specific executables are assumed.
    applications: list[dict[str, str]] = field(default_factory=list)
    gesture_mappings: dict[str, str] = field(default_factory=lambda: {
        "open_palm": "pause_pointer",
        "closed_fist": "interaction_lock",
        "swipe_left": "previous_scene",
        "swipe_right": "next_scene",
    })
    recent_applications: list[str] = field(default_factory=list)

    @classmethod
    def load(cls, path: str | Path | None = None) -> "Settings":
        target = Path(path) if path else config_file()
        try:
            raw = json.loads(target.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise ValueError("settings root must be an object")
            accepted = {key: value for key, value in raw.items() if key in cls.__dataclass_fields__}
            settings = cls(**accepted)
            settings.validate()
            return settings
        except FileNotFoundError:
            return cls()
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            # A corrupt settings file should not prevent startup.
            return cls()

    def save(self, path: str | Path | None = None) -> Path:
        target = Path(path) if path else config_file()
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_suffix(target.suffix + ".tmp")
        temporary.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
        temporary.replace(target)
        return target

    def validate(self) -> None:
        self.camera_index = max(0, int(self.camera_index))
        self.camera_width = min(3840, max(320, int(self.camera_width)))
        self.camera_height = min(2160, max(240, int(self.camera_height)))
        self.target_processing_fps = min(60, max(5, int(self.target_processing_fps)))
        self.tracking_sensitivity = min(2.5, max(0.25, float(self.tracking_sensitivity)))
        self.smoothing_min_cutoff = min(10.0, max(0.1, float(self.smoothing_min_cutoff)))
        self.smoothing_beta = min(1.0, max(0.0, float(self.smoothing_beta)))
        self.pinch_enter_ratio = min(0.8, max(0.12, float(self.pinch_enter_ratio)))
        self.pinch_exit_ratio = max(self.pinch_enter_ratio + 0.04, min(1.0, float(self.pinch_exit_ratio)))
        self.gesture_min_frames = min(12, max(1, int(self.gesture_min_frames)))
        self.mouse_sensitivity = min(3.0, max(0.2, float(self.mouse_sensitivity)))
        self.mouse_dead_zone = min(0.1, max(0.0, float(self.mouse_dead_zone)))
        self.drag_hold_seconds = min(2.0, max(0.2, float(self.drag_hold_seconds)))
        self.click_cooldown_seconds = min(1.0, max(0.05, float(self.click_cooldown_seconds)))
        self.brush_size = min(80, max(1, int(self.brush_size)))
        self.render_quality = min(3, max(1, int(self.render_quality)))
        self.effects_intensity = min(1.0, max(0.0, float(self.effects_intensity)))
        if len(self.screen_bounds) != 4:
            self.screen_bounds = [0.08, 0.08, 0.92, 0.92]
        self.screen_bounds = [min(0.99, max(0.0, float(v))) for v in self.screen_bounds]
        if self.screen_bounds[2] <= self.screen_bounds[0] or self.screen_bounds[3] <= self.screen_bounds[1]:
            self.screen_bounds = [0.08, 0.08, 0.92, 0.92]
        self.screen_invert_x = bool(self.screen_invert_x)
        self.screen_invert_y = bool(self.screen_invert_y)
        if not isinstance(self.gesture_mappings, dict):
            self.gesture_mappings = {}
        if not isinstance(self.applications, list):
            self.applications = []
        if not isinstance(self.recent_applications, list):
            self.recent_applications = []

    def resolved_model_path(self) -> Path:
        if self.model_path:
            return Path(self.model_path).expanduser()
        return user_data_dir() / "models" / "hand_landmarker.task"
