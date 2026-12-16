"""Полный список задач с фильтрами и группировкой."""
from collections import defaultdict
from app.widgets.task_filters import TaskFilter
from app.widgets.panel_page import PanelPage
from app.widgets.task_actions import clear_completed
from PyQt6.QtWidgets import QHBoxLayout, QPushButton, QComboBox, QLabel, QWidget, QSplitter
from PyQt6.QtCore import Qt, pyqtSignal
from app.utils.planning import effective_important
from app.widgets.task_panel import TaskPanel,task_menu
from app.config import ASSESSMENT_GROUP_ORDER
from app.dialogs.task_dialog import edit_entry
from app.utils.planning import entries, urgency, group_name
from app.widgets.entries import EntryList


class TasksView(PanelPage):
    create_requested = pyqtSignal(object)
    def __init__(self, store, settings=None):
        super().__init__()
        self.store = store
        root = self.content
        self.columns.removeItem(root)
        self.center = QWidget()
        self.center.setLayout(root)
        self.center.setMinimumWidth(475)
        self.split = QSplitter(Qt.Orientation.Horizontal)
        self.split.setChildrenCollapsible(False)
        self.split.setHandleWidth(7)
        self.split.addWidget(self.center)
        self.columns.addWidget(self.split)
        self.clear_done = QPushButton("Очистить выполненные",objectName="danger")
        self.clear_done.clicked.connect(lambda: clear_completed(self,store,self.visible_tasks))
        header = QHBoxLayout()
        root.removeWidget(self.heading)
        header.addWidget(self.heading,1)
        header.addWidget(self.clear_done)
        root.addLayout(header)
        bar = QHBoxLayout()
        create = self.create = QPushButton("Создать задачу", objectName="primary")
        create.clicked.connect(self.add_item)
        bar.addWidget(create)
        bar.addStretch()
        self.settings = settings if settings is not None else {}
        self.subject = None
        self.filters = TaskFilter(self.settings,"tasks",default="open")
        self.filters.changed.connect(self.reload)
        bar.addWidget(self.filters)
        self.sort = QComboBox()
        self.sort.addItems(["По дедлайну", "По приоритету", "По аттестации"])
        order = self.settings.get("tasks_order",0)
        self.sort.setCurrentIndex(order if order in range(3) else 0)
        bar.addWidget(self.sort)
        self.sort.currentIndexChanged.connect(self.reload)
        root.addLayout(bar)
        self.list = EntryList(store)
        self.list.menu_requested.connect(lambda t,pos: task_menu(self,store,t,pos))
        self.list.edit_requested.connect(lambda t: edit_entry(self, store, t))
        root.addWidget(self.list, 1)
        self.empty = QLabel("Задач по этому фильтру нет", objectName="secondary",
                            alignment=Qt.AlignmentFlag.AlignCenter)
        root.addWidget(self.empty, 1)
        self.panel = TaskPanel(store,settings=self.settings,section="tasks",filters=self.filters)
        self.panel.setMinimumWidth(252)
        self.split.addWidget(self.panel)
        ratio = self.settings.get("tasks_right_ratio",.29)
        if not isinstance(ratio,(float,int)) or not 0<ratio<1:
            ratio = .29
        self.split.setSizes([round(10000*(1-ratio)),round(10000*ratio)])
        self.split.splitterMoved.connect(self._remember_width)
        self._previous_status = "open"
        self.panel.archive.clicked.connect(self._toggle_archive)
        self.list.dragging.connect(self.panel.drag)
        self.list.dropped.connect(self.panel.drop)
        self.list.picked.connect(lambda _: self.panel.highlight(None))
        self.panel.picked.connect(lambda _: self.list.highlight(None))
        self.panel.active.rows.dropped.connect(self._return_to_plan)
        self.refresh()
        store.changed.connect(self.refresh)

    def _remember_width(self,*_):
        sizes = self.split.sizes()
        if sum(sizes):
            self.settings["tasks_right_ratio"] = sizes[1]/sum(sizes)

    def _return_to_plan(self,t,pos):
        if self.center.rect().contains(self.center.mapFromGlobal(pos)):
            self.store.change_entry(t,status="todo")

    def _toggle_archive(self,checked):
        # При открытии выполненных сохраняем видимость задач в работе.
        if checked:
            self._previous_status = self.filters.values["status"]
            self.filters.choose("status","started" if self._previous_status not in ("idle","todo") else "done")
        else:
            self.filters.choose("status",self._previous_status)

    def reveal(self,t):
        active = t["status"]=="in_progress"
        self.list.highlight(None if active else t["id"],True)
        self.panel.highlight(t if active else None,True)

    def add_item(self):
        self.create_requested.emit(self.subject)

    def refresh(self,*_):
        if not self.store.subject_by_id(self.subject):
            self.subject = None
        self.reload()

    def reload(self, *_):
        sid = self.subject
        self.settings["tasks_order"] = self.sort.currentIndex()
        archived = self.filters.values["status"] in ("done","started")
        self.panel.archive.setChecked(archived)
        self.panel.archive.setText("К плану" if archived else "Выполненные")
        self.clear_done.setVisible(archived)
        self.empty.setText("Нет выполненных задач" if archived else "Задач по этому фильтру нет")
        active = []
        groups = defaultdict(list)
        order = self.sort.currentIndex()
        def key(t):
            pin = not effective_important(t)
            if order == 1:
                return pin, -t["priority"], urgency(t)
            return urgency(t) if order == 0 else (pin, urgency(t))

        for t in sorted(entries(self.store), key=key):
            if sid and sid != t.get("subject_id"):
                continue
            if not self.filters.accepts(t):
                continue
            if t["status"]=="in_progress":
                active.append(t)
                continue
            label = (group_name(t), "", t["_assessment"])[order]
            groups[label].append(t)
        if order == 0:
            groups = {name: sorted(rows, key=lambda t: not effective_important(t)) for name,rows in groups.items()}
        if order == 2:
            groups = {v: groups[k] for k,v in ASSESSMENT_GROUP_ORDER if k in groups}
        self.visible_tasks = [t for rows in groups.values() for t in rows]
        self.list.populate(groups)
        self.panel.populate(active)
        self.clear_done.setEnabled(bool(self.visible_tasks))
        selected = next((t for t in self.visible_tasks if t["id"]==self.list.chosen),None)
        self.list.highlight(selected["id"] if selected else None)
        self.list.setVisible(bool(groups))
        self.empty.setVisible(not groups)

