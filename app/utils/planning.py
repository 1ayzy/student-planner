"""Календарные дни и порядок задач для всех представлений."""
from datetime import date, timedelta
from app.utils.dates import parse_iso

MONTHS = "Январь Февраль Март Апрель Май Июнь Июль Август Сентябрь Октябрь Ноябрь Декабрь".split()
GENITIVE = "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split()
ORANGE = "#fa932c"


def day_text(day,year=None):
    if year is None:
        year = day.year!=date.today().year
    return f"{day.day} {GENITIVE[day.month - 1]}" + (f" {day.year}" if year else "")


def period_title(first,last):
    if first.year!=last.year:
        return f"{day_text(first,True)} — {day_text(last,True)}"
    if first.month==last.month:
        return f"{first.day}–{day_text(last,True)}"
    return f"{day_text(first,False)} — {day_text(last,True)}"


def short_date(day):
    return day_text(day) if day.year==date.today().year else day.strftime("%d.%m.%Y")


def as_date(value):
    dt = parse_iso(value)
    return dt.date() if dt else None


def date_range(a, b):
    start, end = sorted((a,b))
    return {start + timedelta(days=i) for i in range((end-start).days+1)}


def schedule(days):
    days = sorted(set(days))
    return dict(planned_date=days[0].isoformat(), end_date=days[-1].isoformat(),
                selected_days=[d.isoformat() for d in days]
                if (days[-1]-days[0]).days+1 != len(days) else None)


def on_day(t, day):
    if t["dates"]:
        return day in t["dates"]
    return bool(t["day"] and t["day"] <= day <= t["end"])


def move(store, t, target, origin=None, *, return_to_plan=False):
    if t.get("exam"):
        store.update_subject(t["subject_id"], exam_date=target.isoformat())
        return
    offset = target - (origin or t["day"] or target)
    if t["dates"]:
        fields = schedule(d+offset for d in t["dates"])
    else:
        fields = dict(planned_date=((t["day"]+offset) if t["day"] else target).isoformat(),
                      end_date=((t["end"]+offset) if t["end"] else target).isoformat(), selected_days=None)
    if return_to_plan and t["status"]=="in_progress":
        fields["status"]="todo"
    store.change_entry(t, **fields)


def resize_days(t, edge, target):
    """Сохраняем пропуски между явно выбранными днями."""
    start,end = t["day"],t["end"]
    left = edge=="left"
    a,b = (min(target,end),end) if left else (start,max(start,target))
    if not t["dates"]:
        return dict(planned_date=a.isoformat(),end_date=b.isoformat(),selected_days=None)
    keep = {d for d in t["dates"] if a<=d<=b}
    if a<start:
        keep.update(date_range(a,start))
    if b>end:
        keep.update(date_range(end,b))
    return schedule(keep | {a,b})


def queue_order(t):
    rank = 0 if t["late"] else 1 if t["hot"] else 2 if t["important"] else 3
    return (rank, t["due"] or date.max, -t["priority"], t["title"])


def effective_important(t):
    return t["important"] or t["hot"]


def duration(t):
    if t.get("dates"):
        return len(t["dates"])
    if t.get("day") and t.get("end"):
        return (t["end"]-t["day"]).days+1
    return 0


def calendar_order(t):
    return (-duration(t), not t.get("exam"), urgency(t), t["id"])


def entries(store):
    today = date.today()
    for t in store.all_tasks():
        deadline = as_date(t["_resolved_deadline"])
        dates = {d for s in t.get("selected_days") or [] if (d:=as_date(s))}
        day = min(dates) if dates else as_date(t.get("planned_date")) or deadline
        end = max(dates) if dates else as_date(t.get("end_date")) or day
        due = deadline or end
        done = t["status"] == "done"
        subject = store.subject_by_id(t.get("subject_id"))
        t.update(day=day, end=end, dates=dates, due=due, first=due, done=done,
                 late=bool(not done and due and due < today),
                 hot=bool(not done and due and (due-today).days <= 2),
                 closed=bool(subject and subject.get("passed")),
                 subject=subject["name"] if subject else "Без предмета")
        yield t


def exam_event(s):
    d = as_date(s.get("exam_date"))
    return dict(id="exam:"+s["id"], exam=True, title="Экзамен", subject=s["name"],
                subject_id=s["id"], day=d, end=d, due=d, first=d, dates=set(), status="todo",
                priority=10, important=False, late=False, done=False, hot=False)


def urgency(t):
    return (t["done"], t["first"] or date.max, not effective_important(t), -t["priority"], t["title"])


def group_name(t):
    if t["done"]:
        return "Выполнено"
    if not t["first"]:
        return "Без даты"
    days = (t["first"] - date.today()).days
    if days < 0:
        return "Просрочено"
    if days == 0:
        return "Сегодня"
    if days == 1:
        return "Завтра"
    return "Ближайшие 7 дней" if days <= 7 else "Позже"


def details(t):
    parts = [t["title"], t["subject"]]
    if t["dates"]:
        parts.append(", ".join(d.strftime("%d.%m.%Y") for d in sorted(t["dates"])))
    elif t["day"]:
        parts.append(f'Начало • {t["day"]:%d.%m.%Y}')
    if t["due"]:
        parts.append(f'Дедлайн • {t["due"]:%d.%m.%Y}')
    if not t.get("exam"):
        parts.append(f'Приоритет • {t["priority"]}/10')
    return "\n".join(parts)

