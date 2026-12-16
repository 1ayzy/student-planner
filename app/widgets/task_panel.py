"""Очереди задач для календаря, задач и предметов."""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QFrame,QLabel,QPushButton,QVBoxLayout,QHBoxLayout,
                             QSplitter,QMenu)
from app.widgets.entries import EntryList
from app.widgets.task_actions import clear_completed
from app.utils.planning import urgency, queue_order, group_name
from app.dialogs.task_dialog import edit_entry
from app.dialogs.exam_dialog import choose_exam_date


def task_menu(parent, store, t, point):
    menu = QMenu(parent)
    actions = {}
    def option(title, **changes):
        actions[menu.addAction(title)] = changes
    edit = menu.addAction("Edit")
    if not t.get("exam"):
        if not t["hot"]:
            option("Снять важность" if t["important"] else "Отметить важной",important=not t["important"])
        menu.addSeparator()
        for value,title in (("todo","Вернуть в план"),("in_progress","Взять в работу"),("done","Завершить")):
            if value != t["status"]:
                option(title,status=value)
    selected = menu.exec(point)
    if selected == edit:
        if t.get("exam"):
            choose_exam_date(parent,store,t["subject_id"])
        else:
            edit_entry(parent,store,t)
    elif selected in actions:
        store.change_entry(t,**actions[selected])
    menu.deleteLater()


class Queue(QFrame):
    def __init__(self,store,title,empty):
        super().__init__()
        self.setMinimumHeight(98)
        root = QVBoxLayout(self)
        root.setContentsMargins(0,5,0,4)
        head = QHBoxLayout()
        self.title = QLabel(title,objectName="section")
        head.addWidget(self.title)
        head.addStretch()
        self.count = QLabel(objectName="badge")
        head.addWidget(self.count)
        root.addLayout(head)
        self.rows = EntryList(store,compact=True)
        self.empty = empty
        self.hint = QLabel(empty,objectName="secondary",alignment=Qt.AlignmentFlag.AlignCenter)
        self.hint.setWordWrap(True)
        root.addWidget(self.rows,1)
        root.addWidget(self.hint,1)

    def populate(self,rows):
        groups = {}
        for t in rows:
            if t["status"]=="in_progress" and not t["hot"]:
                label = "Важные" if t["important"] else "Остальные"
            else:
                label = group_name(t) if not t["done"] else ""
            groups.setdefault(label,[]).append(t)
        if list(groups)==["Остальные"]:
            groups = {"":rows}
        self.rows.populate(groups)
        self.count.setText(str(len(rows)))
        self.hint.setVisible(not rows)
        self.rows.setVisible(bool(rows))


