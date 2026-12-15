"""Fail-safe arming and an optional Windows-global emergency hotkey."""
from __future__ import annotations

import os
import threading
import time
from typing import Callable


class SafetyController:
    """Mouse input is opt-in, can be immediately disarmed, and never persists.

    A sustained, temporally validated fist locks interaction. Re-arming always
    requires an explicit UI action; camera loss does not leave a held button.
    """
    def __init__(self, fist_lock_seconds: float = 1.25) -> None:
        self.armed = False
        self.locked = False
        self.reason = "Control is disarmed"
        self.fist_lock_seconds = float(fist_lock_seconds)
        self.fist_lock_enabled = True
        self._fist_started: float | None = None
        self._fist_latched = False

    def arm(self) -> None:
        self.armed = True
        self.locked = False
        self.reason = "Control armed"
        self._fist_started = None
        self._fist_latched = False

    def disarm(self, reason: str = "Control disarmed") -> None:
        self.armed = False
        self.reason = reason
        self._fist_started = None

    def emergency_stop(self, reason: str = "Emergency stop") -> None:
        self.armed = False
        self.locked = True
        self.reason = reason
        self._fist_started = None
        self._fist_latched = True

    def observe(self, snapshot: object, now: float | None = None) -> bool:
        """Observe a GestureSnapshot and return whether control may act."""
        now = float(now if now is not None else time.monotonic())
        hands = getattr(snapshot, "hands", ())
        fist = self.fist_lock_enabled and any(getattr(hand, "stable_gesture", "") == "closed_fist" for hand in hands)
        if fist and self.armed and not self._fist_latched:
            if self._fist_started is None:
                self._fist_started = now
            elif now - self._fist_started >= self.fist_lock_seconds:
                self.locked = True
                self.armed = False
                self.reason = "Closed-fist safety lock — re-arm in the app"
                self._fist_latched = True
        else:
            self._fist_started = None
            if not fist:
                self._fist_latched = False
        return self.armed and not self.locked

    @property
    def ready(self) -> bool:
        return self.armed and not self.locked


class EmergencyHotkey:
    """Registers Ctrl+Alt+Shift+X globally on Windows; harmless elsewhere."""
    MOD_ALT = 0x0001
    MOD_CONTROL = 0x0002
    MOD_SHIFT = 0x0004
    WM_HOTKEY = 0x0312
    WM_QUIT = 0x0012
    HOTKEY_ID = 0x4E58

    def __init__(self, callback: Callable[[], None]) -> None:
        self.callback = callback
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._thread_id: int | None = None

    def start(self) -> bool:
        if os.name != "nt" or self._thread is not None:
            return False
        self._thread = threading.Thread(target=self._run, name="NEXUS-EmergencyHotkey", daemon=True)
        self._thread.start()
        return True

    def _run(self) -> None:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        self._thread_id = int(kernel32.GetCurrentThreadId())
        registered = bool(user32.RegisterHotKey(None, self.HOTKEY_ID,
                                                self.MOD_CONTROL | self.MOD_ALT | self.MOD_SHIFT,
                                                ord("X")))
        if not registered:
            return
        msg = wintypes.MSG()
        try:
            while not self._stop.is_set():
                result = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
                if result <= 0:
                    break
                if msg.message == self.WM_HOTKEY and msg.wParam == self.HOTKEY_ID:
                    try:
                        self.callback()
                    except Exception:
                        # The emergency path must remain alive even if a UI
                        # listener unexpectedly raises.
                        pass
        finally:
            user32.UnregisterHotKey(None, self.HOTKEY_ID)

    def stop(self) -> None:
        self._stop.set()
        if os.name == "nt" and self._thread_id is not None:
            try:
                import ctypes
                ctypes.windll.user32.PostThreadMessageW(self._thread_id, self.WM_QUIT, 0, 0)
            except Exception:
                pass
        if self._thread is not None:
            self._thread.join(timeout=1.0)
            self._thread = None
