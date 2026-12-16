# === FILE: main.py ===
"""Точка входа Student Planner."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PyQt6.QtCore import QLocale
from PyQt6.QtWidgets import QApplication

from app.config import APP_NAME, APP_DISPLAY_NAME
from app.datastore import DataStore
from app.services.notifications import NotificationService
from app.services.tray import TrayService
from app.utils import paths, theme
from app.views.main_window import MainWindow
from app.utils.preferences import load_settings, save_settings


def main() -> int:
    paths.ensure_dirs()

    QLocale.setDefault(QLocale("ru_RU"))
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_DISPLAY_NAME)
    app.setOrganizationName(APP_NAME)
    app.setQuitOnLastWindowClosed(True)

    settings = load_settings()
    theme.apply_theme(app, settings["theme"], settings["accent"])

    store = DataStore()

    notifications = NotificationService(store, settings)
    notifications.start()

    win = MainWindow(store, settings)
    win.attach_notifications(notifications)

    tray = TrayService(app, win, store, settings)
    tray.show()

    def on_quit():
        store.save_now()
        save_settings(settings)
        notifications.stop()
        tray.hide()

    app.aboutToQuit.connect(on_quit)

    win.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())