class TaskPanel(QFrame):
    picked = pyqtSignal(dict)

    def __init__(self,store,grid=None,*,settings=None,section="calendar",filters=None):
        super().__init__(objectName="agenda")
        self.settings = settings if settings is not None else {}
        self.split_key = section+"_split"
        self.filters = filters
        self.grid = grid
        self.store = store
        self.selected = None
        self.tasks = []
        root = QVBoxLayout(self)
        root.setContentsMargins(13,15,12,12)
        root.setSpacing(9)
        self.header = QVBoxLayout()
        root.addLayout(self.header)
        self.active = Queue(store,"В процессе","Нет задач в работе")
        self.waiting = None
        self.archive = QPushButton("Выполненные",objectName="primary",checkable=True)
        if section=="tasks":
            self.panes = (self.active,)
            root.addWidget(self.active,1)
        else:
            self.waiting = Queue(store,"Запланировано","Список пуст")
            self.panes = (self.active,self.waiting)
            self.split = QSplitter(Qt.Orientation.Vertical)
            self.split.setChildrenCollapsible(False)
            self.split.setHandleWidth(9)
            for pane in self.panes:
                self.split.addWidget(pane)
            ratio = self.settings.get(self.split_key,0.32)
            if not isinstance(ratio,(float,int)) or not 0<ratio<1:
                ratio = 0.32
            self.split.setSizes([round(1000*ratio),round(1000*(1-ratio))])
            self.split.splitterMoved.connect(self._remember_split)
            root.addWidget(self.split,1)
            self.archive.setChecked(bool(filters and filters.values["status"] in ("done","started")))
            self.archive.clicked.connect(self._toggle_archive)
            self.clear_done = QPushButton("Очистить выполненные",objectName="danger")
            self.clear_done.clicked.connect(lambda: clear_completed(self,store,self.tasks))
            root.addWidget(self.clear_done)
        root.addWidget(self.archive)
        for pane in self.panes:
            pane.rows.picked.connect(self.select)
            pane.rows.edit_requested.connect(self.edit)
            pane.rows.menu_requested.connect(lambda t,pos: task_menu(self,store,t,pos))
            pane.rows.dragging.connect(self.drag)
            pane.rows.dropped.connect(self.drop)

    def _remember_split(self,*_):
        sizes = self.split.sizes()
        if sum(sizes):
            self.settings[self.split_key] = sizes[0]/sum(sizes)

    def _toggle_archive(self,checked):
        if self.filters and self.filters.values["status"] not in ("all","idle"):
            self.filters.choose("status","done" if checked else "all")
        self.refresh()

    def edit(self,t):
        if t:
            edit_entry(self,self.store,t)

    def populate(self,rows):
        self.tasks = sorted(rows,key=urgency)
        self.refresh()

    def refresh(self):
        archived = self.archive.isChecked()
        status = self.filters.values["status"] if self.filters else "all"
        self.active.hint.setText("Задачи в работе скрыты фильтром" if status in ("todo","done","idle")
                                 else self.active.empty)
        self.active.populate(sorted((t for t in self.tasks if t["status"]=="in_progress"),key=queue_order))
        if self.waiting:
            self.waiting.hint.setText("Запланированные задачи скрыты фильтром" if status=="in_progress"
                                      else self.waiting.empty)
            self.waiting.title.setText("Выполнено" if archived else "Запланировано")
            self.waiting.populate([t for t in self.tasks if t["status"]==("done" if archived else "todo")])
            n = sum(t["done"] for t in self.tasks)
            self.clear_done.setVisible(archived)
            self.clear_done.setEnabled(n>0)
            limited = self.filters and self.filters.values["status"] not in ("all","done","idle","started")
            self.archive.setText("К плану" if archived else "Выполненные" if limited else f"Выполненные  ·  {n}")
        uid = self.selected["id"] if self.selected else None
        current = next((t for t in self.tasks if t["id"]==uid and
                        (t["status"]=="in_progress" or t["done"]==archived)),None)
        self.highlight(current)

    def select(self,t):
        self.highlight(t)
        self.picked.emit(t)

    def highlight(self,t,reveal=False):
        if self.waiting and t and t["status"]!="in_progress" and self.archive.isChecked()!=t["done"]:
            self.archive.setChecked(t["done"])
            self.refresh()
        self.selected = t
        for pane in self.panes:
            pane.rows.highlight(t["id"] if t else None,reveal)

    def drag(self,pos):
        for pane in self.panes:
            over = pane.rect().contains(pane.mapFromGlobal(pos))
            if bool(pane.objectName())==over:
                continue
            pane.setObjectName("target" if over else "")
            pane.style().unpolish(pane)
            pane.style().polish(pane)
            pane.update()

    def drop_from_calendar(self,t,pos):
        self.drop(t,pos,from_grid=True)

    def drop(self,t,pos,from_grid=False):
        for pane in self.panes:
            pane.setObjectName("")
            pane.style().unpolish(pane)
            pane.style().polish(pane)
            pane.update()
        if self.grid and not from_grid:
            self.grid.schedule_drop(t,pos)
        if self.active.rect().contains(self.active.mapFromGlobal(pos)):
            self.store.change_entry(t,status="todo" if t["status"]=="in_progress" else "in_progress")
        elif self.waiting and self.waiting.rect().contains(self.waiting.mapFromGlobal(pos)):
            self.store.change_entry(t,status="done" if self.archive.isChecked() else "todo")

