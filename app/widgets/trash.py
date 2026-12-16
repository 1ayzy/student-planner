"""Общая зона удаления. Подтверждение всегда относится к исходной записи."""
from PyQt6.QtCore import QEvent, QSize, Qt, QTimer
from PyQt6.QtWidgets import QApplication, QPushButton, QListWidget, QToolTip
from app.utils import icons, theme
from app.widgets.task_actions import remove_task


class Trash(QPushButton):
    def __init__(self,store):
        super().__init__("  Корзина",objectName="trash")
        self.setFixedHeight(40)
        self.setIconSize(QSize(19,19))
        self.setToolTip("Перетащи сюда запись для удаления с подтверждением")
        self.clicked.connect(lambda: QToolTip.showText(
            self.mapToGlobal(self.rect().topLeft()),self.toolTip(),self))
        self.store = store
        self.sources = {}
        self.origin = None
        self.update_icon()

    def update_icon(self):
        self.setIcon(icons.icon("ph.trash",theme.colors["red"]))

    def contains_point(self,pos):
        return self.isVisible() and self.rect().contains(self.mapFromGlobal(pos))

    def hover_at(self,pos=None):
        over = pos is not None and self.contains_point(pos)
        if bool(self.property("over"))!=over:
            self.setProperty("over",over)
            self.style().unpolish(self)
            self.style().polish(self)
            self.update()

    def drop_task(self,t,pos):
        self.hover_at()
        if self.contains_point(pos):
            remove_task(self.window(),self.store,t)

    def watch(self,view,delete):
        self.sources[view.viewport()] = (view,delete)
        view.viewport().installEventFilter(self)

    def eventFilter(self,target,event):
        kind = event.type()
        if kind not in (QEvent.Type.MouseButtonPress,QEvent.Type.MouseMove,QEvent.Type.MouseButtonRelease):
            return False
        view,delete = self.sources[target]
        point = event.globalPosition().toPoint()
        if kind==QEvent.Type.MouseButtonPress:
            self.origin = None
            if event.button()==Qt.MouseButton.LeftButton:
                item = view.itemAt(event.pos())
                if item:
                    self.origin = (target,point,item.data(Qt.ItemDataRole.UserRole))
            return False
        if not self.origin or self.origin[0]!=target:
            return False
        _,start,uid = self.origin
        if kind==QEvent.Type.MouseMove:
            if (point-start).manhattanLength()>=QApplication.startDragDistance():
                self.hover_at(point)
                return True
            return False
        self.origin = None
        self.hover_at()
        if uid and self.contains_point(point):
            def confirm_current():
                if not view.isVisible():
                    return
                current = (view.currentItem() if isinstance(view,QListWidget)
                           else view.item(view.currentRow(),0) if view.currentRow()>=0 else None)
                if current and current.data(Qt.ItemDataRole.UserRole)==uid:
                    delete()
            QTimer.singleShot(0,confirm_current)
        return False
