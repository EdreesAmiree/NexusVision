"""Restricted keyboard shortcut injection; arbitrary text/commands are blocked."""
from __future__ import annotations

import os


# Explicit, non-destructive starter allowlist. Users may extend it in code, but
# the gesture system never executes arbitrary strings as shell commands.
ALLOWED_SHORTCUTS = {
    "CTRL+C": ("CTRL", "C"), "CTRL+V": ("CTRL", "V"),
    "CTRL+X": ("CTRL", "X"), "CTRL+Z": ("CTRL", "Z"),
    "CTRL+SHIFT+Z": ("CTRL", "SHIFT", "Z"),
    "CTRL+S": ("CTRL", "S"), "CTRL+T": ("CTRL", "T"),
    "ALT+TAB": ("ALT", "TAB"), "WIN+D": ("WIN", "D"),
}


class KeyboardController:
    def __init__(self, allowed: dict[str, tuple[str, ...]] | None = None) -> None:
        self.allowed = dict(allowed or ALLOWED_SHORTCUTS)

    def press(self, shortcut: str, *, confirmed: bool = False) -> bool:
        """Press an allowlisted shortcut only after explicit confirmation."""
        key = str(shortcut).upper().replace(" ", "")
        if key not in self.allowed or not confirmed:
            return False
        if os.name != "nt":
            return False
        import ctypes
        user32 = ctypes.windll.user32
        vk = {"CTRL": 0x11, "SHIFT": 0x10, "ALT": 0x12,
              "WIN": 0x5B, "TAB": 0x09, "ENTER": 0x0D}
        pressed: list[int] = []
        try:
            for part in self.allowed[key]:
                code = vk.get(part, ord(part) if len(part) == 1 else None)
                if code is None:
                    return False
                user32.keybd_event(code, 0, 0, 0)
                pressed.append(code)
            return True
        finally:
            for code in reversed(pressed):
                user32.keybd_event(code, 0, 0x0002, 0)
