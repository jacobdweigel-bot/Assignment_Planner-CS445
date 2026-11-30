import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from planner.storage import NotFoundError, Store, ValidationError


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "planner.db"
        self.store = Store(self.path)
        self.course = self.store.save_course({"name": "Software Engineering", "code": "CS 445"})

    def assignment(self, **changes):
        return self.store.save_assignment({
            "title": "Project proposal", "course_id": self.course["id"],
            "due_date": "2026-10-28", **changes,
        })

    def test_data_persists_when_store_reopens(self):
        item = self.assignment(notes="Plan the first sprint.")
        self.assertEqual(Store(self.path).snapshot()["assignments"], [item])
        self.assertIs(item["completed"], False)

    def test_partial_update_preserves_other_fields_and_completion(self):
        item = self.assignment(notes="Keep this note.", completed=True)
        updated = self.store.save_assignment({"title": "Revised proposal"}, item["id"])
        self.assertEqual(updated["notes"], "Keep this note.")
        self.assertTrue(updated["completed"])
        reopened = self.store.save_assignment({"completed": False}, item["id"])
        self.assertFalse(reopened["completed"])

    def test_invalid_assignment_data_never_writes(self):
        for change in [
            {"title": "  "}, {"title": "x" * 141}, {"notes": None},
            {"notes": "x" * 3001}, {"due_date": "2026-02-29"},
            {"due_date": "2026-2-1"}, {"due_date": "2026-10-28T12:00:00"},
            {"due_date": None}, {"course_id": 9999}, {"course_id": True},
            {"course_id": "1"}, {"priority": "urgent"}, {"priority": []},
            {"completed": 1}, {"completed": "false"},
        ]:
            with self.subTest(change=change), self.assertRaises(ValidationError):
                self.assignment(**change)
        self.assertEqual(self.store.snapshot()["assignments"], [])

    def test_patch_rejects_numeric_completion_without_modifying_assignment(self):
        item = self.assignment()
        with self.assertRaises(ValidationError):
            self.store.save_assignment({"completed": 1}, item["id"])
        self.assertEqual(self.store.snapshot()["assignments"], [item])

    def test_valid_leap_day_and_trimmed_text(self):
        item = self.assignment(title="  Read chapter 2  ", due_date="2028-02-29")
        self.assertEqual(item["title"], "Read chapter 2")

    def test_course_validation_and_edit(self):
        for data in [
            {"name": "", "code": "CS"}, {"name": "Course", "code": " "},
            {"name": "Course", "code": "CS", "color": "red"},
            {"name": "Course", "code": "CS", "color": "#fff;display:none"},
        ]:
            with self.subTest(data=data), self.assertRaises(ValidationError):
                self.store.save_course(data)
        result = self.store.save_course({"name": "Algorithms", "code": "CS 350", "color": "#ABCDEF"}, self.course["id"])
        self.assertEqual(result["code"], "CS 350")
        self.assertEqual(len(self.store.snapshot()["courses"]), 1)

    def test_course_deletion_protects_assignments(self):
        item = self.assignment()
        with self.assertRaises(ValidationError):
            self.store.delete("courses", self.course["id"])
        self.assertEqual(len(self.store.snapshot()["courses"]), 1)
        self.store.delete("assignments", item["id"])
        self.store.delete("courses", self.course["id"])
        self.assertEqual(self.store.snapshot(), {"courses": [], "assignments": []})

    def test_missing_items_report_not_found(self):
        with self.assertRaises(NotFoundError):
            self.store.save_assignment({"completed": True}, 999)
        with self.assertRaises(NotFoundError):
            self.store.save_course({"name": "Course", "code": "C"}, 999)
        with self.assertRaises(NotFoundError):
            self.store.delete("assignments", 999)

    def test_demo_is_opt_in_atomic_and_cannot_duplicate(self):
        self.store.delete("courses", self.course["id"])
        demo = self.store.seed_demo()
        self.assertEqual(len(demo["courses"]), 4)
        self.assertEqual(len(demo["assignments"]), 8)
        self.assertEqual(sum(a["completed"] for a in demo["assignments"]), 2)
        with self.assertRaises(ValidationError):
            self.store.seed_demo()
        self.assertEqual(self.store.snapshot(), demo)

    def test_sql_and_html_are_stored_as_plain_text(self):
        title = "<script>alert('hello')</script>'; DROP TABLE courses;--"
        item = self.assignment(title=title)
        self.assertEqual(item["title"], title)
        self.assertEqual(len(self.store.snapshot()["courses"]), 1)


if __name__ == "__main__":
    unittest.main()
