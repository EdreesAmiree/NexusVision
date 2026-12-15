"""Gesture-driven cursor, click, drag and scroll control with fail-safe release."""
from __future__ import annotations

from dataclasses import dataclass
import os
import time
from typing import Protocol

from ..core.calibration import ScreenCalibration
from ..core.gesture_engine import GestureSnapshot
from ..core.landmarks import HandState
from .safety import SafetyController


class MouseBackend(Protocol):
    def screen_size(self) -> tuple[int, int]: ...
    def move(self, x: int, y: int) -> None: ...
    def button_down(self, button: str) -> None: ...
    def button_up(self, button: str) -> None: ...
    def click(self, button: str) -> None: ...
    def scroll(self, amount: int) -> None: ...


class SystemMouseBackend:
    """Use Win32 User32 APIs on Windows; pyautogui is a non-Windows fallback."""
    def __init__(self) -> None:
        self._user32 = None
        self._pyautogui = None
        if os.name == "nt":
            import ctypes
            self._ctypes = ctypes
            self._user32 = ctypes.windll.user32
        else:
            try:
                import pyautogui
                pyautogui.FAILSAFE = True
                self._pyautogui = pyautogui
            except Exception as exc:
                raise RuntimeError("Mouse control on this platform requires pyautogui") from exc

    def screen_size(self) -> tuple[int, int]:
        if self._user32:
            # GetSystemMetrics values 78/79 describe the complete virtual desktop.
            return int(self._user32.GetSystemMetrics(78)), int(self._user32.GetSystemMetrics(79))
        return int(self._pyautogui.size().width), int(self._pyautogui.size().height)

    def move(self, x: int, y: int) -> None:
        if self._user32:
            # Convert from virtual-screen coordinates for multi-monitor layouts.
            left, top = int(self._user32.GetSystemMetrics(76)), int(self._user32.GetSystemMetrics(77))
            self._user32.SetCursorPos(int(x + left), int(y + top))
        else:
            self._pyautogui.moveTo(int(x), int(y), _pause=False)

    def button_down(self, button: str) -> None:
        if self._user32:
            flags = {"left": 0x0002, "right": 0x0008}
            self._user32.mouse_event(flags[button], 0, 0, 0, 0)
        else:
            self._pyautogui.mouseDown(button=button)

    def button_up(self, button: str) -> None:
        if self._user32:
            flags = {"left": 0x0004, "right": 0x0010}
            self._user32.mouse_event(flags[button], 0, 0, 0, 0)
        else:
            self._pyautogui.mouseUp(button=button)

    def click(self, button: str) -> None:
        self.button_down(button)
        self.button_up(button)

    def scroll(self, amount: int) -> None:
        if self._user32:
            self._user32.mouse_event(0x0800, 0, 0, int(amount * 120), 0)
        else:
            self._pyautogui.scroll(int(amount))


@dataclass(slots=True)
class MouseStatus:
    enabled: bool = False
    locked: bool = False
    cursor: tuple[int, int] | None = None
    gesture: str = "Disarmed"
    dragging: bool = False


