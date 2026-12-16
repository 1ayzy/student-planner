from PyQt6.QtWidgets import QLineEdit,QComboBox,QPlainTextEdit
from app.dialogs.record import RecordDialog


class MaterialDialog(RecordDialog):
    def __init__(self,store,parent=None,item=None,sid=None):
        data = item or {}
        self.file = "original_name" in data
        super().__init__(parent,"Изменить файл" if self.file else "Изменить ссылку" if item else "Новая ссылка",bool(item))
        self.title_edit = QLineEdit(data.get("original_name" if self.file else "title",""))
        self.title_edit.setPlaceholderText("Название")
        self.form.addRow(self.title_edit)
        self.url = QLineEdit(data.get("url",""))
        self.url.setPlaceholderText("https://…")
        if not self.file:
            self.form.addRow("Ссылка",self.url)
        self.subject = QComboBox()
        self.subject.addItem("Без предмета",None)
        for s in store.subjects():
            self.subject.addItem(s["name"],s["id"])
        self.subject.setCurrentIndex(max(0,self.subject.findData(data.get("subject_id",sid))))
        self.form.addRow("Предмет",self.subject)
        self.tags = QLineEdit(", ".join(data.get("tags",[])))
        self.tags.setPlaceholderText("Через запятую")
        self.form.addRow("Теги",self.tags)
        self.desc = QPlainTextEdit(data.get("description") or "")
        self.desc.setPlaceholderText("Заметки")
        self.desc.setFixedHeight(86)
        self.form.addRow(self.desc)
        self.finish_form()

    def accept(self):
        title = self.title_edit.text().strip()
        url = self.url.text().strip()
        if not title or (not self.file and not url):
            self.hint.setText("Введи название" if not title else "Добавь ссылку")
            return
        self.fields = dict(subject_id=self.subject.currentData(),description=self.desc.toPlainText().strip(),
                           tags=[s.strip() for s in self.tags.text().split(",") if s.strip()])
        if self.file:
            self.fields["original_name"]=title
        else:
            self.fields.update(title=title,url=url)
        super().accept()
