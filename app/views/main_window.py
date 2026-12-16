"""Оболочка планера и общая навигация."""
from PyQt6.QtCore import Qt, QSize, QEvent, QTimer
from app.utils.preferences import save_settings
from PyQt6.QtWidgets import QAbstractSpinBox, QComboBox, QTextEdit, QPlainTextEdit
from PyQt6.QtGui import QKeySequence
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QListWidget, QListWidgetItem, QPushButton,
    QStackedWidget, QLabel, QVBoxLayout, QLineEdit, QMessageBox,
    QApplication, QFrame, QTableWidget, QAbstractItemView, QSystemTrayIcon,
)
from app.config import APP_DISPLAY_NAME, APP_VERSION
from app.utils import icons, theme
from app.utils.theme import colors as c
from app.views.tasks_view import TasksView
from app.views.calendar_view import CalendarView
from app.views.exams_view import ExamsView
from app.views.marks_view import MarksView
from app.views.materials_view import MaterialsView
from app.dialogs.search import SearchDialog
from app.dialogs.tutorial import TutorialDialog
from app.views.settings_view import SettingsView
from app.dialogs.calendar_picker import pick_dates
from app.dialogs.task_dialog import edit_entry
from app.utils.planning import entries
from app.widgets.trash import Trash
from app.widgets.panel_page import PanelPage
from app.widgets.entries import EntryList
from app.widgets.task_filters import TaskFilter
from PyQt6.QtWidgets import QSizePolicy

NAV = [("calendar-blank","Календарь"), ("check-square","Задачи"),
       ("books","Предметы"),
       ("bookmark-simple","Метки дат"), ("link","Материалы"),
       ("gear","Настройки")]


