"""Extensible gesture-to-command catalog with explicit validation."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


BUILTIN_GESTURES = (
    "open_palm", "closed_fist", "one_finger", "two_fingers", "three_fingers",
    "four_fingers", "five_fingers", "pinch_index", "pinch_middle", "pinch_ring",
    "combo_thumb_middle", "combo_thumb_ring", "combo_thumb_pinky",
    "combo_index_ring", "combo_index_pinky", "combo_middle_pinky",
    "combo_thumb_index_middle", "swipe_left", "swipe_right", "swipe_up",
    "swipe_down", "palm_rotate_left", "palm_rotate_right",
    "two_hand_separate", "two_hand_join", "two_hand_rotate_left",
    "two_hand_rotate_right", "circular_motion",
)
SAFE_ACTIONS = (
    "pause_pointer", "interaction_lock", "previous_scene", "next_scene",
    "toggle_effects", "select_item", "none",
    "shortcut:CTRL+C", "shortcut:CTRL+V", "shortcut:CTRL+X",
    "shortcut:CTRL+Z", "shortcut:CTRL+SHIFT+Z", "shortcut:CTRL+S",
    "shortcut:CTRL+T", "shortcut:ALT+TAB", "shortcut:WIN+D",
)


@dataclass(frozen=True)
class GestureBinding:
    gesture: str
    action: str
    description: str = ""
    enabled: bool = True


class GestureRegistry:
    """Stores validated names only; it never evaluates user-provided code."""

    def __init__(self, mappings: dict[str, str] | None = None) -> None:
        self._mappings: dict[str, str] = {}
        for gesture, action in (mappings or {}).items():
            self.bind(gesture, action)

    def bind(self, gesture: str, action: str) -> None:
        gesture, action = str(gesture).strip(), str(action).strip()
        if not gesture or len(gesture) > 80:
            raise ValueError("gesture name must be 1-80 characters")
        if not action or len(action) > 80:
            raise ValueError("action name must be 1-80 characters")
        # Custom command identifiers are inert labels. Execution still passes
        # through an application-specific allowlist/confirmation layer.
        if any(ord(ch) < 32 for ch in gesture + action):
            raise ValueError("control characters are not allowed")
        self._mappings[gesture] = action

    def unbind(self, gesture: str) -> None:
        self._mappings.pop(gesture, None)

    def resolve(self, gesture: str) -> str | None:
        return self._mappings.get(gesture)

    def bindings(self) -> tuple[GestureBinding, ...]:
        return tuple(GestureBinding(k, v) for k, v in sorted(self._mappings.items()))

    def to_dict(self) -> dict[str, str]:
        return dict(self._mappings)

    @classmethod
    def from_bindings(cls, bindings: Iterable[GestureBinding]) -> "GestureRegistry":
        return cls({item.gesture: item.action for item in bindings if item.enabled})
