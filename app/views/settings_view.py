# === FILE: app/views/settings_view.py ===
"""Раздел «Настройки»."""
from __future__ import annotations

from pathlib import Path

from PyQt6.QtCore import pyqtSignal, QUrl
from PyQt6.QtGui import QColor, QDesktopServices
from PyQt6.QtWidgets import QColorDialog
from app.utils.theme import ACCENTS, ink
from app.utils.planning import entries
from PyQt6.QtWidgets import (
    QWidget, QScrollArea, QLineEdit, QVBoxLayout, QFormLayout, QComboBox, QCheckBox, QSpinBox,
    QPushButton, QLabel, QFileDialog, QMessageBox, QGroupBox, QHBoxLayout,
)

from app.widgets.task_actions import confirm
from app.datastore import DataStore
from app.config import FEEDBACK_URL
from app.services import exporter,semesters
from app.utils import paths


class SettingsView(QWidget):
    theme_changed = pyqtSignal(str)
    tutorial_requested = pyqtSignal()

    def __init__(self, store: DataStore, settings: dict, parent=None):
        super().__init__(parent)
        self.store = store
        self.settings = settings

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0,0,0,0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)
        body = QWidget(objectName="page")
        scroll.setWidget(body)
        root = QVBoxLayout(body)
        root.setContentsMargins(16, 16, 16, 16)

        # Внешний вид
        box1 = QGroupBox("Внешний вид")
        f1 = QFormLayout(box1)
        self.theme_combo = QComboBox()
        self.theme_combo.addItem("Тёмная", "dark")
        self.theme_combo.addItem("Светлая", "light")
        idx = self.theme_combo.findData(settings.get("theme", "dark"))
        if idx >= 0:
            self.theme_combo.setCurrentIndex(idx)
        self.theme_combo.currentIndexChanged.connect(self._on_theme)
        f1.addRow("Тема", self.theme_combo)
        row = QHBoxLayout()
        self.swatches = {}
        for color in ACCENTS:
            b = QPushButton()
            b.setFixedSize(30, 30)
            b.setAccessibleName(color)
            b.setToolTip(color)
            b.setStyleSheet(f"background:{color};color:{ink(color)};border-radius:15px;padding:0;border:none;")
            b.clicked.connect(lambda _, value=color: self.set_accent(value))
            row.addWidget(b)
            self.swatches[color] = b
        self.custom = QPushButton()
        self.custom.clicked.connect(self.pick_accent)
        row.addWidget(self.custom)
        row.addStretch()
        f1.addRow("Акцент", row)
        self._update_colors()
        root.addWidget(box1)

        help_box = QGroupBox("Помощь и обратная связь")
        line = QHBoxLayout(help_box)
        self.tutorial_button = QPushButton("Обучение", objectName="primary")
        self.tutorial_button.clicked.connect(self.tutorial_requested)
        line.addWidget(self.tutorial_button)
        line.addSpacing(8)
        self.feedback_button = QPushButton("Обратная связь", objectName="primary")
        self.feedback_button.clicked.connect(self._open_form)
        line.addWidget(self.feedback_button)
        line.addStretch()
        root.addWidget(help_box)

        # Уведомления
        box2 = QGroupBox("Уведомления")
        f2 = QFormLayout(box2)
        self.notif_check = QCheckBox("Включить системные уведомления")
        self.notif_check.setChecked(bool(settings.get("notifications_enabled", True)))
        self.notif_check.stateChanged.connect(self._on_notif)
        f2.addRow(self.notif_check)

        self.tray_check = QCheckBox("Закрывать окно в трей")
        self.tray_check.setChecked(bool(settings.get("minimize_to_tray", False)))
        self.tray_check.stateChanged.connect(self._on_tray)
        f2.addRow(self.tray_check)

        root.addWidget(box2)

        # Файлы
        box3 = QGroupBox("Файлы")
        f3 = QFormLayout(box3)
        self.path_label = QLabel(str(paths.files_dir()))
        self.path_label.setStyleSheet("color: #888;")
        change_btn = QPushButton("Открыть папку")
        change_btn.clicked.connect(self._open_files_dir)
        f3.addRow("Папка с файлами:", self.path_label)
        f3.addRow(change_btn)
        root.addWidget(box3)

        # Данные
        box4 = QGroupBox("Данные")
        v4 = QVBoxLayout(box4)
        row = QHBoxLayout()
        b_exp = QPushButton("Экспорт в JSON")
        b_exp.clicked.connect(self._export)
        b_imp = QPushButton("Импорт из JSON")
        b_imp.clicked.connect(self._import)
        b_csv = QPushButton("Экспорт задач в CSV")
        b_csv.clicked.connect(self._export_csv)
        row.addWidget(b_exp)
        row.addWidget(b_imp)
        row.addWidget(b_csv)
        row.addStretch()
        v4.addLayout(row)

        self.stats_label = QLabel()
        v4.addWidget(self.stats_label)
        root.addWidget(box4)
        semester = QGroupBox("Семестры")
        layout = QVBoxLayout(semester)
        line = QHBoxLayout()
        self.label = QLineEdit(placeholderText="Название семестра · необязательно")
        line.addWidget(self.label,1)
        self.backup = QPushButton("Сохранить архив",objectName="primary")
        self.backup.clicked.connect(lambda:self._semester("save"))
        line.addWidget(self.backup)
        self.clear = QPushButton("Полная очистка",objectName="danger")
        self.clear.clicked.connect(lambda:self._semester("clear"))
        line.addWidget(self.clear)
        layout.addLayout(line)
        line = QHBoxLayout()
        self.archives = QComboBox()
        self.archives.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        line.addWidget(self.archives,1)
        self.restore = QPushButton("Восстановить")
        self.restore.clicked.connect(lambda:self._semester("restore"))
        line.addWidget(self.restore)
        folder = QPushButton("Открыть папку")
        folder.clicked.connect(self._open_archives)
        line.addWidget(folder)
        layout.addLayout(line)
        self.feedback = QLabel("Перед очисткой и восстановлением создаётся архив данных и вложений.",objectName="secondary")
        self.feedback.setWordWrap(True)
        layout.addWidget(self.feedback)
        self._refresh_archives()
        root.addWidget(semester)

        root.addStretch()

        self.store.changed.connect(self._update_stats)
        self._update_stats()

    # ─── Обработчики ───

    def _open_form(self):
        if not QDesktopServices.openUrl(QUrl(FEEDBACK_URL)):
            QMessageBox.warning(self,"Google Форма","Не удалось открыть ссылку в браузере.")

    def _update_colors(self):
        value = self.settings.get("accent", ACCENTS[0])
        for color, button in self.swatches.items():
            button.setText("✓" if value == color else "")
        self.custom.setText("Свой цвет  " + value.upper())

    def pick_accent(self):
        color = QColorDialog.getColor(QColor(self.settings.get("accent", ACCENTS[0])), self, "Акцент")
        if color.isValid():
            self.set_accent(color.name())

    def set_accent(self, color):
        self.settings["accent"] = color
        self._update_colors()
        self.theme_changed.emit(self.settings.get("theme", "dark"))

    def _on_theme(self) -> None:
        name = self.theme_combo.currentData()
        self.settings["theme"] = name
        self.theme_changed.emit(name)

    def _on_notif(self) -> None:
        self.settings["notifications_enabled"] = self.notif_check.isChecked()

    def _on_tray(self) -> None:
        self.settings["minimize_to_tray"] = self.tray_check.isChecked()

    def _refresh_archives(self):
        self.archives.clear()
        for path in sorted(semesters.directory().glob("*.zip"),reverse=True):
            self.archives.addItem(path.stem,str(path))
        self.restore.setEnabled(bool(self.archives.count()))
        if not self.archives.count():
            self.archives.addItem("Сохранённых семестров пока нет")

    def _open_archives(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(semesters.directory())))

    def _semester(self,action):
        restore = action=="restore"
        try:
            if action=="save":
                path = self.store.backup_semester(self.label.text().strip())
                self.feedback.setText(f"Сохранено · {path.name}")
                self.label.clear()
            else:
                message = (f"Заменить текущий семестр архивом «{self.archives.currentText()}»?" if restore else
                           "Очистить все предметы, задачи, метки, материалы и локальные копии файлов?")
                if not confirm(self,"Восстановление" if restore else "Полная очистка",
                               message+"\nСначала будет сохранён архив. Настройки и прошлые архивы останутся.",
                               "Восстановить" if restore else "Очистить"):
                    return
                saved = self.store.replace_semester(self.archives.currentData() if restore else None)
                self.feedback.setText(("Семестр восстановлен" if restore else "Данные очищены")+
                                      f". Резервная копия · {saved.name}")
            self._refresh_archives()
        except Exception as error:
            QMessageBox.warning(self,"Семестры",f"Операция не выполнена. {error}")

    def _open_files_dir(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(paths.files_dir())))

    def _export(self) -> None:
        p, _ = QFileDialog.getSaveFileName(self, "Экспорт JSON",
                                           "planner_export.json",
                                           "JSON (*.json)")
        if not p:
            return
        exporter.export_json(self.store, Path(p))
        QMessageBox.information(self, "Готово", f"Экспортировано в {p}")

    def _import(self) -> None:
        p, _ = QFileDialog.getOpenFileName(self, "Импорт JSON", "",
                                           "JSON (*.json)")
        if not p:
            return
        if not confirm(self,"Импорт","Заменить все текущие данные?","Заменить"):
            return
        try:
            exporter.import_json(self.store, Path(p))
            QMessageBox.information(self, "Готово", "Импорт завершён.")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", str(e))

    def _export_csv(self) -> None:
        p, _ = QFileDialog.getSaveFileName(self, "Экспорт CSV",
                                           "tasks.csv", "CSV (*.csv)")
        if not p:
            return
        exporter.export_tasks_csv(self.store, Path(p))
        QMessageBox.information(self, "Готово", f"Экспортировано в {p}")

    def _update_stats(self, *_args) -> None:
        tasks = list(entries(self.store))
        done = sum(t["done"] for t in tasks)
        overdue = sum(t["late"] for t in tasks)
        self.stats_label.setText(
            f"Задач: {len(tasks)} · выполнено: {done} · просрочено: {overdue}"
        )