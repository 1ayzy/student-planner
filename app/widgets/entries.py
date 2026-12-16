"""Строки задач в боковой панели и в полном списке."""
from PyQt6.QtCore import Qt, QRect, QSize, QPointF, QRectF, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QListWidget, QListWidgetItem, QStyledItemDelegate, QStyle, QAbstractItemView
from app.utils.planning import details, short_date
from app.utils.theme import colors as c, subject_colors, priority_ink

ROLE = Qt.ItemDataRole.UserRole
LEFT = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
CENTER = Qt.AlignmentFlag.AlignCenter


def text(p, rect, value, color, size=13, bold=False, align=LEFT, strike=False):
    f = QFont()
    f.setPixelSize(size)
    f.setWeight(QFont.Weight.DemiBold if bold else QFont.Weight.Normal)
    f.setStrikeOut(strike)
    p.setFont(f)
    p.setPen(QColor(color))
    label = value if value in ("🔥","★","☆") else p.fontMetrics().elidedText(value, Qt.TextElideMode.ElideRight, rect.width())
    p.drawText(rect, align, label)


def symbols(p,t,check,star):
    """Рисуем отметки внутри тех же рамок, которые принимают клики."""
    size = min(16,check.width()-6,check.height()-6)
    r = QRectF(0,0,size,size)
    r.moveCenter(QRectF(check).center())
    p.setBrush(QColor(c["accent"]) if t["done"] else Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(c["active"]),1.5))
    p.drawRoundedRect(r,3.5,3.5)
    if t["done"]:
        p.setPen(QPen(QColor(c["on"]),1.8))
        p.drawPolyline([QPointF(r.x()+a*size,r.y()+b*size)
                        for a,b in ((.19,.51),(.41,.74),(.83,.27))])
    icon = "🔥" if t["hot"] else "★" if t["important"] else "☆"
    text(p,star,icon,"#f6b451" if t["important"] else c["active"],
         min(18,star.width()-3) if not t["hot"] else min(15,star.width()-5),False,CENTER)


def toggle(store,t,action):
    if action=="check":
        store.change_entry(t,status="todo" if t["done"] else "done")
    elif not t["hot"]:
        store.change_entry(t,important=not t["important"])


