# === FILE: app/utils/paths.py ===
"""Пути data/ и files/."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from app.config import APP_NAME


def _project_root() -> Path:
    return Path(__file__).resolve().parent.parent.parent


def app_data_dir() -> Path:
    dev_dir = _project_root() / "data"
    if dev_dir.exists():
        return dev_dir

    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return base / APP_NAME


def ensure_dirs() -> Path:
    root = app_data_dir()
    (root / "files").mkdir(parents=True, exist_ok=True)
    (root / "backups").mkdir(parents=True, exist_ok=True)
    return root


def data_file() -> Path:
    return app_data_dir() / "data.json"


def settings_file() -> Path:
    return app_data_dir() / "settings.json"


def files_dir() -> Path:
    return app_data_dir() / "files"


def backups_dir() -> Path:
    return app_data_dir() / "backups"