class MouseController:
    def __init__(self, backend: MouseBackend | None = None,
                 calibration: ScreenCalibration | None = None,
                 *, drag_hold_seconds: float = 0.42,
                 click_cooldown_seconds: float = 0.14,
                 scroll_gain: float = 850.0) -> None:
        self.backend = backend
        self.calibration = calibration or ScreenCalibration()
        self.safety = SafetyController()
        self.drag_hold_seconds = float(drag_hold_seconds)
        self.click_cooldown_seconds = float(click_cooldown_seconds)
        self.scroll_gain = float(scroll_gain)
        self.status = MouseStatus()
        self._pinch_started: float | None = None
        self._pinch_button: str | None = None
        self._drag_button: str | None = None
        self._last_click = 0.0
        self._last_scroll_y: float | None = None
        self._last_scroll_at = 0.0
        self._last_move: tuple[int, int] | None = None

    def _ensure_backend(self) -> MouseBackend:
        if self.backend is None:
            self.backend = SystemMouseBackend()
        return self.backend

    def arm(self) -> None:
        self._ensure_backend()
        self.safety.arm()
        self.status.enabled = True
        self.status.locked = False
        self.status.gesture = "Armed — point with index finger"

    def disarm(self, reason: str = "Disarmed") -> None:
        self.safety.disarm(reason)
        self._release_drag()
        self._reset_transients()
        self.status.enabled = False
        self.status.gesture = reason

    def emergency_stop(self) -> None:
        self.safety.emergency_stop()
        self._release_drag()
        self._reset_transients()
        self.status.enabled = False
        self.status.locked = True
        self.status.gesture = self.safety.reason

    def pause_for_mode(self) -> None:
        """Release all transient input while preserving the user's armed state."""
        self._reset_transients()
        self.status.dragging = False
        self.status.gesture = "Paused for the active gesture mode"

    def set_calibration(self, calibration: ScreenCalibration) -> None:
        self.calibration = calibration
        self.calibration.reset_motion()

    def _release_drag(self) -> None:
        if self._drag_button:
            try:
                self._ensure_backend().button_up(self._drag_button)
            except Exception:
                pass
        self._drag_button = None
        self.status.dragging = False

    def _reset_transients(self) -> None:
        self._release_drag()
        self._pinch_started = None
        self._pinch_button = None
        self._last_scroll_y = None
        self._last_move = None
        self.calibration.reset_motion()

    @staticmethod
    def _control_hand(hands: tuple[HandState, ...]) -> HandState | None:
        if not hands:
            return None
        # Prefer the right hand when handedness is confidently available,
        # otherwise use the highest-confidence track.
        return next((h for h in hands if h.handedness.lower() == "right"),
                    max(hands, key=lambda item: item.confidence))

    def process(self, snapshot: GestureSnapshot, now: float | None = None) -> MouseStatus:
        now = float(now if now is not None else time.monotonic())
        allowed = self.safety.observe(snapshot, now)
        self.status.enabled = allowed
        self.status.locked = self.safety.locked
        if not allowed:
            self._release_drag()
            self._reset_transients()
            self.status.gesture = self.safety.reason
            return self.status

        hand = self._control_hand(snapshot.hands)
        if hand is None:
            self._release_drag()
            self._reset_transients()
            self.status.gesture = "Tracking lost — button released"
            return self.status

        if hand.stable_gesture == "closed_fist":
            self._release_drag()
            self.status.gesture = "Safety fist — hold to lock"
            return self.status
        if hand.stable_gesture == "open_palm":
            self._release_drag()
            self._pinch_started = None
            self._pinch_button = None
            self.status.gesture = "Open palm — pointer paused"
            return self.status

        backend = self._ensure_backend()
        width, height = backend.screen_size()
        x, y = hand.index_tip
        cursor = self.calibration.map_point(x, y, width, height)
        self.status.cursor = cursor

        # Two-finger scroll uses intentional vertical movement; scroll is
        # rate-limited and only emitted after enough travel to reject jitter.
        if hand.two_finger_scroll and self._pinch_started is None and len(hand.landmarks) == 21:
            current_y = hand.center[1]
            if self._last_scroll_y is not None:
                dy = current_y - self._last_scroll_y
                dt = max(0.03, now - self._last_scroll_at)
                if abs(dy) > 0.012 and abs(dy / dt) > 0.035:
                    amount = int(max(-8, min(8, -dy * self.scroll_gain)))
                    if amount:
                        backend.scroll(amount)
                        self._last_scroll_at = now
            self._last_scroll_y = current_y
            self._release_drag()
            self.status.gesture = "Two fingers — scroll"
            return self.status
        self._last_scroll_y = None

        pinching = hand.stable_gesture in ("pinch_index", "pinch_middle")
        button = "right" if hand.stable_gesture == "pinch_middle" else "left"
        if hand.pointing or pinching:
            if self._last_move != cursor:
                backend.move(*cursor)
                self._last_move = cursor

        if pinching:
            if self._pinch_started is None:
                self._pinch_started = now
                self._pinch_button = button
            elif self._pinch_button != button:
                self._release_drag()
                self._pinch_started = now
                self._pinch_button = button
            if now - self._pinch_started >= self.drag_hold_seconds and self._drag_button is None:
                backend.button_down(button)
                self._drag_button = button
                self.status.dragging = True
                self.status.gesture = f"Dragging ({button})"
            elif self._drag_button is None:
                self.status.gesture = f"Pinch {button} — hold to drag"
        elif self._pinch_started is not None:
            duration = now - self._pinch_started
            if self._drag_button:
                self._release_drag()
                self.status.gesture = "Drag released"
            elif duration >= 0.035 and now - self._last_click >= self.click_cooldown_seconds:
                backend.click(self._pinch_button or "left")
                self._last_click = now
                self.status.gesture = f"{(self._pinch_button or 'left').title()} click"
            self._pinch_started = None
            self._pinch_button = None
        elif hand.pointing:
            self.status.gesture = "Index point — cursor"
        else:
            self.status.gesture = hand.stable_gesture.replace("_", " ").title()
        return self.status
