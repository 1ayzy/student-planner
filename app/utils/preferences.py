"""Пользовательские настройки планера."""
import json
from app.config import DEFAULT_SETTINGS
from app.utils import paths


def load_settings() -> dict:
    sp = paths.settings_file()
    if sp.exists():
        try:
            return {**DEFAULT_SETTINGS, **json.loads(sp.read_text(encoding="utf-8"))}
        except Exception:
            pass
    return dict(DEFAULT_SETTINGS)


def save_settings(settings: dict) -> None:
    target = paths.settings_file()
    temp = target.with_suffix(".json.tmp")
    temp.write_text(json.dumps(settings,ensure_ascii=False,indent=2),encoding="utf-8")
    temp.replace(target)
