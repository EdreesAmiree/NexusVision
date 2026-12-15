"""Explicitly configured application launcher; no shell or implicit paths."""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import subprocess
from typing import Iterable


@dataclass(frozen=True)
class ConfiguredApplication:
    name: str
    executable: str
    arguments: tuple[str, ...] = ()

    @property
    def path(self) -> Path:
        return Path(self.executable).expanduser()


class ApplicationLauncher:
    def __init__(self, applications: Iterable[dict[str, str]] = ()) -> None:
        self.applications: list[ConfiguredApplication] = []
        for item in applications:
            try:
                self.add(item.get("name", ""), item.get("executable", ""),
                         item.get("arguments", ""))
            except ValueError:
                continue

    @staticmethod
    def validate_executable(path: str | Path) -> Path:
        target = Path(path).expanduser().resolve(strict=False)
        if not target.is_absolute():
            raise ValueError("application path must be absolute")
        if target.suffix.lower() not in ({".exe"} if os.name == "nt" else {".exe", ".app", ""}):
            raise ValueError("only executable application paths may be configured")
        if not target.exists() or not target.is_file():
            raise ValueError("the configured executable does not exist or is not a file")
        return target

    def add(self, name: str, executable: str | Path, arguments: str = "") -> ConfiguredApplication:
        name = str(name).strip()
        if not name or len(name) > 80:
            raise ValueError("application name must be 1-80 characters")
        path = self.validate_executable(executable)
        args = tuple(str(arguments).split()) if arguments else ()
        app = ConfiguredApplication(name, str(path), args)
        self.applications = [item for item in self.applications if item.executable != app.executable]
        self.applications.append(app)
        return app

    def remove(self, executable: str | Path) -> None:
        resolved = str(Path(executable).expanduser().resolve(strict=False))
        self.applications = [app for app in self.applications if app.executable != resolved]

    def launch(self, app: ConfiguredApplication, *, confirmed: bool = False) -> subprocess.Popen | None:
        if not confirmed:
            raise PermissionError("launch requires explicit user confirmation")
        if app not in self.applications:
            raise PermissionError("application is not in the configured allowlist")
        path = self.validate_executable(app.executable)
        # shell=False prevents command parsing/injection; cwd is the app folder.
        return subprocess.Popen([str(path), *app.arguments], cwd=str(path.parent), shell=False,
                                close_fds=(os.name != "nt"))

    def to_settings(self) -> list[dict[str, str]]:
        return [{"name": app.name, "executable": app.executable,
                 "arguments": " ".join(app.arguments)} for app in self.applications]
