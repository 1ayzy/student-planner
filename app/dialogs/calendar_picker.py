"""Общий выбор дат на сетке планера. Черновик редактора живёт до finished."""
from datetime import date
from PyQt6.QtCore import Qt, QEventLoop, QEvent
from PyQt6.QtWidgets import (QApplication,QDialog,QFrame,QVBoxLayout,QHBoxLayout,
                             QLabel,QPushButton,QListWidget,QListWidgetItem)
from app.utils.planning import as_date


def run_editor(dialog):
    # QDialog.exec завершился бы при hide() на время выбора дат.
    loop = QEventLoop(dialog)
    dialog.finished.connect(loop.quit)
    dialog.setModal(True)
    dialog.show()
    loop.exec()
    return dialog.result()


def day_summary(days):
    if not days:
        return "Выбрать даты"
    first,last = min(days),max(days)
    if len(days)==1:
        return f"{first:%d.%m.%Y}"
    if (last-first).days+1==len(days):
        return f"{first:%d.%m.%Y} — {last:%d.%m.%Y}"
    return f"{len(days)} дн.  ·  {first:%d.%m.%Y} … {last:%d.%m.%Y}"


class CalendarPicker(QDialog):
    def __init__(self,parent,store,mode,days=(),mark_id=None,title=None):
        from app.views.calendar_view import CalendarView
        super().__init__(parent)
        self.mode,self.days,self.mark_id = mode,set(days),mark_id
        main = parent
        while main.parentWidget() is not None:
            main = main.parentWidget()
        calendar = getattr(main,"calendar",None)
        self.count = calendar.count if calendar else 0
        self.initial = calendar.cursor_day if calendar else date.today()
        title = title or {"plan":"Дни работы","deadline":"Дедлайн","date":"Выбор даты"}[mode]
        self.setWindowTitle(title)
        self.resize(min(1260,max(900,main.width()-60)),max(590,main.height()-75))
        self.options = QFrame(objectName="agenda")
        self.options.setFixedWidth(265)
        side = QVBoxLayout(self.options)
        side.setContentsMargins(16,24,16,18)
        side.setSpacing(12)
        side.addWidget(QLabel(title,objectName="section"))
        self.info = QLabel(objectName="secondary")
        self.info.setWordWrap(True)
        side.addWidget(self.info)
        self.list = QListWidget(objectName="subjects")
        if mode=="deadline":
            side.addWidget(QLabel("МЕТКИ ДАТ",objectName="caption"))
            for mark in store.marks():
                when = as_date(mark.get("date"))
                if not when:
                    continue
                it = QListWidgetItem(f'{mark["name"]}   ·   {when:%d.%m.%Y}',self.list)
                it.setData(Qt.ItemDataRole.UserRole,(mark["id"],when))
                if mark["id"]==mark_id:
                    self.days={when}
                    self.list.setCurrentItem(it)
            self.list.itemClicked.connect(self._mark)
            side.addWidget(self.list,1)
            reset = QPushButton("В день окончания",objectName="segment")
            reset.clicked.connect(self._auto)
            side.addWidget(reset)
        else:
            side.addStretch()
        self.confirm = QPushButton("Применить",objectName="primary")
        self.confirm.setDefault(True)
        self.confirm.clicked.connect(self.accept)
        side.addWidget(self.confirm)
        cancel = QPushButton("Отмена")
        cancel.clicked.connect(self.reject)
        side.addWidget(cancel)
        self.view = CalendarView(store,picker=self,settings=getattr(main,"settings",None))
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.addWidget(self.view)
        for button in self.findChildren(QPushButton):
            button.setAutoDefault(False)
        self.view.grid.setFocus()

    def _auto(self):
        self.mark_id = None
        self.view.clear_selection()

    def _mark(self,it):
        self.mark_id,day = it.data(Qt.ItemDataRole.UserRole)
        self.view.days = {day}
        self.view.focus = self.view.cursor_day = day
        self.view.reload()

    def sync(self,days):
        self.days = set(days)
        if not self.mark_id:
            self.list.clearSelection()
        self.confirm.setEnabled(bool(days) or self.mode=="deadline")
        if self.mode=="deadline" and not days:
            label = "В день окончания задачи"
        elif not days:
            label = "Выбери дни на сетке" if self.mode=="plan" else "Выбери день на сетке"
        else:
            label = day_summary(days)
            if self.mark_id:
                label = "По метке  ·  "+label
            if len(days)>1:
                label += "\n\n"+", ".join(d.strftime("%d.%m.%Y") for d in sorted(days)[:18])
                if len(days)>18:
                    label += " …"
        self.info.setText(label)

    def eventFilter(self,obj,event):
        if event.type()==QEvent.Type.KeyPress and QApplication.activeModalWidget()==self:
            if self.view.handle_key(event):
                return True
            if event.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter):
                self.confirm.click()
                return True
        return False


def pick_dates(owner,store,mode,days=(),mark_id=None,title=None):
    editor = owner.window()
    hide = isinstance(editor,QDialog)
    if hide:
        editor.hide()
    app = QApplication.instance()
    dialog = None
    try:
        dialog = CalendarPicker(editor,store,mode,days,mark_id,title)
        app.installEventFilter(dialog)
        if dialog.exec():
            return dialog.days,dialog.mark_id
    finally:
        if dialog is not None:
            app.removeEventFilter(dialog)
            dialog.deleteLater()
        if hide:
            editor.show()
            editor.raise_()
            editor.activateWindow()


def pick_one(owner,store,current,title):
    result = pick_dates(owner,store,"date",[current] if current else [],title=title)
    return next(iter(result[0])) if result else None

