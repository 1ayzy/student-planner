# === FILE: app/services/exporter.py ===
"""Экспорт и импорт данных."""
from __future__ import annotations

import csv
from pathlib import Path

from app.datastore import DataStore


def export_json(store: DataStore, target: Path) -> None:
    store.export_to(target)


def import_json(store: DataStore, source: Path) -> None:
    store.import_from(source)


def export_tasks_csv(store: DataStore, target: Path) -> None:
    with target.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Предмет", "Задача", "Описание", "Начало", "Конец", "Отдельные дни", "Дедлайн", "Приоритет", "Статус"])
        for t in store.tasks():
            subj = store.subject_by_id(t.get("subject_id"))
            w.writerow([
                subj["name"] if subj else "",
                t.get("title", ""),
                t.get("description", ""),
                t.get("planned_date") or "",
                t.get("end_date") or "",
                ", ".join(t.get("selected_days") or []),
                (store.resolve_deadline(t) or "")[:10],
                t.get("priority", ""),
                t.get("status", ""),
            ])