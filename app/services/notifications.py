# === FILE: app/services/notifications.py ===
"""Напоминания: задачи + требования зачётных мероприятий."""
from __future__ import annotations

from datetime import datetime, timedelta

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from app.datastore import DataStore
from app.utils.dates import parse_iso


class NotificationService(QObject):
    notify = pyqtSignal(str, str)

    def __init__(self, store: DataStore, settings: dict, parent: QObject | None = None):
        super().__init__(parent)
        self.store = store
        self.settings = settings
        self._timer = QTimer(self)
        self._timer.setInterval(60_000)
        self._timer.timeout.connect(self._tick)
        self._sent: set[tuple] = set()

    def start(self) -> None:
        self._timer.start()
        QTimer.singleShot(3000, self._tick)

    def stop(self) -> None:
        self._timer.stop()

    def _tick(self) -> None:
        if not self.settings.get("notifications_enabled", True):
            return
        now = datetime.now()

        for t in self.store.all_tasks():
            if t.get("status") == "done" or (self.store.subject_by_id(t.get("subject_id")) or {}).get("passed"): continue
            dt = parse_iso(t.get("_resolved_deadline"))
            if dt is None: continue
            prefix = "Задача"
            for delta, label in ((timedelta(days=1), "через сутки"),
                                  (timedelta(hours=1), "через час")):
                key = (t["_kind"], t["id"], label)
                if key in self._sent: continue
                target = dt - delta
                if now >= target and now < target + timedelta(minutes=2):
                    self._sent.add(key)
                    self.notify.emit(f"⏰ {prefix}", f"{t.get('title','')} — {label}")