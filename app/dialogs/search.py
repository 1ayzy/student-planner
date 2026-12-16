"""Поиск по разделам с переходом к записи."""
from PyQt6.QtCore import Qt,QSize
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QDialog,QHBoxLayout,QVBoxLayout,QListWidget,QListWidgetItem,
                             QLabel,QLineEdit,QFrame,QPushButton,QAbstractItemView)
from app.widgets.collection import add_row,ROLE
from app.utils import icons,theme
from app.utils.planning import entries,short_date
from app.utils.dates import iso_to_dmy

GROUPS = (("task","Задачи","check-square"),("subject","Предметы","books"),
          ("mark","Метки дат","bookmark-simple"),("material","Материалы","link"))


class SearchDialog(QDialog):
    def __init__(self,parent,query):
        super().__init__(parent)
        self.store = parent.store
        self.setWindowTitle("Поиск по планеру")
        self.resize(820,525)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        rail = QFrame(objectName="rail")
        rail.setFixedWidth(198)
        layout.addWidget(rail)
        nav = QVBoxLayout(rail)
        nav.setContentsMargins(12,21,12,16)
        nav.addWidget(QLabel("  РАЗДЕЛЫ",objectName="caption"))
        self.mode = ""
        self.buttons = {}
        for key,title,symbol in (("","Все","magnifying-glass"),*GROUPS):
            b = QPushButton(objectName="nav",checkable=True)
            b.setIcon(icons.icon("ph."+symbol,theme.colors["active"]))
            b.clicked.connect(lambda _,k=key:self.choose(k))
            b.setAutoDefault(False)
            self.buttons[key]=(b,title)
            nav.addWidget(b)
        nav.addStretch()
        main = QVBoxLayout()
        main.setContentsMargins(20,18,20,16)
        layout.addLayout(main,1)
        self.query = QLineEdit(query,placeholderText="Поиск по планеру")
        self.query.setClearButtonEnabled(True)
        self.query.textChanged.connect(self.refresh)
        main.addWidget(self.query)
        self.list = QListWidget(objectName="collection")
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.list.itemActivated.connect(lambda *_:self.accept())
        main.addWidget(self.list,1)
        self.empty = QLabel("Ничего не найдено",objectName="secondary",alignment=Qt.AlignmentFlag.AlignCenter)
        main.addWidget(self.empty,1)
        self.open = QPushButton("Открыть",objectName="primary")
        self.open.setDefault(True)
        self.open.clicked.connect(self.accept)
        main.addWidget(self.open,0,Qt.AlignmentFlag.AlignRight)
        self.refresh()
        self.query.setFocus()
        self.query.selectAll()

    def choose(self,key):
        self.mode = key
        self.refresh()

    def refresh(self,*_):
        q = self.query.text().casefold().strip()
        results = self.store.search(q)
        self.list.clear()
        tasks = {t["id"]:t for t in entries(self.store)}
        palette = theme.subject_colors(self.store)
        subjects = {r["id"]:r.get("subject_id") for r in (*tasks.values(),*self.store.materials(),*self.store.files())}
        first = None
        for key,(button,label) in self.buttons.items():
            n = sum(not key or r["kind"]==key or (key=="material" and r["kind"]=="file") for r in results)
            button.setText(f"  {label}   ·   {n}")
            button.setChecked(key==self.mode)
        for key,title,symbol in GROUPS:
            if self.mode and key!=self.mode:
                continue
            group = [r for r in results if r["kind"]==key or (key=="material" and r["kind"]=="file")]
            if not group:
                continue
            head = QListWidgetItem(f"   {title.upper()}    ·    {len(group)}",self.list)
            head.setFlags(Qt.ItemFlag.NoItemFlags)
            head.setSizeHint(QSize(0,33))
            head.setForeground(QColor(theme.colors["muted"]))
            for r in group:
                kind,uid = r["kind"],r["id"]
                info = r["subtitle"]
                stamp = ""
                if kind=="task":
                    t = tasks[uid]
                    info = t["subject"]
                    stamp = short_date(t["due"]) if t["due"] else ""
                elif kind=="mark":
                    info = iso_to_dmy(self.store.mark_by_id(uid).get("date")) or "Без даты"
                elif kind=="subject":
                    info = "Сдано" if self.store.subject_by_id(uid).get("passed") else "Не сдано"
                color = palette.get(uid if kind=="subject" else subjects.get(uid))
                item = add_row(self.list,(kind,uid),r["title"],info,"file" if kind=="file" else symbol,stamp,color)
                if first is None:
                    first=item
        self.list.setVisible(first is not None)
        self.empty.setVisible(first is None)
        self.open.setEnabled(first is not None)
        if first is not None:
            self.list.setCurrentItem(first)

    def accept(self):
        item = self.list.currentItem()
        if item and item.data(ROLE):
            self.result_key = item.data(ROLE)
            super().accept()
