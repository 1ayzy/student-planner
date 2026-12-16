"""Аттестация по предметам. Все требования — обычные задачи."""
from PyQt6.QtCore import Qt,pyqtSignal,QSize
from PyQt6.QtWidgets import (QCheckBox,QHBoxLayout,QTableWidget,QTableWidgetItem,
                             QHeaderView,QLabel,QPushButton,QAbstractItemView,QComboBox,
                             QStyledItemDelegate,QStyleOptionViewItem,QStyle)
from PyQt6.QtGui import QColor
from app.widgets.task_actions import confirm
from app.config import ASSESSMENT_TYPES
from app.dialogs.subject_dialog import SubjectDialog,remove_subject
from app.dialogs.calendar_picker import run_editor
from app.utils.theme import subject_colors
from app.utils import icons
from app.widgets.panel_page import PanelPage
from app.dialogs.exam_dialog import choose_exam_date
from app.utils.planning import entries,ORANGE,as_date
from app.utils.theme import colors
from app.widgets.task_panel import TaskPanel
from app.widgets.task_filters import TaskFilter


class SubjectNameDelegate(QStyledItemDelegate):
    """Фон строки задаёт тема, цвет названия остаётся цветом предмета."""
    def paint(self,painter,option,index):
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt,index)
        title,opt.text = opt.text,""
        style = opt.widget.style()
        painter.save()
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem,opt,painter,opt.widget)
        rect = style.subElementRect(QStyle.SubElement.SE_ItemViewItemText,opt,opt.widget).adjusted(5,0,0,0)
        painter.setFont(opt.font)
        brush = index.data(Qt.ItemDataRole.ForegroundRole)
        painter.setPen(brush.color() if brush else QColor(colors["fg"]))
        label = opt.fontMetrics.elidedText(title,Qt.TextElideMode.ElideRight,rect.width())
        painter.drawText(rect,Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,label)
        painter.restore()


