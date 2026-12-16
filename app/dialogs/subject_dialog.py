"""Создание и редактирование одного предмета."""
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import QLineEdit,QComboBox,QPushButton,QColorDialog,QHBoxLayout
from app.config import ASSESSMENT_TYPES
from app.dialogs.calendar_picker import pick_one
from app.dialogs.record import RecordDialog
from app.utils.planning import as_date
from app.utils.theme import SUBJECTS,raw_colors,colors,ink
from app.utils.palette import suggest,separation,tone
from app.widgets.task_actions import confirm


def remove_subject(parent,store,sid):
    subject = store.subject_by_id(sid)
    if subject and confirm(parent,"Удаление предмета",
            f'Удалить «{subject["name"]}»? Задачи и материалы останутся без предмета.'):
        store.delete_subject(sid)
        return True
    return False


class SubjectDialog(RecordDialog):
    def __init__(self,store,parent=None,sid=None):
        super().__init__(parent,"Редактировать предмет" if sid else "Новый предмет",bool(sid))
        self.store,self.sid = store,sid
        s = store.subject_by_id(sid) or {}
        self.name_edit = QLineEdit(s.get("name",""))
        self.name_edit.setPlaceholderText("Название предмета")
        self.form.addRow(self.name_edit)
        self.kind = QComboBox()
        for key,label in ASSESSMENT_TYPES.items():
            self.kind.addItem(label,key)
        self.kind.setCurrentIndex(max(0,self.kind.findData(s.get("assessment_type","credit"))))
        self.form.addRow("Аттестация",self.kind)
        self.day = as_date(s.get("exam_date"))
        self.exam = QPushButton()
        self.exam.setStyleSheet("color:#e78624;")
        self.exam.clicked.connect(self.choose_day)
        self.form.addRow("Экзамен",self.exam)
        self.kind.currentIndexChanged.connect(self.sync)
        row = QHBoxLayout()
        row.setSpacing(6)
        self.others = raw_colors(store)
        previous = self.others.pop(sid,None)
        self.suggested = suggest(tuple(self.others.values()),colors["accent"])
        self.color = previous or self.suggested
        self.swatches = {}
        for color in SUBJECTS[:8]:
            b = QPushButton()
            b.setFixedSize(25,25)
            b.clicked.connect(lambda _,v=color:self.choose_color(v))
            self.swatches[color]=b
            row.addWidget(b)
        other = self.custom_button = QPushButton("Свой цвет")
        other.clicked.connect(self.custom)
        row.addWidget(other)
        self.form.addRow("Цвет",row)
        self.auto = QPushButton("Подобрать цвет")
        self.auto.clicked.connect(lambda:self.choose_color(self.suggested))
        self.form.addRow("",self.auto)
        self.delete.setVisible(bool(sid))
        self.delete.clicked.connect(self.remove)
        self.choose_color(self.color)
        self.sync()
        self.finish_form()

    def remove(self):
        if remove_subject(self,self.store,self.sid):
            self.reject()

    def choose_color(self,color):
        self.color = color
        for key,b in self.swatches.items():
            b.setStyleSheet(f"background:{key};color:{ink(key)};border-radius:12px;padding:0;border:none;")
            b.setText("✓" if key.lower()==color.lower() else "")
        custom = color.lower() not in (v.lower() for v in self.swatches)
        self.custom_button.setStyleSheet(f"background:{color};color:{ink(color)};" if custom else "")
        self.custom_button.setText(color.upper() if custom else "Свой цвет")
        self.sync()

    def custom(self):
        c = QColorDialog.getColor(QColor(self.color),self,"Цвет предмета")
        if c.isValid():
            self.choose_color(c.name())

    def sync(self):
        exam = self.kind.currentData()=="exam"
        self.form.setRowVisible(self.exam,exam)
        self.exam.setText(self.day.strftime("%d.%m.%Y") if self.day else "Выбрать дату")
        notes = ["Для экзамена нужна дата"] if exam and not self.day else []
        if self.others:
            near = min(self.others,key=lambda uid:separation(self.color,self.others[uid]))
            if separation(self.color,self.others[near])<.062:
                name = self.store.subject_by_id(near)["name"]
                notes.append(f"Похожий цвет уже у предмета «{name}». Можно подобрать другой.")
        if separation(self.color,colors["accent"])<.05:
            notes.append("Этот оттенок близок к акценту темы.")
        shown = tone(self.color,colors["dark"])
        self.auto.setText("Подобрать цвет" if self.color!=self.suggested else "✓  Цвет подобран")
        self.auto.setStyleSheet(f"border: 2px solid {shown};")
        self.hint.setText("\n".join(notes))

    def choose_day(self):
        self.day = pick_one(self,self.store,self.day,"Дата экзамена") or self.day
        self.sync()

    def accept(self):
        name = self.name_edit.text().strip()
        if not name:
            self.name_edit.setFocus()
            self.hint.setText("Введи название предмета")
            return
        exam = self.kind.currentData()=="exam"
        if exam and not self.day:
            self.choose_day()
            if not self.day:
                return
        fields = dict(name=name,assessment_type=self.kind.currentData(),custom_color=True,
                      color=self.color,exam_date=self.day.isoformat() if exam else None)
        if self.sid:
            self.store.update_subject(self.sid,**fields)
        else:
            self.sid = self.store.add_subject(**fields)["id"]
        super().accept()
