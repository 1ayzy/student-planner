"""Общий каркас редакторов записей."""
from PyQt6.QtWidgets import QDialog,QFormLayout,QVBoxLayout,QHBoxLayout,QLabel,QPushButton


class RecordDialog(QDialog):
    def __init__(self,parent,title,edit=False):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(495)
        root = QVBoxLayout(self)
        root.setContentsMargins(23,20,23,22)
        root.setSpacing(14)
        root.addWidget(QLabel(title,objectName="heading"))
        self.form = QFormLayout()
        self.form.setVerticalSpacing(12)
        self.form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        root.addLayout(self.form)
        self.hint = QLabel(objectName="secondary")
        self.hint.setWordWrap(True)
        root.addWidget(self.hint)
        actions = QHBoxLayout()
        root.addLayout(actions)
        self.delete = QPushButton("Удалить",objectName="danger")
        self.delete.hide()
        actions.addWidget(self.delete)
        actions.addStretch()
        cancel = QPushButton("Отмена")
        cancel.clicked.connect(self.reject)
        actions.addWidget(cancel)
        self.ok = QPushButton("Сохранить" if edit else "Создать",objectName="primary")
        self.ok.clicked.connect(self.accept)
        self.ok.setDefault(True)
        actions.addWidget(self.ok)

    def enable_delete(self,callback):
        def remove():
            if callback():
                self.reject()
        self.delete.show()
        self.delete.clicked.connect(remove)

    def finish_form(self):
        for b in self.findChildren(QPushButton):
            b.setAutoDefault(False)
        self.ok.setDefault(True)
