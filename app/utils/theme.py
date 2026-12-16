"""Общие цвета для QSS и рисованных элементов планера."""
from pathlib import Path
from app.utils.palette import tone,foreground
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import QApplication, QProxyStyle, QStyle, QAbstractButton, QMenu, QComboBox, QFrame, QStyledItemDelegate

STYLES_DIR = Path(__file__).resolve().parent.parent / "resources" / "styles"
ACCENTS = ["#8b5cf6", "#387df4", "#0ea5a4", "#22a067", "#e98927", "#e45380"]
SUBJECTS = ["#478ff5", "#a47aff", "#2bb79e", "#eb8c45", "#e96995", "#54abcc",
            "#95b459", "#ca73d7", "#dfb049", "#7288f6", "#27b680", "#ed7461"]
colors = {}


def mix(a, b, weight):
    x, y = QColor(a), QColor(b)
    return QColor(*(round(i * (1-weight) + j * weight)
                    for i, j in zip(x.getRgb()[:3], y.getRgb()[:3]))).name()


ink = foreground


def priority_ink(value):
    green,yellow,red = (("#4ad59d","#f0ce62","#ff6976") if colors["dark"]
                        else ("#09824f","#976900","#cf233a"))
    x = (max(1,min(10,value))-1)/9
    return mix(green,yellow,x*2) if x<=.5 else mix(yellow,red,2*x-1)


def readable(color):
    dark = colors["dark"]
    return mix(color, "#ffffff" if dark else "#101016", .4 if dark else .35)


def raw_colors(store):
    result = {}
    for i, subject in enumerate(store.subjects()):
        color = subject.get("color") or "#4A90E2"
        if color.lower() == "#4a90e2" and not subject.get("custom_color"):
            color = SUBJECTS[i % len(SUBJECTS)]
        result[subject["id"]] = QColor(color).name()
    return result


def subject_colors(store):
    return {sid:tone(value,colors.get("dark",True)) for sid,value in raw_colors(store).items()}


class PlannerStyle(QProxyStyle):
    def styleHint(self,hint,option=None,widget=None,returnData=None):
        if hint==QStyle.StyleHint.SH_ComboBox_Popup and isinstance(widget,QComboBox):
            return 0
        return super().styleHint(hint,option,widget,returnData)

    def polish(self, obj):
        if isinstance(obj,QMenu):
            self._popup(obj)
        elif isinstance(obj,QComboBox):
            view = obj.view()
            popup = view.window()
            if isinstance(popup,QFrame) and popup.windowType()==Qt.WindowType.Popup:
                popup.setObjectName("comboPopup")
                if not isinstance(view.itemDelegate(),QStyledItemDelegate):
                    view.setItemDelegate(QStyledItemDelegate(view))
                popup.setAttribute(Qt.WidgetAttribute.WA_StyledBackground)
                popup.layout().setContentsMargins(0,0,0,0)
                popup.setFrameShape(QFrame.Shape.NoFrame)
                self._popup(popup)
                view.viewport().setAutoFillBackground(False)
        return super().polish(obj)

    @staticmethod
    def _popup(window):
        if not window.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground):
            window.setWindowFlag(Qt.WindowType.FramelessWindowHint,True)
            window.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            window.setAutoFillBackground(False)

    def drawPrimitive(self,element,option,painter,widget=None):
        if element==QStyle.PrimitiveElement.PE_FrameFocusRect and isinstance(widget,QAbstractButton):
            return
        super().drawPrimitive(element,option,painter,widget)


def apply_theme(app: QApplication, name: str, accent="#8b5cf6"):
    if not hasattr(app,"_planner_style"):
        app._planner_style = PlannerStyle("Fusion")
        app.setStyle(app._planner_style)
    dark = name != "light"
    colors.update(dark=dark, bg="#19191d" if dark else "#ffffff",
                  side="#121216" if dark else "#f5f6fa",
                  panel="#222228" if dark else "#f1f2f6",
                  hover="#292930" if dark else "#eaebf1",
                  line="#303037" if dark else "#e1e3eb",
                  fg="#f2f2f6" if dark else "#20202b",
                  muted="#aaaab7" if dark else "#626779",
                  dim="#787884" if dark else "#858999",
                  red="#ff818b" if dark else "#bc3345")
    accent = QColor(accent).name() if QColor(accent).isValid() else ACCENTS[0]
    colors.update(accent=accent, on=ink(accent), tint=mix(colors["side"], accent, .21 if dark else .12),
                  active=readable(accent), bright=mix(accent, ink(accent), .1))
    colors["selected_day"] = mix(colors["bg"],accent,.17 if dark else .085)
    colors["menu"] = "#222228" if dark else "#ffffff"
    colors["menu_line"] = "#404048" if dark else "#dce0ea"
    palette = QPalette()
    for role, key in {"Window":"bg", "WindowText":"fg", "Base":"bg", "Text":"fg",
                      "Button":"panel", "ButtonText":"fg", "Highlight":"accent",
                      "HighlightedText":"on", "PlaceholderText":"dim",
                      "ToolTipBase":"hover", "ToolTipText":"fg"}.items():
        palette.setColor(getattr(QPalette.ColorRole, role), QColor(colors[key]))
    app.setPalette(palette)
    colors["tick"] = (STYLES_DIR / ("tick-light.svg" if colors["on"]=="#ffffff" else "tick-dark.svg")).as_posix()
    colors["arrow"] = (STYLES_DIR / "chevron.svg").as_posix()
    sheet = (STYLES_DIR / "planner.qss").read_text(encoding="utf-8")
    app.setStyleSheet(sheet % colors)

