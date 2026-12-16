"""Общая библиотека файлов и ссылок."""
from pathlib import Path
from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QSizePolicy,QApplication,QPushButton,QComboBox,QLabel,QMessageBox
from app.dialogs.material_dialog import MaterialDialog
from app.services import file_manager
from app.widgets.collection import Collection
from app.widgets.task_actions import confirm
from app.views.files_view import FileActions
from app.utils import paths
from app.utils.dates import iso_to_dmy
from app.utils.theme import subject_colors


class MaterialsView(FileActions,Collection):
    def __init__(self,store):
        super().__init__(store,"Название, ссылка или тег")
        self.setAcceptDrops(True)
        self.list.setAcceptDrops(False)
        self.list.viewport().setAcceptDrops(False)
        self.search_edit.setAcceptDrops(False)
        for title,fn in (("＋  Ссылка",lambda:self.edit(None)),("＋  Файлы",self.pick_files)):
            b = QPushButton(title,objectName="primary" if "Ссылка" in title else "")
            b.clicked.connect(fn)
            self.bar.addWidget(b)
        self.bar.addStretch()
        self.mode = QComboBox()
        self.mode.addItems(["Все материалы","Ссылки","Файлы"])
        self.sort = QComboBox()
        self.sort.addItems(["Сначала новые","Сначала старые","По названию","По предмету","По размеру"])
        self.subj_filter = QComboBox()
        self.subj_filter.setMaximumWidth(195)
        for combo in (self.mode,self.subj_filter,self.sort):
            combo.currentIndexChanged.connect(self.reload)
        self.bar.addWidget(self.mode)
        self.controls.addWidget(self.subj_filter)
        self.controls.addWidget(self.sort)
        self.hint = QLabel("Файлы можно перетащить в окно",objectName="secondary")
        self.hint.setMinimumWidth(0)
        self.hint.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)
        self.bar.insertWidget(2,self.hint,1)
        self.action("Открыть",self.activate,True)
        self.action("Редактировать",lambda:self.edit(self.current_id()))
        self.copy = self.action("Скопировать",self.copy_address)
        store.changed.connect(self.rebuild)
        self.rebuild()

    def rebuild(self,*_):
        box = self.subj_filter
        sid = box.currentData()
        box.blockSignals(True)
        box.clear()
        box.addItem("Все предметы",None)
        for s in self.store.subjects():
            box.addItem(s["name"],s["id"])
        box.setCurrentIndex(max(0,box.findData(sid)))
        box.blockSignals(False)
        self.reload()

    def reload(self,*_):
        query = self.search_edit.text().strip().casefold()
        mode = self.mode.currentIndex()
        sid = self.subj_filter.currentData()
        palette = subject_colors(self.store)
        self.records = {}
        rows = []
        for is_file,source in ((False,self.store.materials()),(True,self.store.files())):
            if mode and mode!=1+int(is_file):
                continue
            for data in source:
                subject = data.get("subject_id")
                if sid and sid!=subject:
                    continue
                title = data["original_name" if is_file else "title"]
                name = (self.store.subject_by_id(subject) or {}).get("name","Без предмета")
                tags = ", ".join(data.get("tags",[]))
                address = data.get("url","")
                if query not in " ".join((title,name,address,tags,data.get("description") or "")).casefold():
                    continue
                stamp = (data.get("added_at" if is_file else "created_at") or "")
                size = data.get("size_bytes") or 0
                sub = "  ·  ".join(filter(None,[name,tags or address or file_manager.human_size(size)]))
                uid = data["id"]
                self.records[uid] = (is_file,data,title,name,stamp)
                key = (stamp,stamp,title.casefold(),(name.casefold(),title.casefold()),size)[self.sort.currentIndex()]
                rows.append((key,(uid,title,sub,"file" if is_file else "link",iso_to_dmy(stamp),palette.get(subject))))
        rows.sort(key=lambda r:r[0],reverse=self.sort.currentIndex() in (0,4))
        self.render([r[1] for r in rows],"Нет подходящих материалов" if self.store.files() or self.store.materials()
                    else "Добавь ссылку или перетащи сюда файлы")

    def preview(self,*_):
        if self.current_id() not in self.records:
            return
        file,data,title,name,stamp = self.records[self.current_id()]
        self.copy.setText("Скопировать путь" if file else "Скопировать ссылку")
        info = file_manager.human_size(data.get("size_bytes")) if file else data["url"]
        self.show_details("Файл" if file else "Ссылка",title,"\n".join(filter(None,[
            name,iso_to_dmy(stamp),info,", ".join(data.get("tags",[])),data.get("description")])))

    def reveal(self,uid):
        self.search_edit.clear()
        if uid not in self.records:
            self.mode.setCurrentIndex(0)
        if uid not in self.records:
            self.subj_filter.setCurrentIndex(0)
        self.select_id(uid)

    def activate(self):
        file,data,*_ = self.records[self.current_id()]
        ok = (file_manager.open_file(data["rel_path"]) if file
              else QDesktopServices.openUrl(QUrl.fromUserInput(data["url"])))
        if not ok:
            QMessageBox.warning(self,"Материалы","Не удалось открыть материал.")

    def copy_address(self):
        file,data,*_ = self.records[self.current_id()]
        QApplication.clipboard().setText(str(file_manager.full_path(data["rel_path"])) if file else data["url"])

    def edit(self,uid):
        file,data = self.records[uid][:2] if uid else (False,None)
        dialog = MaterialDialog(self.store,self,data,self.subj_filter.currentData())
        if uid:
            dialog.enable_delete(lambda:self.delete_item(uid))
        if dialog.exec():
            if file:
                name = dialog.fields["original_name"]
                if name!=data["original_name"]:
                    old = file_manager.full_path(data["rel_path"])
                    new = name if name.endswith(old.suffix) else name+old.suffix
                    if (Path(new).name!=new or old.parent.resolve()!=paths.files_dir().resolve()
                            or old.with_name(new).exists()):
                        QMessageBox.warning(self,"Материалы","Не удалось переименовать файл. Проверь имя и наличие файла.")
                        dialog.deleteLater()
                        return
                    dialog.fields.update(original_name=new,stored_name=new,rel_path=new)
                try:
                    self.store.update_file(uid,**dialog.fields)
                except (OSError,ValueError) as error:
                    QMessageBox.warning(self,"Материалы",str(error))
            elif uid:
                self.store.update_material(uid,**dialog.fields)
            else:
                uid = self.store.add_material(**dialog.fields)["id"]
            self.reveal(uid)
        dialog.deleteLater()

    def delete_item(self,uid=None):
        uid = uid or self.current_id()
        if uid not in self.records:
            return
        file,data,title,*_ = self.records[uid]
        what = "файл из хранилища планера" if file else "ссылку"
        if confirm(self,"Удаление материала",f"Удалить {what} «{title}»?"):
            if file:
                return self.remove_file(data)
            else:
                return self.store.delete_material(uid)
