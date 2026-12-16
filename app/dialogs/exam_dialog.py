"""Дата экзамена выбранного предмета."""
from app.dialogs.calendar_picker import pick_one
from app.utils.planning import as_date


def choose_exam_date(parent,store,sid):
    subject = store.subject_by_id(sid)
    day = pick_one(parent,store,as_date(subject.get("exam_date")),"Экзамен · "+subject["name"])
    if day:
        store.update_subject(sid,exam_date=day.isoformat())
    return day

