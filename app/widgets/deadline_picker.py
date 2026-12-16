# === FILE: app/widgets/deadline_picker.py ===
"""Виджет выбора дедлайна: без даты / конкретная дата / метка.

БЕЗ ВРЕМЕНИ — только дата.
"""
from __future__ import annotations

from PyQt6.QtCore import QDate, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QRadioButton, QDateEdit,
    QButtonGroup,
)

from app.datastore import DataStore
from app.utils.dates import parse_iso
from app.widgets.wide_combo import WideComboBox


class DeadlinePicker(QWidget):
    """Три режима: 0 — без даты, 1 — дата, 2 — метка."""

    changed = pyqtSignal()

    def __init__(self, store: DataStore, parent=None):
        super().__init__(parent)
        self.store = store

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)

        self.rb_none = QRadioButton("Без даты")
        self.rb_date = QRadioButton("Дата:")
        self.rb_mark = QRadioButton("Метка:")
        self.group = QButtonGroup(self)
        for i, rb in enumerate((self.rb_none, self.rb_date, self.rb_mark)):
            self.group.addButton(rb, i)

        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDisplayFormat("dd.MM.yyyy")
        self.date_edit.setDate(QDate.currentDate().addDays(1))

        self.mark_combo = WideComboBox(min_widget_width=280, min_popup_width=320)
        self._reload_marks()

        row1 = QHBoxLayout(); row1.addWidget(self.rb_none); row1.addStretch()
        lay.addLayout(row1)

        row2 = QHBoxLayout()
        row2.addWidget(self.rb_date); row2.addWidget(self.date_edit, 1)
        lay.addLayout(row2)

        row3 = QHBoxLayout()
        row3.addWidget(self.rb_mark); row3.addWidget(self.mark_combo, 1)
        lay.addLayout(row3)

        self.rb_none.toggled.connect(self._update_enabled)
        self.rb_date.toggled.connect(self._update_enabled)
        self.rb_mark.toggled.connect(self._update_enabled)
        self.date_edit.dateChanged.connect(lambda *_: self.changed.emit())
        self.mark_combo.currentIndexChanged.connect(lambda *_: self.changed.emit())

        self.rb_none.setChecked(True)
        self._update_enabled()

    def _reload_marks(self) -> None:
        cur = self.mark_combo.currentData()
        self.mark_combo.blockSignals(True)
        self.mark_combo.clear()
        marks = self.store.marks()
        if not marks:
            self.mark_combo.addItem("— нет меток —", None)
        else:
            for m in marks:
                d = m.get("date") or "—"
                self.mark_combo.addItem(f"{m['name']}  ({d})", m["id"])
        idx = self.mark_combo.findData(cur)
        if idx >= 0:
            self.mark_combo.setCurrentIndex(idx)
        self.mark_combo.blockSignals(False)

    def refresh_marks(self) -> None:
        self._reload_marks()

    def _update_enabled(self) -> None:
        self.date_edit.setEnabled(self.rb_date.isChecked())
        self.mark_combo.setEnabled(self.rb_mark.isChecked())

    # ─── API ───

    def set_value(self, deadline_iso: str | None, mark_id: str | None) -> None:
        self._reload_marks()
        if mark_id:
            idx = self.mark_combo.findData(mark_id)
            if idx >= 0:
                self.mark_combo.setCurrentIndex(idx)
                self.rb_mark.setChecked(True)
                self._update_enabled()
                return
        dt = parse_iso(deadline_iso)
        if dt is not None:
            self.date_edit.setDate(QDate(dt.year, dt.month, dt.day))
            self.rb_date.setChecked(True)
        else:
            self.rb_none.setChecked(True)
        self._update_enabled()

    def get_value(self) -> tuple[str | None, str | None]:
        """Возвращает (deadline, mark_id). deadline — 'YYYY-MM-DD' без времени."""
        if self.rb_none.isChecked():
            return None, None
        if self.rb_date.isChecked():
            return self.date_edit.date().toString("yyyy-MM-dd"), None
        return None, self.mark_combo.currentData()