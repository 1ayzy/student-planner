"""Единый редактор задачи."""
from datetime import date
from PyQt6.QtWidgets import (
    QDialog, QFormLayout, QLineEdit, QPlainTextEdit, QVBoxLayout, QHBoxLayout,
    QPushButton, QSpinBox, QCheckBox, QLabel, QComboBox,
)
from app.utils.theme import priority_ink
from app.widgets.task_actions import confirm
from app.config import DEFAULT_TASK_PRIORITY
from app.utils.planning import schedule,date_range,as_date
from app.dialogs.calendar_picker import run_editor,pick_dates,day_summary


class TaskDialog(QDialog):
    def __init__(self, store, parent, item=None, days=None, subject_id=None):
        super().__init__(parent)
        self.store, self.item = store, item
        t = item or {}
        self.setWindowTitle("Задача" if item else "Новая задача")
        self.setMinimumWidth(495)
        root = QVBoxLayout(self)
        root.setContentsMargins(23,20,23,22)
        root.setSpacing(14)
        root.addWidget(QLabel(self.windowTitle(), objectName="heading"))
        self.title_edit = QLineEdit(t.get("title",""))
        self.title_edit.setPlaceholderText("Что нужно сделать?")
        root.addWidget(self.title_edit)
        self.desc = QPlainTextEdit(t.get("description") or "")
        self.desc.setPlaceholderText("Заметки")
        self.desc.setFixedHeight(68)
        root.addWidget(self.desc)
        form = QFormLayout()
        form.setVerticalSpacing(12)
        self.subject = QComboBox()
        self.subject.addItem("Без предмета", None)
        sid = t.get("subject_id",subject_id)
        for s in store.subjects():
            if not s.get("passed") or s["id"] == sid:
                self.subject.addItem(s["name"],s["id"])
        self.subject.setCurrentIndex(max(0,self.subject.findData(sid)))
        form.addRow("Предмет",self.subject)
        self.days = set(days or t.get("dates") or [])
        self.changed_days = False
        if not self.days and t.get("day"):
            self.days = date_range(t["day"],t["end"])
        self.when = QPushButton(day_summary(self.days))
        self.when.clicked.connect(self._choose_days)
        form.addRow("Дни работы",self.when)
        self.fixed = as_date(t.get("deadline"))
        self.mark_id = t.get("mark_id")
        self.deadline = QPushButton()
        self.deadline.clicked.connect(self._choose_deadline)
        self._show_deadline()
        form.addRow("Дедлайн",self.deadline)
        self.priority = QSpinBox()
        self.priority.setRange(1,10)
        self.priority.setValue(t.get("priority",DEFAULT_TASK_PRIORITY))
        self.priority.valueChanged.connect(self._paint_priority)
        self._paint_priority()
        self.priority.setSuffix(" / 10")
        self.important = QCheckBox("Важная задача")
        self.manual_important = t.get("important",False)
        self.important.setChecked(self.manual_important)
        self.important.clicked.connect(self._manual)
        self._priority_state()
        flags = QHBoxLayout()
        flags.addWidget(self.priority)
        flags.addSpacing(12)
        flags.addWidget(self.important)
        form.addRow("Приоритет",flags)
        root.addLayout(form)
        actions = QHBoxLayout()
        if item:
            delete = QPushButton("Удалить",objectName="danger")
            delete.clicked.connect(self._delete)
            actions.addWidget(delete)
        actions.addStretch()
        cancel = QPushButton("Отмена")
        cancel.clicked.connect(self.reject)
        actions.addWidget(cancel)
        ok = QPushButton("Сохранить" if item else "Создать",objectName="primary")
        ok.setDefault(True)
        ok.clicked.connect(self.accept)
        actions.addWidget(ok)
        root.addLayout(actions)
        self.title_edit.setFocus()

    def _paint_priority(self):
        self.priority.setStyleSheet(f"QSpinBox {{color:{priority_ink(self.priority.value())};font-weight:600;}}")

    def _manual(self,value):
        self.manual_important = value

    def _priority_state(self):
        mark = self.store.mark_by_id(self.mark_id)
        due = (as_date(mark.get("date")) if mark else self.fixed) or max(self.days,default=None)
        urgent = bool(due and (due-date.today()).days <= 2)
        self.important.setChecked(urgent or self.manual_important)
        self.important.setEnabled(not urgent)
        self.important.setText(("🔥 Просрочено" if due<date.today() else "🔥 Близкий дедлайн") if urgent else "Важная задача")

    def _choose_days(self):
        choice = pick_dates(self,self.store,"plan",self.days)
        if choice:
            self.days = choice[0]
            self.changed_days = True
            self.when.setText(day_summary(self.days))
            self._priority_state()

    def _show_deadline(self):
        mark = self.store.mark_by_id(self.mark_id)
        if mark:
            text = mark["name"] + "  ·  " + (mark.get("date") or "Нет даты")
        elif self.fixed:
            text = self.fixed.strftime("%d.%m.%Y")
        else:
            text = "В день окончания"
        self.deadline.setText(text)

    def _choose_deadline(self):
        choice = pick_dates(self,self.store,"deadline",[self.fixed] if self.fixed else [],self.mark_id)
        if choice:
            days,self.mark_id = choice
            self.fixed = None if self.mark_id else next(iter(days),None)
            self._show_deadline()
            self._priority_state()

    def _delete(self):
        if confirm(self,"Удаление задачи",f'Удалить задачу «{self.item["title"]}»?'):
            self.store.delete_task(self.item["id"])
            self.reject()

    def accept(self):
        if not self.title_edit.text().strip():
            self.title_edit.setFocus()
            return
        super().accept()

    def values(self):
        t = self.item or {}
        # Старые задачи без плана следуют за датой метки при её переносе.
        follow = t and not t.get("planned_date") and not self.changed_days and (
            self.mark_id or self.fixed or not self.days)
        plan = schedule(self.days) if self.days and not follow else dict(
            planned_date=None,end_date=None,selected_days=None)
        return dict(**plan,title=self.title_edit.text().strip(),description=self.desc.toPlainText().strip(),
                    subject_id=self.subject.currentData(),priority=self.priority.value(),
                    important=self.manual_important,mark_id=self.mark_id,
                    deadline=self.fixed.isoformat() if self.fixed else None)


def edit_entry(parent, store, t=None, days=None, subject_id=None):
    if not t and not days:
        return
    dialog = TaskDialog(store,parent,t,days,subject_id)
    try:
        if run_editor(dialog):
            fields = dialog.values()
            if t:
                store.change_entry(t,**fields)
                return t["id"]
            return store.add_task(**fields)["id"]
    finally:
        dialog.deleteLater()

