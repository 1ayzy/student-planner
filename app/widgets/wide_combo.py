# === FILE: app/widgets/wide_combo.py ===
"""QComboBox с гарантированно широким попапом (список не режется)."""
from __future__ import annotations

from PyQt6.QtWidgets import QComboBox


class WideComboBox(QComboBox):
    """Комбобокс, у которого выпадающий список шире самого виджета.

    Проблема: по умолчанию popup наследует ширину виджета, из-за чего
    длинные пункты («Зачёт с оценкой», «Только важные») обрезаются.
    Решение: задаём минимальную ширину внутреннему QListView и включаем
    AdjustToContents, чтобы комбобокс мог растянуться по контенту.
    """

    def __init__(self, parent=None,
                 min_widget_width: int = 160,
                 min_popup_width: int = 220):
        super().__init__(parent)
        self.setMinimumWidth(min_widget_width)
        self.view().setMinimumWidth(min_popup_width)
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)