class RowDelegate(QStyledItemDelegate):
    def paint(self, p, option, index):
        view = self.parent()
        t = index.data(ROLE)
        r = option.rect
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not t:
            label = index.data()
            color = c["red"] if label.startswith("Просрочено") else c["muted"]
            area = r.adjusted(5 if view.compact else 8,2,-6,0)
            text(p,area,label,color,11 if view.compact else 12,True)
            start = area.x()+p.fontMetrics().horizontalAdvance(label)+10
            if start<area.right():
                p.setPen(QPen(QColor(c["line"]),1))
                p.drawLine(start,area.center().y(),area.right(),area.center().y())
            p.restore()
            return
        selected = view.chosen == t["id"]
        if selected or option.state & QStyle.StateFlag.State_MouseOver:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(c["tint" if selected else "hover"]))
            p.drawRoundedRect(r.adjusted(0, 1, -2, -1), 9, 9)
        x, y, w = r.x(), r.y(), r.width()
        subject = view.palette_by_id.get(t.get("subject_id"), c["muted"])
        symbols(p,t,QRect(x+3,y+5,23,26),QRect(x+26,y+5,23,26))
        title = " ".join(t["title"].split())
        limit = w-60 if view.compact else w-290
        text(p, QRect(x+53, y+5, limit, 27), title, c["dim"] if t["done"] else c["fg"],
             13 if view.compact else 15, True, strike=t["done"])
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(subject))
        p.drawEllipse(x+54, y+38, 7, 7)
        day = t["first"]
        stamp = short_date(day) if day else "Без даты"
        meta = t["subject"]
        if view.compact:
            width = 77 if day else 0
            text(p, QRect(x+67, y+30, w-72-width, 22), meta, c["muted"], 12)
            if day:
                text(p, QRect(x+w-85, y+30, 78, 22), stamp, c["red"] if t["late"] else c["muted"],
                     11, False, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        else:
            if t["status"] == "in_progress":
                meta += "  ·  В процессе"
            mark = view.store.mark_by_id(t.get("mark_id"))
            if mark:
                meta += "  ·  " + mark["name"]
            text(p, QRect(x+67, y+30, limit-15, 22), meta, c["muted"], 12)
            dates = []
            if t.get("planned_date"):
                dates.append("План  " + short_date(t["day"]))
            if t["due"]:
                dates.append("Дедлайн  " + short_date(t["due"]))
            for i, line in enumerate(dates or [stamp]):
                text(p, QRect(x+w-215, y+18+(i*19 if len(dates)>1 else 0)-(9 if len(dates)>1 else 0),
                              145, 22), line, c["red"] if t["late"] else c["muted"], 12)
            text(p, QRect(x+w-88, y+31, 63, 26), f'{t["priority"]}/10', priority_ink(t["priority"]), 13, True, CENTER)
        p.restore()


class EntryList(QListWidget):
    edit_requested = pyqtSignal(dict)
    picked = pyqtSignal(dict)
    menu_requested = pyqtSignal(dict,object)
    dragging = pyqtSignal(object)
    dropped = pyqtSignal(dict, object)

    def __init__(self, store, compact=False):
        super().__init__()
        self.setObjectName("rows")
        self.store = store
        self.compact = compact
        self.chosen = None
        self.drag_origin = None
        self.drag_entry = None
        self.setItemDelegate(RowDelegate(self))
        self.setMouseTracking(True)
        self.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._menu)

    def _menu(self, pos):
        item = self.itemAt(pos)
        if item and item.data(ROLE):
            self.menu_requested.emit(item.data(ROLE),self.viewport().mapToGlobal(pos))

    def highlight(self, uid, reveal=False):
        self.chosen = uid
        if reveal:
            for i in range(self.count()):
                it = self.item(i)
                if (it.data(ROLE) or {}).get("id")==uid:
                    self.scrollToItem(it)
                    break
        self.viewport().update()

    def populate(self, groups):
        old = self.verticalScrollBar().value()
        self.clear()
        self.palette_by_id = subject_colors(self.store)
        for label, rows in groups.items():
            if label:
                head = QListWidgetItem(f"{label}  ·  {len(rows)}", self)
                head.setFlags(Qt.ItemFlag.NoItemFlags)
                head.setSizeHint(QSize(0, 23 if self.compact else 30))
            for t in rows:
                item = QListWidgetItem(t["title"], self)
                item.setData(ROLE, t)
                item.setToolTip(details(t))
                item.setSizeHint(QSize(0, 59 if self.compact else 64))
        self.verticalScrollBar().setValue(old)

    def mousePressEvent(self, event):
        self.drag_origin = None
        self.drag_entry = None
        if event.button() == Qt.MouseButton.LeftButton and event.pos().x() >= 50:
            self.drag_origin = event.pos()
        self.origin_item = self.itemAt(event.pos())
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.drag_origin is not None and (event.pos()-self.drag_origin).manhattanLength() >= 10:
            item = self.itemAt(self.drag_origin)
            if item and item.data(ROLE):
                self.drag_entry = item.data(ROLE)
        if self.drag_entry:
            self.viewport().setCursor(Qt.CursorShape.ClosedHandCursor)
            self.dragging.emit(event.globalPosition().toPoint())
            return
        super().mouseMoveEvent(event)

    def mouseDoubleClickEvent(self,event):
        item = self.itemAt(event.pos())
        self.origin_item = self.drag_origin = self.drag_entry = None
        if event.button()==Qt.MouseButton.LeftButton and item and event.pos().x()>=50:
            if t:=item.data(ROLE):
                self.edit_requested.emit(t)
        event.accept()

    def mouseReleaseEvent(self, event):
        self.drag_origin = None
        if self.drag_entry:
            entry, self.drag_entry = self.drag_entry, None
            self.viewport().unsetCursor()
            self.dropped.emit(entry, event.globalPosition().toPoint())
            return
        item = self.itemAt(event.pos())
        if event.button() == Qt.MouseButton.LeftButton and item and item == getattr(self,"origin_item",None):
            if (t := item.data(ROLE)):
                if event.pos().x()<50 and event.pos().y()-self.visualItemRect(item).y()<35:
                    toggle(self.store,t,"check" if event.pos().x()<26 else "star")
                else:
                    self.highlight(t["id"])
                    self.picked.emit(t)
                return
        super().mouseReleaseEvent(event)
