"""Страница с заголовком в основной колонке и боковой панелью на всю высоту."""
from PyQt6.QtWidgets import QWidget,QHBoxLayout,QVBoxLayout,QLabel


class PanelPage(QWidget):
    def __init__(self):
        super().__init__()
        self.columns = QHBoxLayout(self)
        self.columns.setContentsMargins(0,0,0,0)
        self.columns.setSpacing(0)
        self.content = QVBoxLayout()
        self.content.setContentsMargins(20,19,20,12)
        self.content.setSpacing(12)
        self.heading = QLabel(objectName="heading")
        self.heading.setFixedHeight(34)
        self.content.addWidget(self.heading)
        self.columns.addLayout(self.content,1)
