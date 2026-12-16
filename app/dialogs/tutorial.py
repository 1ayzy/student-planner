"""Обучение на примерах, которые не зависят от данных пользователя."""
from PyQt6.QtCore import Qt, QRect, QSize
from PyQt6.QtGui import QColor, QKeySequence, QPainter, QPen, QShortcut
from PyQt6.QtWidgets import (QDialog, QFrame, QHBoxLayout, QLabel, QPushButton,
                             QVBoxLayout, QWidget)

from app.utils import icons
from app.utils.palette import card_colors
from app.utils.theme import colors as c
from app.widgets.entries import text, CENTER


# Название вкладки, значок, заголовок и два коротких абзаца.
STEPS = (
    ("Предметы", "books", "Начни с предмета",
     "Открой «Предметы» и нажми «Новый предмет». Введи название, выбери цвет и вид аттестации.",
     "Для экзамена укажи дату. В календаре он появится оранжевым. Двойной клик по предмету открывает его настройки."),
    ("Календарь", "calendar-blank", "Выбери дни для задачи",
     "Нажми на день или протяни мышью по нескольким дням. Нажми «Создать задачу», введи название и выбери предмет.",
     "Shift продлевает выделение до второго дня. С Ctrl или ⌘ можно добавить отдельные дни. Чтобы изменить период задачи, потяни за край карточки."),
    ("Дедлайны", "clock", "Отдели план от дедлайна",
     "Дни работы показывают, когда ты займёшься задачей. Дедлайн определяет, когда её нужно сдать. По умолчанию это последний день плана.",
     "Нажми «Дедлайн» в редакторе и выбери дату или метку. Если перенести метку, сроки всех связанных с ней задач изменятся вместе."),
    ("Задачи", "check-square", "Возьми задачу в работу",
     "Перетащи задачу в «В процессе». Чтобы вернуть её в план, перетащи обратно. Двойной клик открывает редактор.",
     "Галочка завершает задачу, звезда отмечает важную. За два дня до дедлайна вместо звезды появляется огонёк. Он остаётся и после срока, пока задача открыта."),
    ("Материалы", "link", "Собери материалы",
     "В «Материалах» добавь ссылку или перетащи файл в окно. Укажи предмет, чтобы потом найти всё для него одним фильтром.",
     "Поиск слева ищет сразу по всему планеру. Введи часть названия и нажми Enter. Результаты сгруппированы по типу."),
    ("Семестр", "archive", "Заверши семестр",
     "Когда сдашь предмет, отметь «Сдано» в разделе «Предметы». Его задачи и экзамен исчезнут из календаря.",
     "В «Настройках» открой «Семестры» и сохрани архив с вложениями. Когда начнётся новый семестр, ты сможешь очистить планер и при необходимости восстановить архив."),
)


TIPS = (
    "Листай обучение стрелками ← и →. Для выхода нажми Esc.",
    "Клавиши 1–4 меняют число недель, а 5 открывает месяц.",
    "Общую дату можно создать в разделе «Метки дат».",
    "Кнопка «Выполненные» открывает список завершённых задач.",
    "Сочетание Ctrl + F или ⌘ + F переводит курсор в поиск.",
    "Обучение доступно в настройках и в меню «Справка».",
)


