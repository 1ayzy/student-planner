# === FILE: app/datastore.py ===
"""DataStore — единая точка доступа к data.json (v5)."""
from __future__ import annotations

from copy import deepcopy
from collections import deque
from app.services import semesters
import json
import os
import shutil
import uuid
from pathlib import Path
from typing import Any, Optional

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from app.config import ASSESSMENT_BASE_PRIORITY, DEFAULT_TASK_PRIORITY
from app.utils import paths
from app.utils.dates import now_iso


_DEFAULT_DATA: dict[str, Any] = {
    "version": 5,
    "subjects":  [],
    "tasks":     [],
    "materials": [],
    "files":     [],
    "marks":     [],              # было time_marks → переименовали
    "notifications_log": [],
}


def new_id(prefix: str) -> str:
    return f"{prefix}{uuid.uuid4().hex[:8]}"


class DataStore(QObject):
    changed = pyqtSignal(str)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        paths.ensure_dirs()
        self.path = paths.data_file()
        self._data: dict[str, Any] = {}

        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(300)
        self._save_timer.timeout.connect(self._flush)

        self.load()

    # ─── Загрузка / сохранение ───

    def load(self) -> None:
        if self.path.exists():
            try:
                raw = json.loads(self.path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                broken = self.path.with_suffix(".broken.json")
                try: shutil.move(str(self.path), str(broken))
                except OSError: pass
                raw = {}
        else:
            raw = {}
        self._data = {**deepcopy(_DEFAULT_DATA), **raw}
        self._migrate()
        self._past = deque(maxlen=80)
        self._future = []
        self._snapshot = deepcopy(self._data)

    def _migrate(self) -> None:
        # Переименование time_marks → marks
        if "time_marks" in self._data and "marks" not in self._data:
            self._data["marks"] = self._data.pop("time_marks")
        self._data.pop("tests", None)      # КР тоже

        # Предметы
        for s in self._data["subjects"]:
            s.setdefault("assessment_type", "exam")

        # Задачи
        old_map = {"low": 3, "medium": 5, "high": 8}
        for t in self._data["tasks"]:
            p = t.get("priority", DEFAULT_TASK_PRIORITY)
            if isinstance(p, str):
                p = old_map.get(p, DEFAULT_TASK_PRIORITY)
            t["priority"] = int(p)
            t.setdefault("status", "todo")
            t.setdefault("completed_at", None)
            t.setdefault("deadline", None)
            t.setdefault("mark_id", None)
            t.setdefault("important", False)

        # v4: требования становятся полноценными задачами один раз.
        legacy = self._data.pop("exams", [])
        if legacy:
            self._data["archived_exams"] = legacy
            existing = {t["id"] for t in self.tasks()}
            for exam in legacy:
                sid = exam.get("subject_id")
                base = ASSESSMENT_BASE_PRIORITY.get(self.subject_assessment(sid), 5)
                for req in exam.get("requirements", []):
                    uid = f"req:{exam['id']}:{req['id']}"
                    if uid in existing:
                        continue
                    priority = req.get("priority", base)
                    if isinstance(priority, str):
                        priority = old_map.get(priority, base)
                    self.tasks().append(dict(
                        id=uid, subject_id=sid, title=req.get("text", ""),
                        description=exam.get("notes", ""), priority=int(priority),
                        important=bool(req.get("important")), completed_at=None,
                        status="done" if req.get("is_done") else "todo",
                        deadline=req.get("deadline"), mark_id=req.get("mark_id"),
                        planned_date=req.get("planned_date")))
                    existing.add(uid)
        for subject in self.subjects():
            sid = subject["id"]
            prior = [e for e in legacy if e.get("subject_id")==sid]
            subject.setdefault("passed", bool(prior) and all(e.get("status")=="passed" for e in prior)
                               and self.ready(sid))
        self._data["version"] = 5

        # Метки
        for m in self._data["marks"]:
            m.setdefault("name", "")
            m.setdefault("date", None)
            m.setdefault("description", "")

    def _schedule_save(self) -> None:
        self._save_timer.start()

    def _flush(self) -> None:
        if self.path.exists():
            backups = paths.backups_dir()
            stamp = now_iso().replace(":", "-")
            try:
                shutil.copy2(self.path, backups / f"data-{stamp}.json")
                all_bak = sorted(backups.glob("data-*.json"))
                for old in all_bak[:-5]:
                    old.unlink(missing_ok=True)
            except OSError:
                pass
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._data, ensure_ascii=False, indent=2),
                       encoding="utf-8")
        os.replace(tmp, self.path)

    def save_now(self) -> None:
        self._save_timer.stop()
        self._flush()

    # ─── Универсальные ───

    def _emit(self, entity: str, files=None) -> None:
        if self._data!=self._snapshot or files:
            self._past.append((self._snapshot,files))
            self._future.clear()
            self._snapshot = deepcopy(self._data)
        self._schedule_save()
        if getattr(self,"_reopened",False):
            self._reopened = False
            self.changed.emit("subjects")
        self.changed.emit(entity)

    def _apply(self,data,files):
        previous = self._data
        if files:
            files.swap()
        self._data = deepcopy(data)
        try:
            self.save_now()
        except Exception:
            self._data = previous
            if files:
                files.swap()
            self._schedule_save()
            raise

    def _step(self,source,target):
        if not source:
            return False
        state,files = source[-1]
        self._apply(state,files)
        source.pop()
        target.append((self._snapshot,files))
        self._snapshot = state
        self.changed.emit("*")
        return True

    def undo(self):
        return self._step(self._past,self._future)

    def redo(self):
        return self._step(self._future,self._past)

    def backup_semester(self,label=""):
        return semesters.archive(self._data,label)

    def replace_semester(self,archive=None):
        files = semesters.SemesterFiles()
        state = semesters.unpack(archive,files.folder) if archive else deepcopy(_DEFAULT_DATA)
        backup = self.backup_semester("Перед восстановлением" if archive else "Перед очисткой")
        self._apply(state,files)
        self._emit("*",files)
        return backup

    def _list(self, entity: str) -> list[dict]:
        return self._data.setdefault(entity, [])

    def _find(self, entity: str, item_id: str) -> Optional[dict]:
        for it in self._list(entity):
            if it["id"] == item_id:
                return it
        return None

    def _add(self, entity: str, prefix: str, **fields) -> dict:
        item = {"id": new_id(prefix), **fields}
        self._list(entity).append(item)
        self._emit(entity)
        return item

    def _update(self, entity: str, item_id: str, **fields) -> Optional[dict]:
        it = self._find(entity, item_id)
        if it is None:
            return None
        it.update(fields)
        self._emit(entity)
        return it

    def _delete(self, entity: str, item_id: str) -> bool:
        lst = self._list(entity)
        for i, it in enumerate(lst):
            if it["id"] == item_id:
                lst.pop(i)
                self._emit(entity)
                return True
        return False

    # ─── Subjects ───

    def subjects(self) -> list[dict]:
        return self._list("subjects")

    def subject_by_id(self, sid: str | None) -> Optional[dict]:
        if not sid: return None
        return self._find("subjects", sid)

    def add_subject(self, name: str, exam_date: str | None = None,
                    color: str = "#4A90E2",
                    assessment_type: str = "exam", custom_color: bool = False) -> dict:
        return self._add("subjects", "s", name=name, exam_date=exam_date, passed=False,
                         color=color, assessment_type=assessment_type, custom_color=custom_color)

    def update_subject(self, sid: str, **fields) -> Optional[dict]:
        return self._update("subjects", sid, **fields)

    def delete_subject(self, sid: str) -> None:
        self.subjects()[:] = [s for s in self.subjects() if s["id"]!=sid]
        for entity in ("tasks", "materials", "files"):
            for it in self._list(entity):
                if it.get("subject_id") == sid:
                    it["subject_id"] = None
        self._emit("*")

    def subject_assessment(self, sid: str | None) -> str:
        subj = self.subject_by_id(sid)
        return (subj or {}).get("assessment_type", "other") or "other"

    # ─── Marks (бывшие «отметки») ───

    def marks(self) -> list[dict]:
        return self._list("marks")

    def mark_by_id(self, mid: str | None) -> Optional[dict]:
        if not mid: return None
        return self._find("marks", mid)

    def add_mark(self, name: str, date: str | None, description: str = "") -> dict:
        return self._add("marks", "tm", name=name, date=date, description=description)

    def update_mark(self, mid: str, **fields) -> Optional[dict]:
        it = self._find("marks", mid)
        if it is None:
            return None
        it.update(fields)
        self._emit("marks")
        self._emit("tasks")
        return it

    def delete_mark(self, mid: str) -> bool:
        mark = self.mark_by_id(mid)
        if mark is None:
            return False
        frozen = mark.get("date")  # YYYY-MM-DD или None
        for t in self._list("tasks"):
            if t.get("mark_id") == mid:
                t["mark_id"] = None
                if frozen and not t.get("deadline"):
                    t["deadline"] = frozen
        ok = self._delete("marks", mid)
        self._emit("tasks")
        return ok

    # ─── Резолвинг дедлайна ───

    def resolve_deadline(self, item: dict) -> Optional[str]:
        """Возвращает ISO 'YYYY-MM-DDTHH:MM:SS'. Время всегда 00:00:00 —
        т.е. дедлайн наступает в полночь указанного дня."""
        mid = item.get("mark_id")
        if mid:
            mark = self.mark_by_id(mid)
            if mark and mark.get("date"):
                d = mark["date"]
                return d if len(d) > 10 else f"{d}T00:00:00"

        d = item.get("deadline") or item.get("end_date") or item.get("planned_date")
        if not d:
            return None
        return d if len(d) > 10 else f"{d}T00:00:00"

    # ─── Tasks ───

    def tasks(self) -> list[dict]:
        return self._list("tasks")

    def add_task(self, **fields) -> dict:
        fields.setdefault("status", "todo")
        fields.setdefault("completed_at", now_iso() if fields["status"] == "done" else None)
        fields.setdefault("priority", DEFAULT_TASK_PRIORITY)
        fields.setdefault("deadline", None)
        fields.setdefault("mark_id", None)
        fields.setdefault("important", False)
        fields.setdefault("created_at", now_iso())
        self._reopen_if_needed(fields)
        return self._add("tasks", "t", **fields)

    def update_task(self, tid: str, **fields) -> Optional[dict]:
        current = self._find("tasks", tid)
        if current:
            if "status" in fields and fields["status"] != current["status"]:
                fields["completed_at"] = now_iso() if fields["status"] == "done" else None
            self._reopen_if_needed({**current, **fields})
        return self._update("tasks", tid, **fields)

    def delete_task(self, tid: str) -> bool:
        return self._delete("tasks", tid)

    def delete_completed(self, ids):
        tasks = self.tasks()
        keep = [t for t in tasks if t["id"] not in ids or t["status"] != "done"]
        if len(keep) != len(tasks):
            tasks[:] = keep
            self._emit("tasks")

    def all_tasks(self) -> list[dict]:
        return [dict(t, _kind="task", _resolved_deadline=self.resolve_deadline(t),
                     _assessment=self.subject_assessment(t.get("subject_id")))
                for t in self.tasks()]

    def change_entry(self, entry: dict, **fields) -> None:
        self.update_task(entry["id"], **fields)

    def ready(self, sid):
        return all(t.get("status") == "done" for t in self.tasks() if t.get("subject_id") == sid)

    def set_passed(self, sid, passed, finish_tasks=False):
        subject = self.subject_by_id(sid)
        if not subject:
            return False
        if passed and subject["assessment_type"]=="exam" and not subject.get("exam_date"):
            return False
        if passed and not self.ready(sid):
            if not finish_tasks:
                return False
            for task in self.tasks():
                if task.get("subject_id")==sid and task["status"]!="done":
                    task.update(status="done",completed_at=now_iso())
        self.update_subject(sid, passed=passed, passed_at=now_iso() if passed else None)
        return True

    def _reopen_if_needed(self, task):
        subject = self.subject_by_id(task.get("subject_id"))
        if subject and subject.get("passed") and task.get("status") != "done":
            subject.update(passed=False, passed_at=None)
            self._reopened = True

    # ─── Materials ───

    def materials(self) -> list[dict]:
        return self._list("materials")

    def add_material(self, **fields) -> dict:
        fields.setdefault("created_at", now_iso())
        fields.setdefault("tags", [])
        return self._add("materials", "m", **fields)

    def update_material(self, mid: str, **fields) -> Optional[dict]:
        return self._update("materials", mid, **fields)

    def delete_material(self, mid: str) -> bool:
        return self._delete("materials", mid)

    # ─── Files ───

    def files(self) -> list[dict]:
        return self._list("files")

    def add_file(self, **fields) -> dict:
        fields.setdefault("added_at", now_iso())
        item = {"id":new_id("f"),**fields}
        path = semesters.attachment(item["rel_path"])
        self.files().append(item)
        self._emit("files",semesters.FileMove(path) if path.is_file() else None)
        return item

    def update_file(self, fid: str, **fields) -> Optional[dict]:
        current = self._find("files",fid)
        if current is None:
            return None
        move = None
        if "rel_path" in fields and fields["rel_path"]!=current["rel_path"]:
            move = semesters.FileMove(semesters.attachment(current["rel_path"]),
                                      semesters.attachment(fields["rel_path"]))
            move.swap()
        current.update(fields)
        self._emit("files",move)
        return current

    def delete_file(self, fid: str) -> bool:
        item = self._find("files",fid)
        if item is None:
            return False
        path = semesters.attachment(item["rel_path"])
        move = None
        if path.is_file():
            move = semesters.FileMove(path)
            move.swap()
        self.files().remove(item)
        self._emit("files",move)
        return True

    # ─── Import / Export ───

    def export_to(self, target: Path) -> None:
        target.write_text(json.dumps(self._data, ensure_ascii=False, indent=2),
                          encoding="utf-8")

    def import_from(self, source: Path) -> None:
        raw = json.loads(source.read_text(encoding="utf-8"))
        self._data = {**deepcopy(_DEFAULT_DATA), **raw}
        self._migrate()
        self._emit("*")

    # ─── Поиск ───

    def search(self, query: str) -> list[dict]:
        q = query.strip().lower()
        if not q: return []
        res: list[dict] = []
        for s in self._data["subjects"]:
            if q in s["name"].lower():
                res.append({"kind": "subject", "id": s["id"],
                            "title": s["name"], "subtitle": "Предмет"})
        for t in self.all_tasks():
            hay = f"{t.get('title','')} {t.get('description','')}".lower()
            if q in hay:
                kind = "task"
                res.append({"kind": kind, "id": t["id"],
                            "title": t.get("title", ""),
                            "subtitle": "Задача"})
        for m in self._data["materials"]:
            hay = f"{m.get('title','')} {m.get('description','')} {m.get('url','')}".lower()
            if q in hay or q in " ".join(m.get("tags",[])).lower():
                res.append({"kind": "material", "id": m["id"],
                            "title": m.get("title", ""), "subtitle": "Материал"})
        for f in self.files():
            if q in " ".join((f["original_name"],f.get("description") or ""," ".join(f.get("tags",[])))).lower():
                res.append(dict(kind="file",id=f["id"],title=f["original_name"],subtitle="Файл"))
        for tm in self._data["marks"]:
            if q in (tm.get("name","")+" "+(tm.get("description") or "")).lower():
                res.append({"kind": "mark", "id": tm["id"],
                            "title": tm.get("name", ""), "subtitle": "Метка"})
        return res