class ExamsView(PanelPage):
    add_requested = pyqtSignal(str)
    selection_changed = pyqtSignal()

    def __init__(self,store,settings=None):
        super().__init__()
        self.store = store
        self.sid = None
        left = self.content
        bar = QHBoxLayout()
        left.addLayout(bar)
        self.new = QPushButton("＋  Новый предмет",objectName="primary")
        self.new.clicked.connect(lambda:self.edit_subject(None))
        bar.addWidget(self.new)
        bar.addStretch()
        self.status = QComboBox()
        self.status.addItems(["Все статусы","Сдано","Нужна дата","В работе","Готово к сдаче","Не сдано"])
        self.kind = QComboBox()
        self.kind.addItem("Все типы",None)
        for key,label in ASSESSMENT_TYPES.items():
            self.kind.addItem(label,key)
        self.settings = settings if settings is not None else {}
        for combo,key in ((self.status,"subject_status"),(self.kind,"subject_type")):
            value = self.settings.get(key,0)
            combo.setCurrentIndex(value if value in range(combo.count()) else 0)
            combo.currentIndexChanged.connect(self.reload)
            bar.addWidget(combo)
        self.table = QTableWidget(0,4)
        self.table.setObjectName("assessments")
        self.table.setIconSize(QSize(13,13))
        self.table.setItemDelegateForColumn(0,SubjectNameDelegate(self.table))
        self.table.setHorizontalHeaderLabels(["  Предмет","Тип","Задачи","Статус"])
        h = self.table.horizontalHeader()
        h.setSectionResizeMode(0,QHeaderView.ResizeMode.Stretch)
        for i,width in ((1,137),(2,75),(3,122)):
            h.setSectionResizeMode(i,QHeaderView.ResizeMode.Fixed)
            self.table.setColumnWidth(i,width)
        self.table.horizontalHeaderItem(0).setTextAlignment(Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter)
        self.table.verticalHeader().hide()
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.currentCellChanged.connect(self._select)
        self.table.cellDoubleClicked.connect(lambda *_:self.edit_subject(self.sid))
        left.addWidget(self.table,1)
        self.empty = QLabel("Нет подходящих предметов",objectName="secondary",alignment=Qt.AlignmentFlag.AlignCenter)
        left.addWidget(self.empty,1)
        left.addWidget(QLabel("Двойной клик по предмету открывает редактор",objectName="secondary"))
        self.filters = TaskFilter(settings if settings is not None else {},"assessment")
        self.filters.changed.connect(self._filter_tasks)
        self.panel = TaskPanel(store,settings=settings,section="assessment",filters=self.filters)
        self.columns.addWidget(self.panel)
        self.name = QLabel(objectName="section")
        self.name.setWordWrap(True)
        self.add = QPushButton("＋ Задача",objectName="primary")
        self.add.clicked.connect(lambda: self.add_requested.emit(self.sid))
        head = QHBoxLayout()
        head.addWidget(self.name,1)
        head.addWidget(self.add)
        self.panel.header.addLayout(head)
        change = QPushButton("Редактировать предмет",objectName="plain")
        change.clicked.connect(lambda:self.edit_subject(self.sid))
        self.panel.header.addWidget(change)
        self.exam = QPushButton()
        self.exam.setStyleSheet("color:#e78624;")
        self.exam.clicked.connect(lambda: choose_exam_date(self,store,self.sid))
        self.panel.header.addWidget(self.exam)
        self.passed = QCheckBox("Сдано")
        self.passed.clicked.connect(self._toggle)
        controls = QHBoxLayout()
        controls.addWidget(self.passed)
        controls.addStretch()
        controls.addWidget(self.filters)
        self.panel.header.addLayout(controls)
        self.reason = QLabel(objectName="secondary")
        self.reason.setWordWrap(True)
        self.panel.header.addWidget(self.reason)
        store.changed.connect(self.reload)
        self.reload()

    def edit_subject(self,sid):
        d = SubjectDialog(self.store,self,sid)
        if run_editor(d):
            self.reveal(d.sid)
        d.deleteLater()

    def delete_item(self):
        remove_subject(self,self.store,self.sid)

    def reveal(self,sid):
        self.sid = sid
        if not any(self.table.item(i,0).data(Qt.ItemDataRole.UserRole)==sid for i in range(self.table.rowCount())):
            self.kind.setCurrentIndex(0)
            self.status.setCurrentIndex(0)
        self.sid = sid
        self.reload()
        self.panel.archive.setChecked(self.filters.values["status"] in ("done","started"))
        self.panel.refresh()
        if self.table.currentItem():
            self.table.scrollToItem(self.table.currentItem())

    def _filter_tasks(self):
        self.panel.archive.setChecked(self.filters.values["status"] in ("done","started"))
        self._details()

    def _select(self,row,*_):
        if row>=0:
            self.sid = self.table.item(row,0).data(Qt.ItemDataRole.UserRole)
            self.panel.archive.setChecked(self.filters.values["status"] in ("done","started"))
            self.panel.highlight(None)
            self._details()
            self.selection_changed.emit()

    def _toggle(self,checked):
        sid = self.sid
        s = self.store.subject_by_id(sid)
        if not s:
            return
        if checked and s["assessment_type"]=="exam" and not s.get("exam_date"):
            if not choose_exam_date(self,self.store,sid):
                self._details()
                return
        pending = sum(not t["done"] for t in self.by_subject[sid])
        if checked and pending:
            if not confirm(self,"Сдать предмет",
                           f'«{s["name"]}» · осталось задач — {pending}. Завершить их и сдать предмет?',
                           "Завершить"):
                self._details()
                return
        self.store.set_passed(sid,checked,finish_tasks=checked)

    def reload(self,*_):
        self.table.blockSignals(True)
        subjects = self.store.subjects()
        self.settings.update(subject_status=self.status.currentIndex(),subject_type=self.kind.currentIndex())
        self.by_subject = {s["id"]:[] for s in subjects}
        for t in entries(self.store):
            if t.get("subject_id") in self.by_subject:
                self.by_subject[t["subject_id"]].append(t)
        palette = subject_colors(self.store)
        visible = []
        for s in subjects:
            if self.kind.currentData() and s["assessment_type"]!=self.kind.currentData():
                continue
            tasks = self.by_subject[s["id"]]
            done = sum(t["done"] for t in tasks)
            missing = s["assessment_type"]=="exam" and not s.get("exam_date")
            label = ("Сдано" if s.get("passed") else "Нужна дата" if missing else
                     "Готово к сдаче" if done==len(tasks) else "В работе")
            mode = self.status.currentText()
            if mode not in ("Все статусы",label) and not (mode=="Не сдано" and not s.get("passed")):
                continue
            visible.append((s,done,len(tasks),label))
        self.table.setRowCount(len(visible))
        self.table.setVisible(bool(visible))
        self.empty.setVisible(not visible)
        selected = 0
        for row,(s,done,total,label) in enumerate(visible):
            if s["id"]==self.sid:
                selected=row
            for col,value in enumerate((s["name"],ASSESSMENT_TYPES.get(s["assessment_type"],"—"),
                                        f"{done} / {total}",label)):
                item = QTableWidgetItem(value)
                item.setToolTip(value.strip())
                item.setData(Qt.ItemDataRole.UserRole,s["id"])
                if col:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if col==0:
                    color = palette[s["id"]]
                    item.setIcon(icons.dot(color))
                    item.setForeground(QColor(color))
                if col==1 and s["assessment_type"]=="exam":
                    item.setForeground(QColor(ORANGE))
                if col==3:
                    item.setForeground(QColor({"Сдано":colors["active"],"Нужна дата":ORANGE,
                                               "Готово к сдаче":"#28b786"}.get(label,colors["muted"])))
                self.table.setItem(row,col,item)
        if visible:
            self.table.selectRow(selected)
        self.sid = visible[selected][0]["id"] if visible else None
        self.table.blockSignals(False)
        self._details()
        self.selection_changed.emit()

    def _details(self):
        s = self.store.subject_by_id(self.sid)
        self.panel.setVisible(bool(s))
        if not s:
            return
        self.name.setText(s["name"])
        passed = s.get("passed")
        exam = s["assessment_type"]=="exam"
        d = as_date(s.get("exam_date"))
        self.exam.setVisible(exam)
        self.exam.setText("Экзамен  ·  "+(d.strftime("%d.%m.%Y") if d else "Указать дату"))
        self.add.setEnabled(not passed)
        self.passed.setChecked(bool(passed))
        ready = self.store.ready(self.sid)
        self.reason.setText("Предмет скрыт в календаре" if passed else
                            "При сдаче можно завершить оставшиеся задачи" if not ready else
                            "Укажи дату экзамена" if exam and not d else "Все задачи завершены")
        self.panel.populate([t for t in self.by_subject[self.sid] if self.filters.accepts(t)])

