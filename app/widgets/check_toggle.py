# === FILE: app/widgets/check_toggle.py ===
"""Идеально центрированная галочка.

Стандартный QCheckBox всегда резервирует место под метку справа,
поэтому его индикатор визуально оказывается чуть левее центра.
Рисуем галочку сами на QPixmap — тогда QLabel ровно 18×18 и
центрируется в ячейке без смещений.
"""
from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal, QRect
from PyQt6.QtGui import (
    QCursor, QPainter, QPixmap, QColor, QPen, QBrush,
)
from PyQt6.QtWidgets import QLabel
from app.utils.theme import colors


class CheckToggle(QLabel):
    toggled = pyqtSignal(bool)

    SIZE = 18

    def __init__(self, checked: bool = False, parent=None):
        super().__init__(parent)
        self.setFixedSize(self.SIZE, self.SIZE)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self._checked = bool(checked)
        self._render()

    # ─── Отрисовка ───

    def _render(self) -> None:
        s = self.SIZE
        pix = QPixmap(s, s)
        pix.fill(Qt.GlobalColor.transparent)

        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = QRect(1, 1, s - 2, s - 2)
        if self._checked:
            p.setBrush(QBrush(QColor(colors["accent"])))
            p.setPen(QPen(QColor(colors["accent"]), 1))
        else:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor("#888888"), 1.4))
        p.drawRoundedRect(rect, 4, 4)

        if self._checked:
            pen = QPen(QColor(colors["on"]))
            pen.setWidth(2)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            # Галочка
            p.drawLine(5, 9, 8, 12)
            p.drawLine(8, 12, 13, 5)

        p.end()
        self.setPixmap(pix)

    # ─── API ───

    def isChecked(self) -> bool:
        return self._checked

    def setChecked(self, val: bool) -> None:
        val = bool(val)
        if val != self._checked:
            self._checked = val
            self._render()

    # ─── Событие клика ───

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._checked = not self._checked
            self._render()
            self.toggled.emit(self._checked)
            event.accept()
            return
        super().mousePressEvent(event)