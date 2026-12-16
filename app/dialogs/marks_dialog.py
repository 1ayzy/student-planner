from datetime import date,timedelta
from PyQt6.QtWidgets import QLineEdit,QPlainTextEdit,QCheckBox,QPushButton
from app.dialogs.calendar_picker import pick_one
from app.dialogs.record import RecordDialog
from app.utils.planning import as_date


class MarksDialog(RecordDialog):
    def __init__(self,store,parent=None,mid=None):
        super().__init__(parent,"Редактировать метку" if mid else "Новая метка",bool(mid))
        self.store,self.mid = store,mid
        m = store.mark_by_id(mid) or {}
        self.name_edit = QLineEdit(m.get("name",""))
        self.name_edit.setPlaceholderText("Название метки")
        self.form.addRow(self.name_edit)
        self.has_date = QCheckBox("Привязать к дате")
        self.has_date.setChecked(not mid or bool(m.get("date")))
        self.form.addRow(self.has_date)
        self.day = as_date(m.get("date")) or date.today()+timedelta(days=7)
        self.date_edit = QPushButton(self.day.strftime("%d.%m.%Y"))
        self.date_edit.clicked.connect(self.pick)
        self.date_edit.setEnabled(self.has_date.isChecked())
        self.has_date.toggled.connect(self.date_edit.setEnabled)
        self.form.addRow("Дата",self.date_edit)
        self.desc = QPlainTextEdit(m.get("description") or "")
        self.desc.setPlaceholderText("Заметки")
        self.desc.setFixedHeight(86)
        self.form.addRow(self.desc)
        self.hint.setText("Изменение даты перенесёт связанные дедлайны.")
        self.finish_form()

    def pick(self):
        self.day = pick_one(self,self.store,self.day,"Дата метки") or self.day
        self.date_edit.setText(self.day.strftime("%d.%m.%Y"))

    def accept(self):
        name = self.name_edit.text().strip()
        if not name:
            self.name_edit.setFocus()
            return
        fields = dict(name=name,description=self.desc.toPlainText().strip(),
                      date=self.day.isoformat() if self.has_date.isChecked() else None)
        if self.mid:
            self.store.update_mark(self.mid,**fields)
        else:
            self.mid = self.store.add_mark(**fields)["id"]
        super().accept()