class MainWindow(QMainWindow):
    def __init__(self, store, settings):
        super().__init__()
        self.store, self.settings = store, settings
        self.notifications = None
        self.setWindowTitle(APP_DISPLAY_NAME)
        self.resize(1380, 850)
        widget = QWidget(objectName="page")
        self.setCentralWidget(widget)
        root = QHBoxLayout(widget)
        root.setContentsMargins(0,0,0,0)
        root.setSpacing(0)
        rail = QFrame(objectName="rail")
        rail.setFixedWidth(212)
        root.addWidget(rail)
        nav = QVBoxLayout(rail)
        nav.setSpacing(3)
        nav.setContentsMargins(12,21,12,16)
        brand = QHBoxLayout()
        brand.setContentsMargins(6,0,0,0)
        self.logo = QLabel()
        brand.addWidget(self.logo)
        brand.addWidget(QLabel(APP_DISPLAY_NAME, objectName="brand"),1)
        nav.addLayout(brand)
        nav.addSpacing(15)
        self.search_edit = QLineEdit(placeholderText="Поиск по планеру")
        self.search_edit.returnPressed.connect(self._run_search)
        nav.addWidget(self.search_edit)
        nav.addSpacing(14)
        self.buttons = []
        for i, (_, name) in enumerate(NAV):
            b = QPushButton("  " + name, objectName="nav", checkable=True)
            b.setIconSize(QSize(19,19))
            b.clicked.connect(lambda _, index=i: self.navigate(index))
            self.buttons.append(b)
            if i < len(NAV)-1:
                nav.addWidget(b)
        nav.addSpacing(17)
        nav.addWidget(QLabel("  ПО ПРЕДМЕТУ", objectName="caption"))
        nav.addSpacing(5)
        self.subjects = QListWidget(objectName="subjects")
        self.subjects.setIconSize(QSize(13,13))
        self.subjects.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.subjects.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.subjects.itemClicked.connect(self._filter)
        self.subjects.setMinimumHeight(36)
        self.subjects.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Ignored)
        self.subjects.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        nav.addWidget(self.subjects,1)
        nav.addSpacing(8)
        self.trash = Trash(store)
        nav.addWidget(self.trash)
        nav.addWidget(self.buttons[-1])
        self.stack = QStackedWidget()
        root.addWidget(self.stack,1)
        self.calendar = CalendarView(store,settings=settings)
        self.tasks_view = TasksView(store,settings)
        self.settings_view = SettingsView(store,settings)
        self.pages = [self.calendar, self.tasks_view, ExamsView(store,settings),
                      MarksView(store), MaterialsView(store), self.settings_view]
        self.stack.addWidget(self.calendar)
        for i, page in enumerate(self.pages[1:], 1):
            if isinstance(page,PanelPage):
                page.heading.setText(NAV[i][1])
                wrapper = page
            else:
                wrapper = QWidget()
                layout = QVBoxLayout(wrapper)
                layout.setContentsMargins(4,19,4,0)
                heading = QLabel(NAV[i][1], objectName="heading")
                heading.setContentsMargins(16,0,0,0)
                heading.setFixedHeight(34)
                layout.addWidget(heading)
                layout.addWidget(page,1)
            for table in page.findChildren(QTableWidget):
                table.setShowGrid(False)
                table.verticalHeader().setDefaultSectionSize(44)
            for button in page.findChildren(QPushButton):
                if button.text().startswith("+"):
                    button.setObjectName("primary")
                elif button.text()=="Удалить":
                    button.setObjectName("danger")
            self.stack.addWidget(wrapper)
        self.calendar.filter_changed.connect(self._refresh_subjects)
        for rows in self.findChildren(EntryList):
            rows.dragging.connect(self.trash.hover_at)
            rows.dropped.connect(self.trash.drop_task)
        self.calendar.grid.dragging_task.connect(self.trash.hover_at)
        self.calendar.grid.dropped_task.connect(self.trash.drop_task)
        self.subject_page,self.marks,self.library = self.pages[2:5]
        self.trash.watch(self.subject_page.table,self.subject_page.delete_item)
        for page in (self.marks,self.library):
            self.trash.watch(page.list,page.delete_item)
        self.subject_page.selection_changed.connect(self._sync_sidebar)
        self.library.subj_filter.currentIndexChanged.connect(self._sync_sidebar)
        self.settings_view.theme_changed.connect(self._on_theme_changed)
        self.tutorial = None
        self.settings_view.tutorial_requested.connect(self.show_tutorial)
        self.save_timer = QTimer(self)
        self.save_timer.setSingleShot(True)
        self.save_timer.setInterval(350)
        self.save_timer.timeout.connect(self._save_preferences)
        for signal in (self.subject_page.kind.currentIndexChanged,self.subject_page.status.currentIndexChanged,
                       self.calendar.period_changed,self.calendar.panel.split.splitterMoved,
                       self.pages[2].panel.split.splitterMoved,self.tasks_view.split.splitterMoved,
                       self.tasks_view.sort.currentIndexChanged,
                       *(button.changed for button in self.findChildren(TaskFilter))):
            signal.connect(self._preferences_changed)
        store.changed.connect(self._changed)
        self._menu()
        self._refresh_subjects()
        self.navigate(0)
        self.pages[2].add_requested.connect(self.pick_task_days)
        self.tasks_view.create_requested.connect(self.pick_task_days)
        QApplication.instance().installEventFilter(self)
        self.setFocus()
        self.search_icon = self.search_edit.addAction(
            icons.icon("ph.magnifying-glass", c["muted"]), QLineEdit.ActionPosition.LeadingPosition)

    def showEvent(self, event):
        super().showEvent(event)
        if not self.settings.get("tutorial_seen"):
            QTimer.singleShot(0, self._first_tutorial)

    def _first_tutorial(self):
        if self.isVisible() and not self.settings.get("tutorial_seen"):
            self.show_tutorial()

    def show_tutorial(self):
        if self.tutorial is None:
            self.tutorial = TutorialDialog(self)
            self.tutorial.finished.connect(self._tutorial_finished)
            self.tutorial.open()
        else:
            self.tutorial.raise_()
            self.tutorial.activateWindow()

    def _tutorial_finished(self, result):
        self.tutorial.deleteLater()
        self.tutorial = None
        if not self.settings.get("tutorial_seen"):
            self.settings["tutorial_seen"] = True
            self._save_preferences()

    def eventFilter(self, target, event):
        if event.type()!=QEvent.Type.KeyPress or not isinstance(target,QWidget) or target.window()!=self:
            return False
        if QApplication.activeModalWidget() or QApplication.activePopupWidget():
            return False
        if isinstance(QApplication.focusWidget() or target,(QLineEdit,QAbstractSpinBox,QTextEdit,QPlainTextEdit)):
            if event.key()==Qt.Key.Key_Escape:
                self.setFocus()
                return True
            return False
        mods = event.modifiers()
        shift = Qt.KeyboardModifier.ShiftModifier
        if (mods & ~shift) in (Qt.KeyboardModifier.ControlModifier,Qt.KeyboardModifier.MetaModifier):
            if event.key() in (Qt.Key.Key_Z,ord("Я")) or event.text().lower() in ("z","я"):
                self.history(bool(mods & shift))
                return True
        index = self.stack.currentIndex()
        if index==0 and self.calendar.handle_key(event):
            return True
        key = event.key()
        if event.modifiers() & ~Qt.KeyboardModifier.KeypadModifier:
            return False
        if isinstance(target,QPushButton) and key in (
                Qt.Key.Key_Left,Qt.Key.Key_Right,Qt.Key.Key_Up,Qt.Key.Key_Down):
            return True
        if key==Qt.Key.Key_Escape and index==0:
            self.calendar.clear_selection()
            return True
        return False

    def pick_task_days(self,sid=None):
        choice = pick_dates(self,self.store,"plan",title="Дни новой задачи")
        if not choice or not choice[0]:
            return
        uid = edit_entry(self,self.store,days=choice[0],subject_id=sid)
        if uid:
            task = next(t for t in entries(self.store) if t["id"]==uid)
            if self.stack.currentIndex()==1:
                view = self.tasks_view
                if view.subject!=task.get("subject_id") and view.subject:
                    view.subject = None
                    view.reload()
                    self._sync_sidebar()
                if not view.filters.accepts(task):
                    view.filters.reset()
                view.reveal(task)
            elif self.stack.currentIndex()==2 and task.get("subject_id"):
                if not self.subject_page.filters.accepts(task):
                    self.subject_page.filters.reset()
                self.subject_page.reveal(task["subject_id"])
                self.subject_page.panel.highlight(task,True)

    def plan_for_subject(self,sid):
        self.navigate(0)
        self.calendar.set_subject(sid)
        self.calendar.grid.setFocus()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "library"):
            width = max(265,min(326,self.width()//5+20))
            for page in (self.calendar,self.subject_page,self.marks,self.library):
                page.panel.setFixedWidth(width)

    def history(self,redo=False):
        try:
            if not (self.store.redo() if redo else self.store.undo()):
                QApplication.beep()
        except (OSError,ValueError) as error:
            QMessageBox.warning(self,"История изменений",str(error))

    def _menu(self):
        for title, items in [
            ("Файл", [("Сохранить","Ctrl+S",self.store.save_now),("Выход","Ctrl+Q",QApplication.quit)]),
            ("Правка", [("Отменить    Ctrl+Z","",self.history),("Вернуть    Ctrl+Shift+Z","",lambda:self.history(True)),
                         ("Новая задача","Ctrl+N",self._new_task),("Поиск","Ctrl+F",self.search_edit.setFocus)]),
            ("Справка", [("Обучение","",self.show_tutorial),("О программе","",self._about)])]:
            menu = self.menuBar().addMenu(title)
            for name, shortcut, callback in items:
                action = menu.addAction(name)
                action.setShortcut(QKeySequence(shortcut))
                action.triggered.connect(lambda _, fn=callback: fn())

    def _changed(self, entity):
        if entity in ("subjects", "*"):
            self._refresh_subjects()

    def _filter(self, item):
        index = self.stack.currentIndex()
        page = self.pages[index]
        sid = item.data(Qt.ItemDataRole.UserRole)
        if index==0:
            self.calendar.set_subject(sid)
        elif index==1:
            page.subject = sid
            page.reload()
        elif index==2:
            page.reveal(sid)
        elif index==4:
            page.subj_filter.setCurrentIndex(max(0,page.subj_filter.findData(sid)))

    def _sync_sidebar(self,*_):
        index = self.stack.currentIndex()
        page = self.pages[index]
        sid = (page.subject if index in (0,1) else page.sid if index==2
               else page.subj_filter.currentData() if index==4 else None)
        for i in range(self.subjects.count()):
            if self.subjects.item(i).data(Qt.ItemDataRole.UserRole)==sid:
                self.subjects.setCurrentRow(i)
                return
        self.subjects.setCurrentRow(-1)

    def _refresh_subjects(self, *_):
        self.subjects.clear()
        index = self.stack.currentIndex()
        self.subjects.setEnabled(index not in (3,5))
        palette = theme.subject_colors(self.store)
        rows = list(self.store.subjects())
        if index!=2:
            rows.insert(0,{"id":None,"name":"Все предметы"})
        for s in rows:
            if index==0 and s.get("passed"):
                continue
            item = QListWidgetItem(icons.dot(palette.get(s["id"],c["muted"])), " " + s["name"], self.subjects)
            item.setData(Qt.ItemDataRole.UserRole, s["id"])
            item.setToolTip(s["name"])
        self._sync_sidebar()

    def navigate(self, index):
        self.stack.setCurrentIndex(index)
        self._refresh_subjects()
        self.setFocus()
        if index == 1:
            self.tasks_view.reload()
        for i, b in enumerate(self.buttons):
            b.setChecked(i==index)
            b.setIcon(icons.icon("ph."+NAV[i][0], c["active" if i==index else "muted"]))
        self.logo.setPixmap(icons.icon("ph.stack",c["active"]).pixmap(29,29))

    def _new_task(self):
        if self.stack.currentIndex()!=0:
            self.pick_task_days(self.subject_page.sid if self.stack.currentIndex()==2 else self.tasks_view.subject if self.stack.currentIndex()==1 else None)
        elif self.calendar.days:
            self.calendar.new_task()
        else:
            self.pick_task_days(self.calendar.subject)

    def _run_search(self):
        query = self.search_edit.text().strip()
        if not query:
            return
        dialog = SearchDialog(self,query)
        try:
            if not dialog.exec():
                return
            key,uid = dialog.result_key
            self.search_edit.setText(dialog.query.text())
        finally:
            dialog.deleteLater()
        if key=="task":
            t = next(t for t in entries(self.store) if t["id"]==uid)
            if t["closed"]:
                self.navigate(2)
                if not self.subject_page.filters.accepts(t):
                    self.subject_page.filters.reset()
                self.subject_page.reveal(t["subject_id"])
                self.subject_page.panel.highlight(t,True)
            elif not t["day"] or not self.calendar.filters.accepts(t):
                edit_entry(self,self.store,t)
            else:
                self.plan_for_subject(None)
                self.calendar.pick_from_panel(t)
        elif key=="subject":
            self.navigate(2)
            self.subject_page.reveal(uid)
        else:
            index = 3 if key=="mark" else 4
            self.navigate(index)
            self.pages[index].reveal(uid)

    def attach_notifications(self, service):
        self.notifications = service
        service.notify.connect(self._show_notification)

    def _show_notification(self, title, message):
        tray = getattr(QApplication.instance(), "_tray_service", None)
        if tray:
            tray.notify(title,message)
        else:
            QMessageBox.information(self,title,message)

    def _on_theme_changed(self, name):
        theme.apply_theme(QApplication.instance(), name, self.settings.get("accent", theme.ACCENTS[0]))
        self.trash.update_icon()
        for filters in self.findChildren(TaskFilter):
            filters.update_label()
        self.search_icon.setIcon(icons.icon("ph.magnifying-glass", c["muted"]))
        self.pages[2].reload()
        self.tasks_view.reload()
        self.marks.reload()
        self.library.reload()
        self.navigate(self.stack.currentIndex())
        self._refresh_subjects()
        self.calendar.reload()

    def _about(self):
        QMessageBox.about(self,"О программе", f"{APP_DISPLAY_NAME} v{APP_VERSION}\nДанные хранятся локально.")

    def _preferences_changed(self,*_):
        self.save_timer.start()

    def _save_preferences(self):
        try:
            save_settings(self.settings)
        except OSError as error:
            self.statusBar().showMessage(f"Не удалось сохранить настройки · {error}",5000)

    def closeEvent(self, event):
        if self.save_timer.isActive():
            self.save_timer.stop()
            self._save_preferences()
        self.store.save_now()
        if self.settings.get("minimize_to_tray") and self.notifications and QSystemTrayIcon.isSystemTrayAvailable():
            event.ignore()
            self.hide()
            return
        super().closeEvent(event)

