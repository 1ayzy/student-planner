"""Операции с локальными вложениями раздела материалов."""
from pathlib import Path
from PyQt6.QtWidgets import QFileDialog,QMessageBox
from app.services import file_manager
from app.utils import paths


class FileActions:
    def dragEnterEvent(self,event):
        if event.mimeData().hasUrls() and any(u.isLocalFile() for u in event.mimeData().urls()):
            event.acceptProposedAction()

    def dropEvent(self,event):
        self.import_files([u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()])
        event.acceptProposedAction()

    def pick_files(self):
        files,_ = QFileDialog.getOpenFileNames(self,"Добавить файлы")
        self.import_files(files)

    def import_files(self,files):
        sid = self.subj_filter.currentData()
        failed = []
        last = None
        for name in files:
            meta = file_manager.import_file(Path(name),sid) if Path(name).is_file() else None
            if meta:
                last = self.store.add_file(**meta)
            else:
                failed.append(Path(name).name)
        if last:
            self.reveal(last["id"])
        if failed:
            QMessageBox.warning(self,"Не удалось добавить файлы","\n".join(failed))

    def remove_file(self,record):
        try:
            return self.store.delete_file(record["id"])
        except (OSError,ValueError) as error:
            QMessageBox.warning(self,"Удаление",str(error))
            return False
