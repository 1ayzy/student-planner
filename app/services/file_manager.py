# === FILE: app/services/file_manager.py ===
"""Управление прикреплёнными файлами."""
from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QDesktopServices

from app.utils import paths


def import_file(src: Path, subject_id: str | None = None,
                task_id: str | None = None,
                test_id: str | None = None) -> dict | None:
    """Копирует файл в data/files/ и возвращает метаданные."""
    src = Path(src)
    if not src.exists() or not src.is_file():
        return None

    ext = src.suffix
    stored_name = f"{uuid.uuid4().hex[:12]}{ext}"
    dst = paths.files_dir() / stored_name
    try:
        shutil.copy2(src, dst)
    except OSError:
        return None

    return {
        "original_name": src.name,
        "stored_name": stored_name,
        "rel_path": stored_name,
        "size_bytes": dst.stat().st_size,
        "subject_id": subject_id,
        "task_id": task_id,
        "test_id": test_id,
    }


def full_path(rel_path: str) -> Path:
    return paths.files_dir() / rel_path


def open_file(rel_path: str) -> bool:
    p = full_path(rel_path)
    if not p.exists():
        return False
    return QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))


def delete_file(rel_path: str) -> bool:
    p = full_path(rel_path)
    try:
        if p.exists():
            p.unlink()
        return True
    except OSError:
        return False


def rename_file(rel_path: str, new_name: str) -> str | None:
    """Переименовывает файл, сохраняя расширение. Возвращает новый rel_path."""
    old = full_path(rel_path)
    if not old.exists():
        return None
    ext = old.suffix
    if not new_name.endswith(ext):
        new_name = f"{new_name}{ext}"
    new = old.with_name(new_name)
    try:
        old.rename(new)
    except OSError:
        return None
    return new.name


def human_size(n: int | None) -> str:
    if not n:
        return "—"
    for unit in ("Б", "КБ", "МБ", "ГБ"):
        if n < 1024:
            return f"{n:.0f} {unit}"
        n /= 1024
    return f"{n:.1f} ТБ"