class Example(QWidget):
    """Миниатюры интерфейса в цветах текущей темы."""
    index = 0

    def __init__(self):
        super().__init__()
        self.setFixedHeight(146)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(c["line"]),1))
        p.setBrush(QColor(c["side"]))
        p.drawRoundedRect(self.rect().adjusted(1,1,-1,-1),13,13)
        p.translate((self.width()-456)//2,0)

        def box(x,y,w,h,fill,r=8,edge=None):
            p.setPen(QPen(QColor(edge),1.4) if edge else Qt.PenStyle.NoPen)
            p.setBrush(QColor(fill))
            p.drawRoundedRect(QRect(x,y,w,h),r,r)

        def label(x,y,w,value,key="fg",size=13,bold=False,center=False):
            align = CENTER if center else Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
            color = ("#ffa65b" if c["dark"] else "#a84a09") if key=="exam" else c[key]
            text(p,QRect(x,y,w,24),value,color,size,bold,align)

        def symbol(x,y,name,key="active",size=20):
            icons.icon("ph."+name,c[key]).paint(p,QRect(x,y,size,size))

        def row(y,name,value,icon,key="active"):
            box(12,y,432,45,c["panel"])
            symbol(26,y+12,icon,"active" if key=="exam" else key)
            label(57,y+10,205,name,"fg",14,True)
            label(270,y+10,165,value,key,13,True,True)

        if self.index == 0:
            row(22,"Алгоритмы","Экзамен  ·  18 июня","books","exam")
            row(79,"Линейная алгебра","Зачёт","books","muted")
        elif self.index == 1:
            box(72,20,248,106,c["tint"],10,c["active"])
            for i,day in enumerate(("Пн","Вт","Ср","Чт","Пт","Сб","Вс")):
                x = 12+i*62
                label(x,26,60,day,"muted",12,True,True)
                label(x,48,60,str(8+i),"active" if 1<=i<=4 else "fg",14,True,True)
            fill,edge = card_colors("#44b7a3",c["accent"],c["dark"])
            box(81,81,230,33,fill,7,edge)
            symbol(91,88,"square")
            label(120,85,183,"Задачи по графам","fg",13,True)
        elif self.index == 2:
            row(22,"Дни работы","9–12 июня","calendar-blank")
            row(79,"Дедлайн","15 июня  ·  Сдача","bookmark")
        elif self.index == 3:
            label(13,21,170,"Запланировано","muted",13,True)
            label(260,21,170,"В процессе","active",13,True)
            for x,fill in ((12,c["panel"]),(258,c["tint"])):
                box(x,56,186,60,fill)
                symbol(x+12,76,"square")
                label(x+41,73,137,"Задачи по графам","fg",13,True)
            symbol(212,71,"arrow-right","active",30)
            box(269,113,164,3,c["accent"],1)
        elif self.index == 4:
            row(22,"Конспект.pdf","Алгоритмы","file-text")
            row(79,"Курс лекций","Алгоритмы","link")
        else:
            row(22,"Алгоритмы","Сдано","check-square")
            row(79,"Весенний семестр","Архив ZIP","archive")
        p.end()


class TutorialDialog(QDialog):
    def __init__(self,parent):
        super().__init__(parent)
        self.setWindowTitle("Student Planner · Обучение")
        self.setFixedSize(760,478)
        self.index = 0
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(0)
        rail = QFrame(objectName="rail")
        rail.setFixedWidth(190)
        layout.addWidget(rail)
        links = QVBoxLayout(rail)
        links.setContentsMargins(14,24,14,22)
        links.setSpacing(6)
        heading = QLabel("Обучение",objectName="section")
        heading.setContentsMargins(10,0,0,0)
        links.addWidget(heading)
        links.addSpacing(15)
        self.tabs = []
        for i,(name,*_) in enumerate(STEPS):
            button = QPushButton("  "+name,objectName="nav",checkable=True)
            button.setIconSize(QSize(18,18))
            button.clicked.connect(lambda _,n=i:self.go(n))
            links.addWidget(button)
            self.tabs.append(button)
        links.addStretch()
        self.skip = QPushButton("Пропустить",objectName="plain")
        self.skip.clicked.connect(self.reject)
        links.addWidget(self.skip)

        page = QVBoxLayout()
        page.setContentsMargins(28,24,28,22)
        page.setSpacing(0)
        layout.addLayout(page,1)
        top = QHBoxLayout()
        self.counter = QLabel(objectName="caption")
        top.setSpacing(5)
        top.addWidget(self.counter)
        top.addStretch()
        self.progress = []
        for _ in STEPS:
            mark = QFrame()
            mark.setFixedSize(29,4)
            self.progress.append(mark)
            top.addWidget(mark)
        page.addLayout(top)
        page.addSpacing(12)
        self.title = QLabel(objectName="heading")
        page.addWidget(self.title)
        page.addSpacing(16)
        self.example = Example()
        page.addWidget(self.example)
        page.addSpacing(16)
        self.paragraphs = []
        for _ in range(2):
            label = QLabel(objectName="tutorialText")
            label.setWordWrap(True)
            self.paragraphs.append(label)
            page.addWidget(label)
            page.addSpacing(9)
        page.addStretch()
        self.tip = QLabel(objectName="secondary")
        self.tip.setWordWrap(True)
        page.addWidget(self.tip)
        page.addSpacing(15)
        controls = QHBoxLayout()
        self.back = QPushButton("←   Назад")
        self.back.clicked.connect(lambda:self.go(self.index-1))
        controls.addWidget(self.back)
        controls.addStretch()
        self.forward = QPushButton(objectName="primary")
        self.forward.setMinimumWidth(118)
        self.forward.clicked.connect(self.next_page)
        controls.addWidget(self.forward)
        page.addLayout(controls)
        for button in self.findChildren(QPushButton):
            button.setAutoDefault(False)
        self.forward.setDefault(True)
        self.forward.setFocus()
        for key,direction in ((Qt.Key.Key_Left,-1),(Qt.Key.Key_Right,1)):
            shortcut = QShortcut(QKeySequence(key),self)
            shortcut.activated.connect(lambda d=direction:self.go(self.index+d))
        self.go(0)

    def go(self,index):
        if not 0<=index<len(STEPS):
            return
        self.index = index
        _,_,title,*description = STEPS[index]
        self.counter.setText(f"ШАГ {index+1} ИЗ {len(STEPS)}")
        self.title.setText(title)
        self.tip.setText(TIPS[index])
        self.example.index = index
        self.example.update()
        for label,paragraph in zip(self.paragraphs,description):
            label.setText(paragraph)
        for i,button in enumerate(self.tabs):
            button.setChecked(i==index)
            button.setIcon(icons.icon("ph."+STEPS[i][1],c["active" if i==index else "muted"]))
            color = c["accent" if i<=index else "line"]
            self.progress[i].setStyleSheet(f"background:{color};border-radius:2px;")
        self.back.setEnabled(index>0)
        self.forward.setText("Готово" if index==len(STEPS)-1 else "Далее   →")

    def next_page(self):
        if self.index==len(STEPS)-1:
            self.accept()
        else:
            self.go(self.index+1)

