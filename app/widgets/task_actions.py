"""Подтверждения для удаления отдельных задач и видимых выполненных."""
from PyQt6.QtWidgets import QMessageBox


def confirm(parent,title,text,action="Удалить"):
    box = QMessageBox(parent)
    box.setWindowTitle(title)
    box.setText(title)
    box.setInformativeText(text)
    box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
    yes = box.button(QMessageBox.StandardButton.Yes)
    yes.setText(action)
    yes.setObjectName("primary" if action=="Завершить" else "danger")
    no = box.button(QMessageBox.StandardButton.No)
    no.setText("Отмена")
    box.setDefaultButton(no)
    box.setEscapeButton(no)
    box.exec()
    accepted = box.clickedButton()==yes
    box.deleteLater()
    return accepted


def remove_task(parent,store,t):
    if not t.get("exam") and confirm(parent,"Удаление задачи",f'Удалить задачу «{t["title"]}»?'):
        store.delete_task(t["id"])


def clear_completed(parent,store,rows):
    ids = {t["id"] for t in rows if t["status"]=="done" and not t.get("exam")}
    if ids and confirm(parent,"Очистить выполненные",
                       f"Удалить выполненные задачи из текущего списка ({len(ids)})?\n"
                       "Остальные задачи сохранятся."):
        store.delete_completed(ids)
