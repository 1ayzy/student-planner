from PyQt6.QtWidgets import QPushButton,QComboBox
from app.widgets.collection import Collection
from app.utils.theme import subject_colors
from app.dialogs.marks_dialog import MarksDialog
from app.dialogs.calendar_picker import run_editor
from app.utils.dates import iso_to_dmy
from app.widgets.task_actions import confirm
from app.widgets.entries import EntryList
from app.widgets.task_panel import task_menu
from app.utils.planning import entries,queue_order
from app.dialogs.task_dialog import edit_entry


class MarksView(Collection):
    def __init__(self,store):
        super().__init__(store,"Поиск по меткам и заметкам")
        new = QPushButton("＋  Новая метка",objectName="primary")
        new.clicked.connect(lambda:self.edit_item(None))
        self.bar.addWidget(new)
        self.bar.addStretch()
        self.mode = QComboBox()
        self.mode.addItems(["Все метки","С датой","Без даты","Со связанными задачами"])
        self.sort = QComboBox()
        self.sort.addItems(["По дате","По названию","По числу задач"])
        for combo in (self.mode,self.sort):
            self.controls.addWidget(combo)
            combo.currentIndexChanged.connect(self.reload)
        self.action("Редактировать",self.activate,True)
        self.linked = EntryList(store,compact=True)
        self.linked.menu_requested.connect(lambda t,pos:task_menu(self,store,t,pos))
        self.linked.edit_requested.connect(lambda t:edit_entry(self,store,t))
        self.actions.addWidget(self.linked)
        self.side.setStretch(3,1)
        self.side.setStretch(4,0)
        store.changed.connect(self.reload)
        self.reload()

    def reload(self,*_):
        query = self.search_edit.text().strip().casefold()
        mode = self.mode.currentIndex()
        self.links = {}
        for t in entries(self.store):
            self.links.setdefault(t.get("mark_id"),[]).append(t)
        marks = [m for m in self.store.marks() if query in (m["name"]+" "+(m.get("description") or "")).casefold()
                 and (True,bool(m.get("date")),not m.get("date"),m["id"] in self.links)[mode]]
        def key(m):
            return (m.get("date") or "9999",m["name"].casefold(),-len(self.links.get(m["id"],[])))[self.sort.currentIndex()]
        palette = subject_colors(self.store)
        def marker(mid):
            ids = {t.get("subject_id") for t in self.links.get(mid,[])}
            return palette.get(next(iter(ids))) if len(ids)==1 else None
        rows = [(m["id"],m["name"],m.get("description") or f'Связанных задач · {len(self.links.get(m["id"],[]))}',
                 "bookmark-simple",iso_to_dmy(m.get("date")) or "Без даты",marker(m["id"])) for m in sorted(marks,key=key)]
        self.render(rows,"Метки не найдены" if self.store.marks() else "Добавь метку, чтобы связать дедлайны нескольких задач")

    def preview(self,*_):
        m = self.store.mark_by_id(self.current_id())
        if m:
            linked = self.links.get(m["id"],[])
            self.show_details("Метка даты",m["name"],"\n".join(filter(None,[
                iso_to_dmy(m.get("date")) or "Без даты",m.get("description"),f"Связанных задач · {len(linked)}"])))
            self.linked.populate({"":sorted(linked,key=queue_order)})

    def activate(self):
        self.edit_item(self.current_id())

    def edit_item(self,mid):
        dialog = MarksDialog(self.store,self,mid)
        if mid:
            dialog.enable_delete(lambda:self.delete_item(mid))
        if run_editor(dialog):
            self.reveal(dialog.mid)
        dialog.deleteLater()

    def reveal(self,mid):
        self.search_edit.clear()
        self.mode.setCurrentIndex(0)
        self.select_id(mid)

    def delete_item(self,mid=None):
        mid = mid or self.current_id()
        if mid and confirm(self,"Удаление метки","Удалить метку? Связанные дедлайны сохранят свои даты."):
            return self.store.delete_mark(mid)
