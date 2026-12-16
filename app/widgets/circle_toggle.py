# === FILE: app/widgets/circle_toggle.py ===
"""Кликабельный кружок важности (компактный под узкую колонку)."""
from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QCursor
from PyQt6.QtWidgets import QLabel


class CircleToggle(QLabel):
    clicked = pyqtSignal()

    def __init__(self, important: bool = False, parent=None):
        super().__init__(parent)
        self.setFixedSize(22, 22)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self._set_state(important)

    def _set_state(self, important: bool) -> None:
        self.setText("●" if important else "○")
        color = "#FF4444" if important else "#888888"
        # padding/border нулевые — иначе Qt обрезает символ с боков.
        self.setStyleSheet(
            f"font-size: 15px; color: {color}; "
            "background: transparent; border: none; padding: 0; margin: 0;"
        )

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
            event.accept()
            return
        super().mousePressEvent(event)