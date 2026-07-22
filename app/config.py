"""Persistent settings stored as a small JSON file in the user's config dir."""

from __future__ import annotations

import json
from dataclasses import dataclass, field, asdict
from pathlib import Path

from PySide6.QtCore import QStandardPaths


def _config_path() -> Path:
    # GenericConfigLocation is independent of the application name, so the app
    # and any helper scripts resolve to the same file every time.
    base = QStandardPaths.writableLocation(QStandardPaths.GenericConfigLocation)
    if not base:
        base = str(Path.home() / ".config")
    directory = Path(base) / "ImageSorter"
    directory.mkdir(parents=True, exist_ok=True)
    return directory / "config.json"


@dataclass
class Destination:
    name: str
    path: str


@dataclass
class Config:
    last_folder: str = ""
    recursive: bool = False
    left_view_mode: str = "tree"          # "tree" or "thumbnails"
    sort_field: str = "name"              # "name" or "date"
    sort_order: str = "asc"               # "asc" or "desc"
    visible_dest_count: int = 5
    destinations: list[Destination] = field(default_factory=list)

    # ---- persistence -------------------------------------------------
    @classmethod
    def load(cls) -> "Config":
        path = _config_path()
        if not path.exists():
            return cls()
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return cls()
        dests = [Destination(**d) for d in raw.get("destinations", []) if "path" in d]
        return cls(
            last_folder=raw.get("last_folder", ""),
            recursive=bool(raw.get("recursive", False)),
            left_view_mode=raw.get("left_view_mode", "tree"),
            sort_field=raw.get("sort_field", "name"),
            sort_order=raw.get("sort_order", "asc"),
            visible_dest_count=int(raw.get("visible_dest_count", 5)),
            destinations=dests,
        )

    def save(self) -> None:
        data = asdict(self)
        try:
            _config_path().write_text(
                json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8"
            )
        except OSError:
            pass
