import tempfile
import json
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from PyQt6.QtCore import QCoreApplication
from app.datastore import DataStore
from app.utils.planning import entries, schedule, on_day, move, date_range
from app.widgets.month import lanes,calendar_weeks,elapsed_days,title_lines
from app.utils.planning import calendar_order,effective_important


class CardTitleTests(unittest.TestCase):
    def test_title_fits_exactly(self):
        self.assertEqual(title_lines("ДЗ МИТМ",7,len),("ДЗ МИТМ",""))

    def test_no_midword_break(self):
        self.assertEqual(title_lines("Программирование",5,len),("Программирование",""))
        self.assertEqual(title_lines("Лаба-номер-один отчёт",8,len),("Лаба-номер-один отчёт",""))

    def test_break_after_last_complete_word(self):
        self.assertEqual(title_lines("ДЗ программирование",12,len),("ДЗ","программирование"))
        self.assertEqual(title_lines("Раз два три четыре",7,len),("Раз два","три четыре"))


class CalendarTimeTests(unittest.TestCase):
    def test_partial_day_across_year(self):
        monday = date(2026,12,28)
        self.assertEqual(elapsed_days(monday,datetime(2026,12,28)),0)
        self.assertEqual(elapsed_days(monday,datetime(2027,1,1,12)),4.5)
        self.assertAlmostEqual(elapsed_days(monday,datetime(2027,1,3,23,59)),7-1/1440)

    def test_only_elapsed_weeks_are_dimmed(self):
        now = datetime(2026,12,15,6,30)
        self.assertEqual(elapsed_days(date(2026,12,7),now),7)
        self.assertEqual(elapsed_days(date(2026,12,21),now),0)


class PlanningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QCoreApplication.instance() or QCoreApplication([])

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        data = patch("app.utils.paths.app_data_dir", return_value=Path(tmp.name))
        data.start()
        self.addCleanup(data.stop)
        self.store = DataStore()
        self.today = date.today()
        self.tomorrow = self.today + timedelta(days=1)
        self.yesterday = self.today - timedelta(days=1)

    def entry(self):
        return next(entries(self.store))

    def test_planning_later_does_not_hide_missed_deadline(self):
        self.store.add_task(title="Отчёт", deadline=self.yesterday.isoformat())
        self.store.change_entry(self.entry(), planned_date=self.tomorrow.isoformat())
        self.assertTrue(self.entry()["late"])
        self.assertEqual(self.entry()["day"], self.tomorrow)
        self.assertEqual(self.entry()["due"], self.yesterday)
        self.store.change_entry(self.entry(), status="done")
        self.assertFalse(self.entry()["late"])
        self.store.change_entry(self.entry(), status="todo")
        self.assertTrue(self.entry()["late"])

    def test_legacy_requirements_migrate_once(self):
        raw = dict(version=4, subjects=[dict(id="s",name="Тест",assessment_type="credit")],
                   tasks=[dict(id="t",title="Проект",subject_id="s")],
                   exams=[dict(id="e",subject_id="s",status="passed",
                               requirements=[dict(id="r",text="КР",mark_id="m",is_done=True)])],
                   marks=[dict(id="m",name="Сессия",date=self.today.isoformat())])
        self.store.path.write_text(json.dumps(raw))
        self.store.load()
        self.assertEqual(len(self.store.tasks()),2)
        self.assertFalse(self.store.set_passed("s",True))
        self.assertFalse(self.store.subjects()[0]["passed"])
        self.store.update_task("t",status="done")
        self.assertFalse(self.store.subjects()[0]["passed"])
        self.assertTrue(self.store.set_passed("s",True))
        self.store.save_now()
        self.store = DataStore()
        self.assertEqual(len(self.store.tasks()),2)
        self.assertTrue(all(t["closed"] for t in entries(self.store)))
        self.store.update_mark("m",date=self.tomorrow.isoformat())
        self.assertEqual(list(entries(self.store))[1]["day"],self.tomorrow)

    def test_exam_requires_date_and_explicit_pass(self):
        s = self.store.add_subject("Материаловедение")
        self.assertFalse(self.store.set_passed(s["id"],True))
        self.store.update_subject(s["id"],exam_date=self.today.isoformat())
        self.assertFalse(s["passed"])
        self.assertTrue(self.store.set_passed(s["id"],True))
        self.assertTrue(self.store.set_passed(s["id"],False))

    def test_sparse_move_preserves_gaps_and_mark(self):
        m = self.store.add_mark("Сессия",self.tomorrow.isoformat())
        self.store.add_task(title="Проект",mark_id=m["id"],
                            **schedule([self.yesterday,self.tomorrow]))
        self.assertFalse(on_day(self.entry(),self.today))
        move(self.store,self.entry(),self.today)
        self.assertEqual(self.entry()["dates"],{self.today,self.tomorrow+timedelta(days=1)})
        self.assertEqual(self.entry()["due"],self.tomorrow)
        self.assertFalse(on_day(self.entry(),self.tomorrow))

    def test_overlapping_week_spans_have_distinct_lanes(self):
        week = [self.today+timedelta(days=i) for i in range(7)]
        self.store.add_task(title="A",**schedule(date_range(week[1],week[4])))
        self.store.add_task(title="B",**schedule([week[3],week[5]]))
        layout = [(a,b,i) for a,b,i,t in lanes(week,entries(self.store))]
        self.assertEqual(layout,[(1,4,0),(3,3,1),(5,5,0)])

    def test_calendar_keeps_long_tasks_first_and_date_windows_overlap(self):
        first = date(2026,12,30)
        initial = calendar_weeks(first,3)
        following = calendar_weeks(first+timedelta(days=7),3)
        self.assertEqual(initial[0][0],date(2026,12,28))
        self.assertEqual(initial[1:],following[:-1])
        self.store.add_task(title="A",important=True,**schedule([first]))
        self.store.add_task(title="B",**schedule(initial[0]))
        self.assertEqual(sorted(entries(self.store),key=calendar_order)[0]["title"],"B")

    def test_fire_uses_deadline_and_does_not_change_manual_priority(self):
        task = self.store.add_task(title="A",deadline=(self.today+timedelta(days=3)).isoformat(),
                                   **schedule([self.today]))
        self.assertFalse(effective_important(self.entry()))
        self.store.update_task(task["id"],deadline=(self.today+timedelta(days=2)).isoformat())
        self.assertTrue(self.entry()["hot"])
        self.assertTrue(effective_important(self.entry()))
        self.assertFalse(task["important"])

    def test_batch_completion_requires_explicit_choice(self):
        subject = self.store.add_subject("Геометрия",assessment_type="credit")
        sid = subject["id"]
        task = self.store.add_task(title="A",subject_id=sid,status="in_progress")
        self.assertFalse(self.store.set_passed(sid,True))
        self.assertEqual(task["status"],"in_progress")
        self.assertTrue(self.store.set_passed(sid,True,finish_tasks=True))
        self.assertTrue(self.entry()["done"])
        self.assertTrue(self.entry()["closed"])

    def test_year_boundary_in_week_and_title(self):
        from app.utils.planning import period_title, short_date
        week = calendar_weeks(date(2026,12,31),1)[0]
        self.assertEqual(period_title(week[0],week[-1]),"28 декабря 2026 — 3 января 2027")
        later = date(self.today.year+1,1,1)
        self.assertIn(str(later.year),short_date(later))

    def test_filters_combine_status_marker_priority_and_notes(self):
        from app.widgets.task_filters import matches
        task = self.store.add_task(title="A",description="Материалы",priority=9,
                                   status="in_progress",deadline=self.tomorrow.isoformat())
        t = self.entry()
        self.assertTrue(matches(t,dict(status="open",flag="hot",priority="high",notes="yes")))
        self.assertTrue(matches(t,dict(status="started",flag="important",priority="9")))
        for key,value in (("status","idle"),("flag","star"),("priority","8"),("notes","no")):
            self.assertFalse(matches(t,{key:value}))
        self.store.update_task(task["id"],status="done")
        self.assertFalse(matches(self.entry(),dict(status="open")))
        self.assertTrue(matches(self.entry(),dict(status="done",flag="not_hot")))

    def test_clear_completed_rechecks_status_and_limits_scope(self):
        ids = [self.store.add_task(title=str(i),status="done")["id"] for i in range(4)]
        self.store.update_task(ids[1],status="in_progress")
        self.store.update_task(ids[2],status="todo")
        events = []
        self.store.changed.connect(events.append)
        self.store.delete_completed(set(ids[:3]))
        self.assertEqual(events,["tasks"])
        self.assertEqual([t["id"] for t in self.store.tasks()],ids[1:])

    def test_persist_view_preferences(self):
        from app.utils.preferences import load_settings, save_settings
        prefs = load_settings()
        prefs.update(calendar_split=.39,calendar_filters={"flag":"hot"},
                     tasks_filters={"status":"open"},calendar_weeks=3)
        save_settings(prefs)
        self.assertEqual(prefs,load_settings())

    def test_queue_order_and_overdue_fire(self):
        from app.utils.planning import queue_order
        from app.widgets.task_filters import matches
        for title, offset, important in (("normal",4,False),("star",7,True),
                                         ("hot",2,False),("late",-7,False)):
            self.store.add_task(title=title,status="in_progress",important=important,
                                deadline=(self.today+timedelta(days=offset)).isoformat())
        rows = sorted(entries(self.store),key=queue_order)
        self.assertEqual([t["title"] for t in rows],["late","hot","star","normal"])
        self.assertTrue(matches(rows[0],{"flag":"hot"}))
        self.assertTrue(matches(rows[0],{"flag":"late"}))
        self.store.update_task(rows[0]["id"],status="done")
        self.assertFalse(any(t["hot"] for t in entries(self.store) if t["done"]))

    def test_resize_preserves_gaps_and_fixed_deadline(self):
        from app.utils.planning import resize_days
        start = date(2026,12,30)
        end = date(2027,1,3)
        self.store.add_task(title="A",deadline=end.isoformat(),**schedule([start,end]))
        self.store.change_entry(self.entry(),**resize_days(self.entry(),"right",date(2027,1,5)))
        self.assertEqual(self.entry()["dates"],{start,end,date(2027,1,4),date(2027,1,5)})
        self.assertEqual(self.entry()["due"],end)
        self.store.change_entry(self.entry(),**resize_days(self.entry(),"left",date(2027,1,8)))
        self.assertEqual(self.entry()["day"],date(2027,1,5))
        self.assertEqual(self.entry()["day"],self.entry()["end"])

    def test_move_body_and_return_from_active_queue(self):
        self.store.add_task(title="A",status="in_progress",**schedule([self.today,self.tomorrow]))
        move(self.store,self.entry(),self.today,self.tomorrow)
        self.assertEqual(self.entry()["status"],"in_progress")
        self.assertEqual(self.entry()["day"],self.yesterday)
        move(self.store,self.entry(),self.today,return_to_plan=True)
        self.assertEqual(self.entry()["status"],"todo")
        self.assertEqual(self.entry()["end"],self.tomorrow)

    def test_search_across_links_files_and_marks(self):
        self.store.add_material(title="Лекция",url="https://example.org",tags=["матан"])
        self.store.add_file(original_name="Матан.pdf",rel_path="demo.pdf")
        self.store.add_mark(name="Экзамен",date=None,description="Матан")
        self.assertCountEqual([r["kind"] for r in self.store.search("МАТАН")],["file","material","mark"])

    def test_selected_ranges_only_round_real_endpoints(self):
        from app.widgets.month import week_ranges
        a,b = calendar_weeks(date(2026,12,28),2)
        days = date_range(a[4],b[1]) | {b[3]}
        self.assertEqual(list(week_ranges(a,days)),[(4,6,True,False)])
        self.assertEqual(list(week_ranges(b,days)),[(0,1,False,True),(3,3,True,True)])

    def test_atomic_history_and_branch(self):
        s = self.store.add_subject("A",assessment_type="credit")
        item = self.store.add_task(title="B",subject_id=s["id"])
        self.store.set_passed(s["id"],True,finish_tasks=True)
        self.store.delete_subject(s["id"])
        self.assertTrue(self.store.undo())
        self.assertTrue(self.entry()["closed"])
        self.assertTrue(self.store.undo())
        self.assertFalse(self.entry()["closed"])
        self.assertFalse(self.entry()["done"])
        self.assertTrue(self.store.redo())
        self.store.update_task(item["id"],status="in_progress")
        self.assertFalse(self.store.redo())
        self.store.undo()
        self.assertTrue(self.entry()["closed"])
        self.assertTrue(self.entry()["done"])

    def test_semester_roundtrip_with_file_and_undo(self):
        from app.utils import paths
        from app.services import semesters
        p = paths.files_dir()/"данные.txt"
        p.write_bytes(b"first")
        self.store.add_file(original_name=p.name,rel_path=p.name)
        self.store.add_task(title="A")
        archive = self.store.replace_semester()
        self.assertTrue(archive.exists())
        self.assertFalse(p.exists())
        self.assertFalse(self.store.tasks())
        p.write_bytes(b"second")
        self.store.add_file(original_name=p.name,rel_path=p.name)
        self.store.add_task(title="B")
        self.store.replace_semester(archive)
        self.assertEqual(p.read_bytes(),b"first")
        self.assertEqual(self.entry()["title"],"A")
        self.store.undo()
        self.assertEqual(p.read_bytes(),b"second")
        self.assertEqual(self.entry()["title"],"B")
        self.store.redo()
        self.assertEqual(p.read_bytes(),b"first")
        self.assertEqual(len(list(semesters.directory().glob("*.zip"))),2)
        self.assertEqual(DataStore().tasks(),self.store.tasks())

    def test_cancel_clear_on_missing_file(self):
        self.store.add_file(original_name="a.pdf",rel_path="b.pdf")
        self.store.add_task(title="Сохранить")
        with self.assertRaises(ValueError):
            self.store.replace_semester()
        self.assertEqual(self.entry()["title"],"Сохранить")
        self.assertEqual(len(self.store.files()),1)

    def test_file_history(self):
        from app.utils import paths
        src = paths.files_dir()/"first.txt"
        dst = paths.files_dir()/"next.txt"
        src.write_bytes(b"test")
        file = self.store.add_file(original_name=src.name,rel_path=src.name)
        self.store.update_file(file["id"],rel_path=dst.name)
        self.assertTrue(dst.exists())
        self.store.delete_file(file["id"])
        self.assertFalse(dst.exists())
        self.store.undo()
        self.assertEqual(dst.read_bytes(),b"test")
        self.store.undo()
        self.assertTrue(src.exists())
        self.store.undo()
        self.assertFalse(src.exists())
        self.store.redo()
        self.assertEqual(src.read_bytes(),b"test")

    def test_palette_contrast_and_suggestions(self):
        from app.utils.palette import contrast,tone,suggest,separation
        from app.utils.theme import SUBJECTS
        colors = list(SUBJECTS)
        for i in range(5):
            color = suggest(colors,"#387df4")
            self.assertNotIn(color,colors)
            self.assertGreater(min(separation(other,color) for other in colors),.025)
            colors.append(color)
        for dark,bg in ((True,"#19191d"),(False,"#ffffff")):
            for color in colors+["#000000","#ffffff","#888888"]:
                self.assertGreaterEqual(contrast(tone(color,dark),bg),4.5)

