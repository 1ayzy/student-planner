"""Список с панелью выбранной записи для меток и материалов."""
from PyQt6.QtCore import Qt,QSize
from PyQt6.QtWidgets import (QWidget,QHBoxLayout,QVBoxLayout,QLabel,QFrame,QPushButton,
                             QListWidget,QListWidgetItem,QLineEdit,QAbstractItemView,QSizePolicy)
from app.utils import icons,theme
from app.widgets.panel_page import PanelPage

ROLE = Qt.ItemDataRole.UserRole


class RowLabel(QLabel):
    """Однострочная подпись, которая восстанавливает полный текст при расширении."""
    def __init__(self,value,style):
        super().__init__(objectName=style)
        self.full_text = " ".join(value.split())
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setText(self.full_text)
        self.setSizePolicy(QSizePolicy.Policy.Ignored,QSizePolicy.Policy.Preferred)

    def resizeEvent(self,event):
        super().resizeEvent(event)
        width = self.contentsRect().width()
        self.setText(self.fontMetrics().elidedText(self.full_text,Qt.TextElideMode.ElideRight,width))


def add_row(view,uid,title,subtitle,symbol,stamp="",color=None):
    item = QListWidgetItem(view)
    item.setData(ROLE,uid)
    item.setSizeHint(QSize(0,66))
    item.setToolTip(title+"\n"+subtitle)
    row = QWidget()
    row.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    box = QHBoxLayout(row)
    box.setContentsMargins(10,6,14,6)
    box.setSpacing(12)
    icon = QLabel(objectName="rowIcon")
    icon.setFixedSize(24,24)
    icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
    icon.setPixmap(icons.icon("ph."+symbol,color or theme.colors["active"]).pixmap(
        QSize(20,20),view.devicePixelRatioF()))
    box.addWidget(icon)
    labels = QVBoxLayout()
    labels.setSpacing(3)
    for value,style in ((title,"rowTitle"),(subtitle,"secondary")):
        labels.addWidget(RowLabel(value,style))
    box.addLayout(labels,1)
    if stamp:
        box.addWidget(QLabel(stamp,objectName="secondary"))
    view.setItemWidget(item,row)
    return item


class Collection(PanelPage):
    def __init__(self,store,placeholder):
        super().__init__()
        self.store = store
        left = self.content
        self.bar = QHBoxLayout()
        left.addLayout(self.bar)
        self.search_edit = QLineEdit(placeholderText=placeholder)
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.textChanged.connect(self.reload)
        self.controls = QHBoxLayout()
        self.controls.addWidget(self.search_edit,1)
        left.addLayout(self.controls)
        self.list = QListWidget(objectName="collection")
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.currentRowChanged.connect(self.preview)
        self.list.itemActivated.connect(lambda *_:self.activate())
        left.addWidget(self.list,1)
        self.empty = QLabel(objectName="secondary",alignment=Qt.AlignmentFlag.AlignCenter)
        left.addWidget(self.empty,1)
        self.panel = QFrame(objectName="agenda")
        self.columns.addWidget(self.panel)
        self.side = QVBoxLayout(self.panel)
        self.side.setContentsMargins(18,20,18,16)
        self.side.setSpacing(12)
        self.kicker = QLabel(objectName="caption")
        self.title = QLabel(objectName="section")
        self.meta = QLabel(objectName="secondary")
        for label in (self.kicker,self.title,self.meta):
            label.setWordWrap(True)
            label.setTextFormat(Qt.TextFormat.PlainText)
            self.side.addWidget(label)
        self.title.setMaximumHeight(80)
        self.meta.setMaximumHeight(135)
        self.actions = QVBoxLayout()
        self.side.addLayout(self.actions)
        self.side.addStretch()
    def action(self,text,callback,primary=False):
        button = QPushButton(text,objectName="primary" if primary else "")
        button.clicked.connect(lambda:callback())
        self.actions.addWidget(button)
        return button

    def current_id(self):
        item = self.list.currentItem()
        return item.data(ROLE) if item else None

    def render(self,rows,empty):
        uid = self.current_id()
        self.list.blockSignals(True)
        self.list.clear()
        selected = 0
        for i,row in enumerate(rows):
            add_row(self.list,*row)
            if row[0]==uid:
                selected=i
        self.empty.setText(empty)
        self.list.setVisible(bool(rows))
        self.empty.setVisible(not rows)
        self.panel.setVisible(bool(rows))
        self.list.setCurrentRow(selected if rows else -1)
        self.list.blockSignals(False)
        self.preview()

    def select_id(self,uid):
        for row in range(self.list.count()):
            if self.list.item(row).data(ROLE)==uid:
                self.list.setCurrentRow(row)
                self.list.scrollToItem(self.list.item(row))
                return

    def show_details(self,kind,title,meta):
        self.kicker.setText(kind.upper())
        self.title.setText(title)
        self.title.setToolTip(title)
        self.meta.setText(meta)
        self.meta.setToolTip(meta)
