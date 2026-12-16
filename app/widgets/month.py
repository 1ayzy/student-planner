"""Равномерная сетка. Полоса занимает одну дорожку на всём отрезке недели."""
from calendar import Calendar
from time import monotonic
from datetime import date,datetime,timedelta
from PyQt6.QtCore import QRect, QRectF, QPointF, Qt, pyqtSignal
from PyQt6.QtGui import QPolygonF, QPainter, QPainterPath, QColor, QPen, QFont, QFontMetrics
from PyQt6.QtWidgets import QApplication, QWidget
from app.utils.planning import details, on_day, date_range, ORANGE, resize_days
from app.utils.theme import colors as c, mix, ink
from app.utils.palette import contrast,card_colors
from app.widgets.entries import text, CENTER, symbols, toggle


WEEKDAYS = ("Пн","Вт","Ср","Чт","Пт","Сб","Вс")


def title_lines(title, width, measure):
    """Переносим только целые слова. Многоточие при отрисовке добавит text()."""
    if measure(title) <= width:
        return title, ""
    split = 0
    space = title.find(" ")
    while space > 0 and measure(title[:space]) <= width:
        split = space
        space = title.find(" ", space+1)
    if not split:
        return title, ""
    return title[:split], title[split+1:]


def lanes(week, tasks):
    occupied = []
    for t in tasks:
        first = None
        for col in range(8):
            if col < 7 and on_day(t,week[col]):
                if first is None:
                    first = col
            elif first is not None:
                mask = ((1 << (col-first))-1) << first
                lane = next((i for i,m in enumerate(occupied) if not m & mask),len(occupied))
                if lane == len(occupied):
                    occupied.append(0)
                occupied[lane] |= mask
                yield first, col-1, lane, t
                first = None


def calendar_weeks(focus,count):
    if not count:
        return Calendar().monthdatescalendar(focus.year,focus.month)
    monday = focus-timedelta(days=focus.weekday())
    return [[monday+timedelta(days=7*i+j) for j in range(7)] for i in range(count)]


def elapsed_days(monday,now):
    """Положение границы времени в неделе, от 0 до 7 суток."""
    days = (now.date()-monday).days
    return max(0,min(7,days+(now.hour*60+now.minute)/1440))


def week_ranges(week,days):
    """Отрезки в строке, с флагами настоящего начала и конца."""
    col = 0
    while col<len(week):
        if week[col] not in days:
            col += 1
            continue
        start = col
        while col+1<len(week) and week[col+1] in days:
            col += 1
        yield start,col,week[start]-timedelta(days=1) not in days,week[col]+timedelta(days=1) not in days
        col += 1


def outline(rect,first,last):
    x,y,r,b = rect.left(),rect.top(),rect.right(),rect.bottom()
    path = QPainterPath()
    path.moveTo(x+8 if first else x,y)
    path.lineTo(r-8 if last else r,y)
    if last:
        path.quadTo(r,y,r,y+8)
        path.lineTo(r,b-8)
        path.quadTo(r,b,r-8,b)
    else:
        path.lineTo(r,b)
    path.lineTo(x+8 if first else x,b)
    if first:
        path.quadTo(x,b,x,b-8)
        path.lineTo(x,y+8)
        path.quadTo(x,y,x+8,y)
    path.closeSubpath()
    return path


