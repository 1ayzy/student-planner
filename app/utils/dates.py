# === FILE: app/utils/dates.py ===
"""Работа с датами (без времени в UI)."""
from __future__ import annotations

from datetime import datetime, date, timedelta
from typing import Optional

ISO_FMT = "%Y-%m-%dT%H:%M:%S"


def now_iso() -> str:
    return datetime.now().strftime(ISO_FMT)


def to_iso(dt: datetime) -> str:
    return dt.strftime(ISO_FMT)


def parse_iso(s: Optional[str]) -> Optional[datetime]:
    if not s:
        return None
    for fmt in (ISO_FMT, "%Y-%m-%d"):
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def humanize_deadline(s: Optional[str]) -> str:
    """Описание дедлайна БЕЗ времени. Сравнение — по календарным дням."""
    dt = parse_iso(s)
    if dt is None:
        return ""
    now = datetime.now()
    diff_days = (dt.date() - now.date()).days

    if diff_days < 0:
        d = -diff_days
        if d == 1:
            return "просрочено вчера"
        return f"просрочено {d} дн назад"
    if diff_days == 0:
        return "сегодня"
    if diff_days == 1:
        return "завтра"
    if diff_days < 7:
        return f"через {diff_days} дн"
    return dt.strftime("%d.%m.%Y")


def is_week_odd(d: date) -> bool:
    return d.isocalendar().week % 2 == 1


def iso_to_dmy(iso: Optional[str]) -> str:
    if not iso:
        return ""
    try:
        return datetime.strptime(iso[:10], "%Y-%m-%d").strftime("%d.%m.%Y")
    except ValueError:
        return ""


def dmy_to_iso(s: str) -> Optional[str]:
    s = (s or "").strip()
    if not s:
        return None
    try:
        return datetime.strptime(s, "%d.%m.%Y").strftime("%Y-%m-%d")
    except ValueError:
        return None