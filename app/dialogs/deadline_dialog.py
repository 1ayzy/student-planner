# === FILE: app/dialogs/deadline_dialog.py ===
"""Мини-диалог выбора дедлайна (используется в таблице требований)."""
from __future__ import annotations

from PyQt6.QtWidgets import QDialog, QVBoxLayout, QDialogButtonBox

from app.datastore import DataStore
from app.widgets.deadline_picker import DeadlinePicker


class DeadlineDialog(QDialog):
    def __init__(self, store: DataStore, deadline: str | None,
                 mark_id: str | None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Дедлайн")
        self.resize(440, 220)

        lay = QVBoxLayout(self)
        self.picker = DeadlinePicker(store)
        self.picker.set_value(deadline, mark_id)
        lay.addWidget(self.picker)

        bb = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def get_value(self) -> tuple[str | None, str | None]:
        return self.picker.get_value()