"""Выбор дат, недельное и месячное расписание."""
from datetime import date, timedelta
from calendar import monthrange
from PyQt6.QtCore import QTime, QTimer, pyqtSignal, Qt
from PyQt6.QtWidgets import QWidget,QHBoxLayout,QVBoxLayout,QPushButton,QLabel
from app.widgets.month import MonthGrid
from app.widgets.task_filters import TaskFilter
from app.utils.planning import period_title
from app.widgets.task_panel import TaskPanel,task_menu
from app.dialogs.task_dialog import edit_entry
from app.dialogs.exam_dialog import choose_exam_date
from app.utils.planning import MONTHS,entries,calendar_order,date_range,on_day,exam_event
from app.utils.theme import subject_colors


class CalendarView(QWidget):
    filter_changed = pyqtSignal(object)
    period_changed = pyqtSignal()

    def __init__(self,store,picker=None,settings=None):
        super().__init__()
        self.store = store
        self.settings = settings if settings is not None else {}
        self.today = self.focus = self.cursor_day = date.today()
        self.days = set()
        self.anchor = self.subject = self.uid = None
        self.count = self.settings.get("calendar_weeks",0)
        if self.count not in range(5):
            self.count = 0
        self.picker = picker
        root = QHBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        root.setSpacing(0)
        center = QVBoxLayout()
        center.setContentsMargins(20,19,20,12)
        center.setSpacing(12)
        root.addLayout(center,1)
        header = QHBoxLayout()
        self.title = QLabel(objectName="heading")
        self.title.setFixedHeight(34)
        header.addWidget(self.title)
        header.addStretch()
        self.clear = QPushButton("Сбросить",objectName="plain")
        self.clear.clicked.connect(self.clear_selection)
        header.addWidget(self.clear)
        self.action = QPushButton(objectName="primary")
        self.action.clicked.connect(self.action_click)
        header.addWidget(self.action)
        center.addLayout(header)
        tools = QHBoxLayout()
        tools.setSpacing(5)
        for label, fn in (("‹",lambda: self.step(-1)),("Сегодня",self.reset),("›",lambda: self.step(1))):
            b = QPushButton(label)
            if label!="Сегодня":
                b.setFixedWidth(32)
                b.setStyleSheet("font-size:20px; padding: 1px;")
            b.setFixedHeight(32)
            b.clicked.connect(fn)
            tools.addWidget(b)
        tools.addStretch()
        if not picker:
            self.filters = TaskFilter(self.settings,"calendar")
            self.filters.changed.connect(self._filter_tasks)
            tools.addWidget(self.filters)
            tools.addSpacing(5)
        self.month = QPushButton("Месяц",objectName="segment",checkable=True)
        self.month.setToolTip("Месяц · 5")
        self.month.clicked.connect(lambda: self.period(0))
        tools.addWidget(self.month)
        tools.addWidget(QLabel("Недели",objectName="secondary"))
        self.periods = [self.month]
        for n in range(1,5):
            button = QPushButton(str(n),objectName="segment",checkable=True)
            button.setFixedWidth(33)
            button.setToolTip(f"Показать недель подряд · {n}")
            button.clicked.connect(lambda _,value=n: self.period(value))
            self.periods.append(button)
            tools.addWidget(button)
        center.addLayout(tools)
        self.grid = MonthGrid(store)
        self.grid.step_requested.connect(self.step)
        self.grid.picking = picker is not None
        self.grid.single = picker is not None and picker.mode!="plan"
        self.grid.range_selected.connect(self.select_range)
        self.grid.edit_requested.connect(self.edit_task)
        self.grid.expand.connect(self._expand)
        self.grid.select.connect(self.select)
        self.grid.pick.connect(self.pick_day)
        self.grid.create.connect(self.new_task)
        self.grid.context.connect(lambda t,pos: task_menu(self,store,t,pos))
        center.addWidget(self.grid,1)
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.timer.timeout.connect(self.check_day)
        self._schedule_tick()
        if picker:
            self.panel = picker.options
            root.addWidget(self.panel)
            self.days = set(picker.days)
            self.anchor = min(self.days,default=None)
            self.focus = self.cursor_day = self.anchor or picker.initial
            self.count = picker.count
            self.reload()
            return
        self.panel = TaskPanel(store,self.grid,settings=self.settings,section="calendar",filters=self.filters)
        self.grid.dragging_task.connect(self.panel.drag)
        self.grid.dropped_task.connect(self.panel.drop_from_calendar)
        self.panel.setFixedWidth(290)
        self.panel.picked.connect(self.pick_from_panel)
        self.panel.archive.clicked.connect(self._archive_changed)
        root.addWidget(self.panel)
        self.exam_hint = QPushButton(objectName="plain")
        self.exam_hint.setStyleSheet("color:#e78624;")
        self.exam_hint.clicked.connect(self._open_exam)
        self.panel.header.addWidget(self.exam_hint)
        store.changed.connect(self.reload)
        self.reload()

    def _filter_tasks(self):
        self.panel.archive.setChecked(self.filters.values["status"] in ("done","started"))
        self.uid = None
        self.reload()

    def _archive_changed(self):
        if self.current and self.current["status"]!="in_progress":
            self.uid = None
            self.reload()

    def _open_exam(self):
        if len(self.day_exams)==1:
            self.pick(self.day_exams[0])
        else:
            from PyQt6.QtWidgets import QMenu
            menu = QMenu(self)
            for exam in self.day_exams:
                menu.addAction(exam["subject"]).triggered.connect(lambda _,t=exam: self.pick(t))
            menu.exec(self.exam_hint.mapToGlobal(self.exam_hint.rect().bottomLeft()))
            menu.deleteLater()

    def _schedule_tick(self):
        self.timer.start(60000-QTime.currentTime().msecsSinceStartOfDay()%60000)

    def check_day(self):
        self._schedule_tick()
        if date.today()!=self.today:
            if self.cursor_day==self.today and not self.days:
                self.focus = self.cursor_day = date.today()
            self.today=date.today()
            self.reload()
        else:
            self.grid.update()

    def set_subject(self,sid):
        self.subject = sid
        self.clear_selection()
        self.filter_changed.emit(sid)

    def reset(self):
        self.focus = self.cursor_day = date.today()
        if self.picker:
            self.reload()
        else:
            self.clear_selection()

    def clear_selection(self):
        self.days.clear()
        if not self.picker:
            self.panel.archive.setChecked(self.filters.values["status"] in ("done","started"))
        elif self.picker.mode=="deadline":
            self.picker.mark_id = None
        self.uid = self.anchor = None
        self.reload()

    def select_range(self,start,end,days):
        self.anchor,self.cursor_day,self.days = start,end,days
        self.uid = None
        if self.picker:
            self.picker.mark_id = None
        else:
            self.panel.archive.setChecked(self.filters.values["status"] in ("done","started"))
        self.reload()

    def select(self,day,modifiers=Qt.KeyboardModifier.NoModifier):
        if not day:
            return
        self.cursor_day = day
        self.uid = None
        if self.picker:
            self.picker.mark_id = None
            if self.picker.mode!="plan":
                modifiers = Qt.KeyboardModifier.NoModifier
        if modifiers & Qt.KeyboardModifier.ShiftModifier and self.anchor:
            self.days = date_range(self.anchor,day)
        elif modifiers & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.MetaModifier):
            self.days.symmetric_difference_update({day})
            self.anchor = day if self.days else None
        else:
            self.days = {day}
            self.anchor = day
        if not self.picker:
            self.panel.archive.setChecked(self.filters.values["status"] in ("done","started"))
        self.reload()

    def pick_from_panel(self,t):
        shown = {d for week in self.grid.weeks for d in week}
        if t["day"] and not any(on_day(t,d) for d in shown):
            self.focus = self.cursor_day = t["day"]
            self.reload()
        self.pick(t)

    def pick_day(self,t,day):
        if day:
            self.select(day)
        self.pick(t)

    def pick(self,t):
        self.uid = t["id"]
        # Выделение не должно сдвигать сетку под курсором.
        self.current = t
        self.grid.current = t
        self.grid.update()
        self.panel.highlight(t if not t.get("exam") else None,True)
        self._selection_ui()

    def _expand(self,day):
        self.focus = day
        self.count = 1
        self.settings["calendar_weeks"] = 1
        self.period_changed.emit()
        self.select(day)

    def period(self,count):
        self.count = int(count)
        self.focus = self.cursor_day
        if not self.picker:
            self.settings["calendar_weeks"] = self.count
            self.period_changed.emit()
        self.reload()

    def handle_key(self,event):
        mods = event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier
        if mods & ~Qt.KeyboardModifier.ShiftModifier:
            return False
        key = event.key()
        if Qt.Key.Key_1<=key<=Qt.Key.Key_5 and not mods:
            self.period((key-Qt.Key.Key_0)%5)
            return True
        delta = {Qt.Key.Key_Left:-1,Qt.Key.Key_Right:1,Qt.Key.Key_Up:-7,Qt.Key.Key_Down:7}.get(key)
        if delta is None:
            return False
        if mods and not self.anchor:
            self.anchor = self.cursor_day
        dest = self.cursor_day+timedelta(days=delta)
        if self.count:
            first,last = self.grid.weeks[0][0],self.grid.weeks[-1][-1]
            if dest<first or dest>last:
                self.focus += timedelta(days=-7 if dest<first else 7)
        elif (dest.year,dest.month)!=(self.focus.year,self.focus.month):
            self.focus = dest
        self.select(dest,mods)
        return True

    def step(self,offset):
        if self.count:
            self.focus += timedelta(days=7*offset)
            self.cursor_day += timedelta(days=7*offset)
        else:
            y,m = divmod(self.focus.year*12+self.focus.month-1+offset,12)
            self.focus = self.cursor_day = date(y,m+1,min(self.cursor_day.day,monthrange(y,m+1)[1]))
        self.reload()

    def edit_task(self,t):
        if t.get("exam"):
            choose_exam_date(self,self.store,t["subject_id"])
        else:
            edit_entry(self,self.store,t)

    def action_click(self):
        if self.current:
            self.edit_task(self.current)
        else:
            self.new_task()

    def new_task(self):
        if not self.days:
            return
        uid = edit_entry(self,self.store,days=self.days,subject_id=self.subject)
        if uid:
            t = next(t for t in entries(self.store) if t["id"]==uid)
            if self.subject and t.get("subject_id")!=self.subject:
                self.set_subject(None)
            self.days.clear()
            self.anchor = None
            self.focus = self.cursor_day = t["day"] or self.focus
            self.uid = uid
            self.reload()

    def reload(self,*_):
        subj = self.store.subject_by_id(self.subject)
        if not subj or subj.get("passed"):
            self.subject = None
        rows = [t for t in entries(self.store) if not t["closed"] and
                (not self.subject or t.get("subject_id")==self.subject)]
        exams = [exam_event(s) for s in self.store.subjects() if not s.get("passed") and
                 s["assessment_type"]=="exam" and s.get("exam_date") and
                 (not self.subject or s["id"]==self.subject)]
        if not self.picker:
            rows = [t for t in rows if self.filters.accepts(t)]
            exams = [t for t in exams if self.filters.accepts(t)]
        tasks = sorted(exams + rows,key=calendar_order)
        self.current = next((t for t in tasks if t["id"]==self.uid),None)
        if not self.current:
            self.uid = None
        self.grid.anchor = self.anchor
        self.grid.cursor_day = self.cursor_day
        self.grid.display(self.focus,self.count,tasks,subject_colors(self.store),self.days,self.current)
        first = self.grid.weeks[0][0]
        last = self.grid.weeks[-1][-1]
        title = f"{MONTHS[self.focus.month-1]} {self.focus.year}"
        if self.count:
            title = period_title(first,last)
        self.title.setText(title)
        for i,b in enumerate(self.periods):
            b.setChecked(i==self.count)
        if self.picker:
            self.action.hide()
            self.clear.setVisible(bool(self.days))
            self.picker.sync(self.days)
            return
        self.day_exams = [e for e in exams if e["day"] in self.days]
        self.exam_hint.setVisible(bool(self.day_exams))
        if self.day_exams:
            self.exam_hint.setText("Экзамен · "+self.day_exams[0]["subject"] if len(self.day_exams)==1
                                   else f"Экзамены · {len(self.day_exams)}")
        self._selection_ui()
        self.panel.populate([t for t in rows if t["status"]=="in_progress" or not self.days
                             or any(on_day(t,d) for d in self.days)])
        if self.current and self.current["done"] and not self.current.get("exam") and not self.panel.archive.isChecked():
            self.panel.highlight(None)
        else:
            self.panel.highlight(self.current if self.current and not self.current.get("exam") else None)

    def _selection_ui(self):
        self.action.setVisible(bool(self.days or self.current))
        self.action.setText("Edit" if self.current else "＋  Создать задачу")
        self.clear.setVisible(bool(self.days or self.current))
