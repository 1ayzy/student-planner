# === FILE: app/utils/icons.py ===
"""Иконки через qtawesome с фолбэком."""
from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon,QPainter,QColor,QPixmap

try:
    import qtawesome as qta
    _HAS_QTA = True
except ImportError:
    _HAS_QTA = False


def icon(name: str, color: str | None = None) -> QIcon:
    if _HAS_QTA:
        try:
            return qta.icon(name, color=color) if color else qta.icon(name)
        except Exception:
            pass
    return QIcon()


def dot(color):
    pix = QPixmap(24,24)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(color))
    p.drawEllipse(3,3,18,18)
    p.end()
    return QIcon(pix)
