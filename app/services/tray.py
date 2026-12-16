# === FILE: app/services/tray.py ===
"""Иконка в системном трее."""
from __future__ import annotations

from PyQt6.QtGui import QAction, QIcon, QPixmap, QPainter, QColor
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from app.config import APP_DISPLAY_NAME
from app.datastore import DataStore
from app.utils.dates import humanize_deadline, parse_iso


def _default_icon() -> QIcon:
    pix = QPixmap(64, 64)
    pix.fill(QColor("#4A90E2"))
    p = QPainter(pix)
    p.setPen(QColor("white"))
    f = p.font()
    f.setPointSize(28)
    f.setBold(True)
    p.setFont(f)
    p.drawText(pix.rect(), 0x84, "S")
    p.end()
    return QIcon(pix)


class TrayService:
    def __init__(self, app: QApplication, window, store: DataStore, settings: dict):
        self.app = app
        self.window = window
        self.store = store
        self.settings = settings

        self.tray = QSystemTrayIcon(_default_icon(), app)
        self.tray.setToolTip(APP_DISPLAY_NAME)

        self.menu = menu = QMenu()
        act_show = QAction("Показать окно", menu)
        act_show.triggered.connect(self._show_window)
        menu.addAction(act_show)

        act_today = QAction("Сегодня и ближайшее", menu)
        act_today.triggered.connect(self._show_today)
        menu.addAction(act_today)

        act_deadlines = QAction("Ближайшие дедлайны", menu)
        act_deadlines.triggered.connect(self._show_deadlines)
        menu.addAction(act_deadlines)

        menu.addSeparator()
        act_quit = QAction("Выход", menu)
        act_quit.triggered.connect(self._quit)
        menu.addAction(act_quit)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_activated)

        # Сохраняем ссылку для main_window._show_notification
        app._tray_service = self

    def show(self) -> None:
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()

    def hide(self) -> None:
        self.tray.hide()

    def notify(self, title: str, message: str) -> None:
        if self.tray.isVisible():
            self.tray.showMessage(title, message, QSystemTrayIcon.MessageIcon.Information, 8000)

    def _show_window(self) -> None:
        self.window.showNormal(); self.window.raise_(); self.window.activateWindow()

    def _on_activated(self, reason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self._show_window()

    def _show_today(self) -> None:
        from datetime import datetime, timedelta
        now = datetime.now()
        soon = now + timedelta(days=1)
        cands: list[tuple[str, str]] = []
        for t in self.store.all_tasks():
            if t.get("status") == "done" or (self.store.subject_by_id(t.get("subject_id")) or {}).get("passed"): continue
            d_iso = t.get("_resolved_deadline")
            if not d_iso: continue
            dt = parse_iso(d_iso)
            if dt is None: continue
            if now <= dt <= soon:
                prefix = "Задача"
                cands.append((d_iso, f"{prefix}: {t.get('title','')}"))
        if not cands:
            self.notify("Сегодня", "На ближайшие сутки дедлайнов нет"); return
        cands.sort(key=lambda x: parse_iso(x[0]) or parse_iso("2100-01-01"))
        lines = [f"• {title} — {humanize_deadline(iso)}" for iso, title in cands[:10]]
        self.notify("Сегодня и ближайшее", "\n".join(lines))

    def _show_deadlines(self) -> None:
        cands: list[tuple[str, str]] = []
        for t in self.store.all_tasks():
            if t.get("status") == "done" or (self.store.subject_by_id(t.get("subject_id")) or {}).get("passed"): continue
            d_iso = t.get("_resolved_deadline")
            if not d_iso: continue
            prefix = "Задача"
            cands.append((d_iso, f"{prefix}: {t.get('title','')}"))
        if not cands:
            self.notify("Дедлайны", "Пусто"); return
        cands.sort(key=lambda x: parse_iso(x[0]) or parse_iso("2100-01-01"))
        lines = [f"• {title} — {humanize_deadline(iso)}" for iso, title in cands[:7]]
        self.notify("Ближайшие дедлайны", "\n".join(lines))

    def _quit(self) -> None:
        self.app.quit()