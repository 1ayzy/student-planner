"""Сохраняемые условия отбора задач. Категории комбинируются через И."""
from PyQt6.QtCore import pyqtSignal, QSize
from PyQt6.QtWidgets import QPushButton, QMenu
from PyQt6.QtGui import QActionGroup

from app.utils.planning import effective_important
from app.utils import icons, theme

STATUS = {"all":"Все задачи", "open":"Кроме выполненных", "todo":"Запланированные",
          "in_progress":"В процессе", "done":"Выполненные",
          "started":"Кроме запланированных", "idle":"Кроме задач в процессе"}
FLAGS = {"all":"Любая важность", "important":"Важные", "star":"★  Со звездой",
         "hot":"🔥  С огоньком", "late":"Просроченные", "normal":"Без отметок", "not_hot":"Без огонька", "not_star":"Без звезды"}
PRIORITIES = {"all":"Любой приоритет", "high":"Высокий · 8–10", "medium":"Средний · 4–7",
              "low":"Низкий · 1–3", **{str(i):str(i) for i in range(10,0,-1)}}
NOTES = {"all":"Любые", "yes":"С заметками", "no":"Без заметок"}
GROUPS = (("status","Статус",STATUS), ("flag","Важность",FLAGS),
          ("priority","Приоритет",PRIORITIES), ("notes","Заметки",NOTES))


def matches(t, filters):
    status = filters.get("status","all")
    excluded = {"open":"done","started":"todo","idle":"in_progress"}
    if status in excluded:
        if t["status"]==excluded[status]:
            return False
    elif status!="all" and t["status"]!=status:
        return False
    flag = filters.get("flag","all")
    if not {"all":True,"important":effective_important(t),"star":t["important"] and not t["hot"],
            "hot":t["hot"],"late":t["late"],"normal":not effective_important(t),"not_hot":not t["hot"],
            "not_star":not t["important"] or t["hot"]}[flag]:
        return False
    p = int(t["priority"])
    band = "high" if p>=8 else "medium" if p>=4 else "low"
    if filters.get("priority","all") not in ("all",str(p),band):
        return False
    notes = "yes" if (t.get("description") or "").strip() else "no"
    return filters.get("notes","all") in ("all",notes)


class TaskFilter(QPushButton):
    changed = pyqtSignal()

    def __init__(self,settings,section,default="all"):
        super().__init__(objectName="filters")
        self.setIconSize(QSize(16,16))
        self.settings = settings
        self.key = section+"_filters"
        prefs = settings.get(self.key,{})
        if not isinstance(prefs,dict):
            prefs = {}
        self.values = {}
        self.actions = {}
        menu = QMenu(self)
        self.setMenu(menu)
        for key,label,options in GROUPS:
            if key=="status":
                target = menu
            else:
                if key=="flag":
                    menu.addSeparator()
                target = menu.addMenu(label)
            value = prefs.get(key,default if key=="status" else "all")
            self.values[key] = value if value in options else "all"
            group = QActionGroup(target)
            for code,title in options.items():
                act = target.addAction(title)
                act.setCheckable(True)
                group.addAction(act)
                act.triggered.connect(lambda _,k=key,v=code:self.choose(k,v))
                self.actions[key,code] = act
        menu.addSeparator()
        menu.addAction("Сбросить фильтры").triggered.connect(self.reset)
        self.update_label()

    def choose(self,key,value):
        self.values[key] = value
        self._commit()

    def reset(self):
        self.values = {k:"all" for k,_,_ in GROUPS}
        self._commit()

    def _commit(self):
        self.settings[self.key] = self.values.copy()
        self.update_label()
        self.changed.emit()

    def update_label(self):
        active = []
        for key,label,options in GROUPS:
            value = self.values[key]
            self.actions[key,value].setChecked(True)
            if value!="all":
                active.append(label+" · "+options[value])
        self.setText("Фильтры"+(f" · {len(active)}" if active else ""))
        self.setToolTip("\n".join(active) if active else "Все задачи")
        self.setIcon(icons.icon("ph.funnel-fill" if active else "ph.funnel",
                                theme.colors["active" if active else "muted"]))

    def accepts(self,t):
        return matches(t,self.values)