class MonthGrid(QWidget):
    edit_requested = pyqtSignal(dict)
    expand = pyqtSignal(object)
    step_requested = pyqtSignal(int)
    select = pyqtSignal(object,object)
    range_selected = pyqtSignal(object,object,object)
    pick = pyqtSignal(dict,object)
    dragging_task = pyqtSignal(object)
    dropped_task = pyqtSignal(dict,object)
    context = pyqtSignal(dict,object)
    create = pyqtSignal()

    def __init__(self,store):
        super().__init__()
        self.store = store
        self.setMouseTracking(True)
        self.setMinimumSize(525,420)
        self.cells = []
        self.hits = []
        self.hover = self.pressed = None
        self.dragging = False
        self.weeks = []
        self.picking = False
        self.cursor_day = date.today()
        self.resizing = None
        self.preview = None
        self.single = False
        self._wheel_delta = 0
        self._wheel_time = 0
        self._wheel_pixels = False
        self._gesture_handled = False
        self.anchor = None

    def display(self,focus,weekly,tasks,palette,days,current):
        self.focus,self.weekly,self.days = focus,weekly,days
        self.current = current
        self.tasks,self.subjects = tasks,palette
        self.weeks = calendar_weeks(focus,weekly)
        self.update()

    def wheelEvent(self,event):
        phase = event.phase()
        now = monotonic()
        gesture = phase!=Qt.ScrollPhase.NoScrollPhase
        pixels = not event.pixelDelta().isNull() and (gesture or abs(event.angleDelta().y())<120)
        delta = event.pixelDelta() if pixels else event.angleDelta()
        event.accept()
        if phase in (Qt.ScrollPhase.ScrollBegin,Qt.ScrollPhase.ScrollEnd) or now-self._wheel_time>.3:
            self._wheel_delta = 0
            self._gesture_handled = False
        self._wheel_time = now
        if phase in (Qt.ScrollPhase.ScrollEnd,Qt.ScrollPhase.ScrollMomentum) or self.pressed:
            return
        if not delta.y() or abs(delta.x())>abs(delta.y()):
            return
        # Один жест трекпада — один шаг. У обычного колеса шаг равен 120 единицам.
        if gesture and self._gesture_handled:
            return
        if self._wheel_pixels!=pixels or self._wheel_delta*delta.y()<0:
            self._wheel_delta = 0
        self._wheel_pixels = pixels
        self._wheel_delta += delta.y()
        threshold = 48 if pixels else 120
        if abs(self._wheel_delta)>=threshold:
            direction = 1 if self._wheel_delta>0 else -1
            self._gesture_handled = gesture
            self._wheel_delta = 0 if gesture else direction*(abs(self._wheel_delta)%threshold)
            self.hover = None
            self.step_requested.emit(direction)

    def paintEvent(self,event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.cells.clear()
        self.hits.clear()
        width,height = (self.width()-2)//7,(self.height()-35)//len(self.weeks)
        ox = (self.width()-width*7)//2
        p.setPen(QPen(QColor(c["line"]),1))
        p.setBrush(QColor(c["bg"]))
        p.drawRoundedRect(QRect(ox,1,width*7,33+height*len(self.weeks)),11,11)
        for col,label in enumerate(WEEKDAYS):
            text(p,QRect(ox+width*col,1,width,32),label,c["muted"],12,True,CENTER)
        selection = self.preview if self.preview is not None else self.days
        if self.resizing and self.hover:
            edge,t = self.resizing
            fields = resize_days(t,edge,self.hover)
            selection = ({date.fromisoformat(d) for d in fields["selected_days"]} if fields["selected_days"]
                         else date_range(max(date.fromisoformat(fields["planned_date"]),self.weeks[0][0]),
                                         min(date.fromisoformat(fields["end_date"]),self.weeks[-1][-1])))
        now = datetime.now()
        paths = []
        marker = None
        for row,week in enumerate(self.weeks):
            y = 34+height*row
            cutoff = ox + width*elapsed_days(week[0],now)
            current_week = week[0]<=now.date()<=week[-1]
            for a,b,first,last in week_ranges(week,selection):
                block = QRect(ox+a*width,y,(b-a+1)*width,height).adjusted(2,2,-2,-2)
                path = outline(block,first,last)
                paths.append(path)
                p.fillPath(path,QColor(c["selected_day"]))
            for col,day in enumerate(week):
                cell = QRect(ox+col*width,y,width,height)
                self.cells.append((cell,day))
                self._day(p,cell,day,col,selection,now.date())
            spans = list(lanes(week,self.tasks))
            tracks = 1+max((s[2] for s in spans),default=0)
            step = min(72 if self.weekly else 49, max(20,(height-32)//tracks))
            capacity = max(1,(height-32)//step)
            hidden = [0]*7
            for a,b,lane,t in spans:
                if lane>=capacity:
                    for col in range(a,b+1):
                        hidden[col]+=1
                    continue
                rect = QRect(ox+a*width+3,y+30+lane*step,(b-a+1)*width-6,step-(2 if step<26 else 4))
                self._card(p,rect,t,cutoff)
            if current_week:
                col = now.weekday()
                marker = (QRect(ox+col*width,y,width,height),cutoff,now,hidden[col])
            for col,n in enumerate(hidden):
                if n:
                    r = QRect(ox+(col+1)*width-45,y+3,42,24)
                    text(p,r,f"+{n}",c["active"],12,True,CENTER)
                    self.hits.append((r,"expand",week[col]))
        p.save()
        p.setBrush(Qt.BrushStyle.NoBrush)
        for path in paths:
            # Подложка остаётся за задачами. Над ними проходят только границы диапазона.
            p.setPen(QPen(QColor(c["bg"]),4))
            p.drawPath(path)
            p.setPen(QPen(QColor(c["active"]),2))
            p.drawPath(path)
        p.restore()
        for cell,day in self.cells:
            self._overlay(p,cell,day,selection)
        if marker:
            self._time_marker(p,*marker)
        p.end()

    def _time_marker(self,p,cell,x,now,overflow):
        left,y,w,h = cell.getRect()
        p.save()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(c["accent"]))
        # В тесных ячейках оставляем место для кнопки «+N» и выводим время в шапке.
        if overflow and w<121:
            start = left+(w-68)//2
            p.fillRect(QRect(start,4,68,26),QColor(c["bg"]))
            text(p,QRect(start,4,21,26),WEEKDAYS[now.weekday()],c["muted"],12,True,CENTER)
            label = QRect(start+24,6,44,22)
            p.setPen(Qt.PenStyle.NoPen)
        else:
            label = QRect(left+32,y+4,min(w-34,48),20)
        p.drawRoundedRect(label,7,7)
        text(p,label,now.strftime("%H:%M"),c["on"],12,True,CENTER)
        # Последний слой во всей сетке, включая выделение и содержимое задач.
        p.setPen(QPen(QColor(c["accent"]),1.65))
        p.drawLine(QPointF(x,y+31),QPointF(x,y+h-7))
        p.setPen(QPen(QColor(c["bg"]),1))
        head = max(9,min(self.width()-9,x))
        p.drawPolygon(QPolygonF([QPointF(head-8,y+25),QPointF(head+8,y+25),
                                 QPointF(x,y+36)]))
        p.drawEllipse(QPointF(x,y+h-7),3,3)
        p.restore()

    def _overlay(self,p,cell,day,selection):
        due = self.current and self.current["due"]==day
        rect = cell.adjusted(2,2,-2,-2)
        p.save()
        if due:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(c["red"]),2))
            p.drawRoundedRect(rect,7,7)
        if day in selection:
            color = QColor(c["red" if due else "active"])
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(color)
            number = QRect(cell.x()+5,cell.y()+3,24,24)
            p.drawEllipse(number)
            text(p,number,str(day.day),c["bg"],13,True,CENTER)
        elif day==self.cursor_day and not due and not self.resizing and self.preview is None:
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(c["active"]),1.4))
            p.drawRoundedRect(rect,7,7)
        p.restore()

    def _day(self,p,cell,day,col,selection,today):
        x,y,w,h = cell.getRect()
        now = day==today
        muted = not self.weekly and day.month!=self.focus.month
        selected = day in selection
        due = self.current and self.current["due"]==day
        if due or (not selected and (now or day==self.hover or col>4)):
            bg = (mix(c["bg"],c["accent"],.08) if now else
                  c["hover"] if day==self.hover else mix(c["bg"],c["side"],.48))
            p.setPen(QPen(QColor(c["red"]),2) if due else Qt.PenStyle.NoPen)
            p.setBrush(QColor(mix(c["bg"],c["red"],.19) if due else bg))
            p.drawRoundedRect(cell.adjusted(2,2,-2,-2),7,7)
        p.setPen(QPen(QColor(c["line"]),1))
        if not selected:
            p.drawLine(x,y,x+w,y)
        if col and not (selected and day-timedelta(days=1) in selection):
            p.drawLine(x,y,x,y+h)
        number = QRect(x+5,y+3,24,24)
        if now or due:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(c["red" if due else "accent"]))
            p.drawEllipse(number)
        text(p,number,str(day.day),c["bg"] if due else c["on"] if now else c["dim"] if muted else c["fg"],13,True,CENTER)

    def _card(self,p,rect,t,cutoff):
        x,y,w,h = rect.getRect()
        exam = t.get("exam")
        color = ORANGE if exam else self.subjects.get(t.get("subject_id"),c["muted"])
        chosen = self.current and self.current["id"]==t["id"]
        active = t["status"]=="in_progress"
        fill,line = card_colors(color,None if exam else c["accent"],c["dark"],active or exam,t["done"])
        edge = c["red"] if t["late"] else c["active"] if chosen else ORANGE if exam else line
        p.setPen(QPen(QColor(edge),1.6 if chosen or t["late"] or exam else 1))
        color_text = c["fg"] if contrast(c["fg"],fill)>=4.5 else ink(fill)
        p.setBrush(QColor(fill))
        p.drawRoundedRect(rect,6,6)
        # Приглушаем прошедшую часть заливки, сохраняя контраст текста и кнопок.
        if cutoff>x:
            p.save()
            p.setClipRect(QRectF(x,y,min(w,cutoff-x),h),Qt.ClipOperation.IntersectClip)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(0,0,0,144) if c["dark"] else QColor(255,255,255,155))
            p.drawRoundedRect(rect,6,6)
            p.restore()
        marker = mix(fill,color,.65) if t["done"] else color
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(marker))
        p.drawRoundedRect(QRect(x+2,y+3,3,h-6),1.5,1.5)
        # Подбираем размер элементов по ширине дня и числу дорожек.
        unit = max(17,min(23,(self.width()//7)//5,h))
        font_size = min(14,max(11,10+w//55),max(11,(h-1)//2))
        left = x+6
        if not exam:
            for edge,point,day in (("left",rect.topLeft(),t["day"]),("right",rect.topRight(),t["end"])):
                if self._day_at(point)!=day:
                    continue
                handle = QRect(x if edge=="left" else rect.right()-5,y,6,h)
                self.hits.append((handle,edge,t))
                if chosen or self.hover==day:
                    mid = handle.center()
                    p.setPen(QPen(QColor(color_text),2,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
                    p.drawLine(mid.x(),mid.y()-5,mid.x(),mid.y()+5)
            check = QRect(x+5,y,unit,min(25,h))
            star = check.translated(unit,0)
            symbols(p,t,check,star)
            left = star.right()+3
            self.hits.extend(((check,"check",t),(star,"star",t)))
        if active:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(color))
            p.drawRoundedRect(rect.adjusted(4,h-3,-4,-1),1,1)
        title = t["title"]
        if exam and h<39:
            title += " · "+t["subject"]
        title = " ".join(title.split())
        available = x+w-left-6
        if h>=57:
            font = QFont()
            font.setPixelSize(font_size)
            font.setWeight(QFont.Weight.DemiBold)
            metrics = QFontMetrics(font,p.device())
            title,second = title_lines(title,available,metrics.horizontalAdvance)
            if second:
                text(p,QRect(x+9,y+20,w-15,18),second,color_text,font_size,True,strike=t["done"])
        text(p,QRect(left,y,available,min(25,h)),title,color_text,font_size,True,strike=t["done"])
        if h>=39:
            subtitle = mix(color,color_text,.42)
            if contrast(subtitle,fill)<4.5:
                subtitle = color_text
            text(p,QRect(x+8,y+h-20,w-14,16),t["subject"],subtitle,11)
        self.hits.append((rect,"pick",t))

    def _day_at(self,pos):
        return next((d for r,d in self.cells if r.contains(pos)),None)

    def _target(self,pos):
        if self.picking:
            return "day",self._day_at(pos)
        for rect,action,data in self.hits:
            if rect.contains(pos):
                return action,data
        return "day",self._day_at(pos)

    def schedule_drop(self,t,pos):
        if self._day_at(self.mapFromGlobal(pos)) and t["status"]=="in_progress":
            self.store.change_entry(t,status="todo")
        self.update()

    def _range(self,end):
        start = self._day_at(self.start)
        mods = self.press_modifiers
        if self.single:
            return end,{end}
        if mods & Qt.KeyboardModifier.ShiftModifier and self.anchor:
            start = self.anchor
        days = date_range(start,end)
        if mods & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.MetaModifier):
            days |= self.days
        return start,days

    def mouseMoveEvent(self,event):
        self.hover = self._day_at(event.pos())
        if self.pressed and self.pressed[0] in ("left","right"):
            self.resizing = self.pressed
            self.setCursor(Qt.CursorShape.SizeHorCursor)
            self.update()
            return
        if self.pressed and self._day_at(self.start):
            self.dragging = self.dragging or (event.pos()-self.start).manhattanLength()>=QApplication.startDragDistance()
            if self.dragging:
                action,data = self.pressed
                if action=="pick" and not data.get("exam"):
                    self.dragging_task.emit(event.globalPosition().toPoint())
                self.preview = self._range(self.hover)[1] if self.hover else None
                self.setCursor(Qt.CursorShape.CrossCursor)
                self.setToolTip("")
                self.update()
                return
        action,data = self._target(event.pos())
        if action in ("left","right") and not self.dragging:
            self.setCursor(Qt.CursorShape.SizeHorCursor)
            self.setToolTip("Потяни, чтобы изменить начало" if action=="left" else "Потяни, чтобы изменить конец")
            self.update()
            return
        tip = ""
        if action=="expand":
            tip="Показать неделю целиком"
        elif action=="pick":
            tip=details(data)
        elif action=="star":
            tip="Просрочено" if data["late"] else "До дедлайна не больше двух дней" if data["hot"] else "Изменить важность"
        elif action=="check":
            tip="Вернуть в план" if data["done"] else "Завершить"
        self.setToolTip(tip)
        self.setCursor(Qt.CursorShape.ClosedHandCursor if self.dragging else Qt.CursorShape.PointingHandCursor)
        self.update()

    def leaveEvent(self,event):
        self.hover = None
        self.update()

    def mousePressEvent(self,event):
        mods = event.modifiers()
        ctrl = mods & (Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.MetaModifier)
        if event.button()==Qt.MouseButton.LeftButton or (ctrl and event.button()==Qt.MouseButton.RightButton):
            self.press_modifiers = mods
            self.start = event.pos()
            self.pressed = ("day",self._day_at(self.start)) if ctrl or mods & Qt.KeyboardModifier.ShiftModifier else self._target(self.start)
            self.dragging = False
            self.preview = None

    def mouseDoubleClickEvent(self,event):
        self.pressed = None
        self.dragging = False
        action,t = self._target(event.pos())
        if action=="pick" and event.button()==Qt.MouseButton.LeftButton:
            self.edit_requested.emit(t)
        event.accept()

    def contextMenuEvent(self,event):
        action,data = self._target(event.pos())
        if event.modifiers() & Qt.KeyboardModifier.MetaModifier:
            return
        if self.picking or event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            return
        if action in ("pick","star","check","left","right"):
            self.context.emit(data,event.globalPos())
        elif data:
            if data not in self.days:
                self.select.emit(data,Qt.KeyboardModifier.NoModifier)
            self.create.emit()

    def mouseReleaseEvent(self,event):
        if not self.pressed:
            return
        action,data = self.pressed
        drag = self.dragging
        self.preview = None
        self.pressed = None
        self.dragging = False
        self.update()
        day = self._day_at(event.pos())
        if action in ("left","right"):
            self.resizing = None
            self.unsetCursor()
            if day and day!=self._day_at(self.start):
                self.store.change_entry(data,**resize_days(data,action,day))
            elif day:
                self.pick.emit(data,day)
            return
        if drag:
            self.unsetCursor()
            if action=="pick" and not data.get("exam"):
                self.dropped_task.emit(data,event.globalPosition().toPoint())
            if day:
                start,days = self._range(day)
                self.range_selected.emit(start,day,days)
            return
        if action=="day" and day and self._day_at(self.start)==day:
            self.select.emit(day,self.press_modifiers)
            return
        if not data or self._target(event.pos())!=(action,data):
            return
        if action=="day" or event.modifiers() & (Qt.KeyboardModifier.ShiftModifier |
                Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.MetaModifier):
            self.select.emit(day,event.modifiers())
        elif action=="expand":
            self.expand.emit(day)
        elif action in ("check","star"):
            toggle(self.store,data,action)
        else:
            self.pick.emit(data,day)

