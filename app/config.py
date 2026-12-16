# === FILE: app/config.py ===
"""Глобальные константы и дефолты."""
from __future__ import annotations

APP_NAME = "StudentPlanner"
APP_DISPLAY_NAME = "Student Planner"
APP_VERSION = "0.11.0"
FEEDBACK_URL = "https://forms.gle/GGftvLgoshPTvkpH8"

DEFAULT_SETTINGS: dict = {
    "theme": "dark",
    "tutorial_seen": False,
    "accent": "#8b5cf6",
    "notifications_enabled": True,
    "remind_before_minutes": 15,
    "minimize_to_tray": False,
    "files_dir": "",
}

ASSESSMENT_TYPES = {
    "credit":       "Зачёт",
    "credit_grade": "Зачёт с оценкой",
    "exam":         "Экзамен",
}
ASSESSMENT_BASE_PRIORITY = {"credit": 4, "credit_grade": 6, "exam": 8}
ASSESSMENT_COLORS = {
    "credit":       "#778899",
    "credit_grade": "#FFB84D",
    "exam":         "#FF6B6B",
}

# Порядок групп в списке задач (важные всё равно идут в топ внутри своей группы).
ASSESSMENT_GROUP_ORDER = [
    ("exam",         "Экзамены"),
    ("credit_grade", "Зачёты с оценкой"),
    ("credit",       "Зачёты"),
    ("other",        "Без категории"),
]

PRIORITY_MIN = 1
PRIORITY_MAX = 10
DEFAULT_TASK_PRIORITY = 5


def priority_color(p: int) -> str:
    if p >= 9:  return "#FF6B6B"
    if p >= 7:  return "#FFB84D"
    if p >= 4:  return "#50C878"
    return "#888888"


TASK_STATUSES = {"todo": "Не начато", "in_progress": "В процессе", "done": "Выполнено"}

# Статус зачётного мероприятия считается автоматически (все требования ✓),
# но пользователь может перезаписать вручную.
EXAM_STATUSES = {"not_passed": "Не сдано", "passed": "Сдано"}

COLOR_PALETTE = [
    "#4A90E2", "#7B68EE", "#50C878", "#FFB84D",
    "#FF6B6B", "#20B2AA", "#DA70D6", "#778899",
]