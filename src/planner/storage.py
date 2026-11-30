"""SQLite persistence and validation, independent of HTTP and presentation."""

import re
import sqlite3
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path


class ValidationError(ValueError):
    pass


class NotFoundError(LookupError):
    pass


def clean_text(value, label, limit, required=True):
    if not isinstance(value, str):
        raise ValidationError(f"{label} must be text.")
    value = value.strip()
    if (required and not value) or len(value) > limit:
        raise ValidationError(f"{label} must contain {'1' if required else '0'}–{limit} characters.")
    return value


def positive_id(value, label="ID"):
    if type(value) is not int or value < 1:
        raise ValidationError(f"{label} must be a positive integer.")
    return value


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS courses (
                    id INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    code TEXT NOT NULL,
                    color TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS assignments (
                    id INTEGER PRIMARY KEY,
                    course_id INTEGER NOT NULL REFERENCES courses(id) ON DELETE RESTRICT,
                    title TEXT NOT NULL,
                    due_date TEXT NOT NULL,
                    priority TEXT NOT NULL CHECK(priority IN ('low', 'medium', 'high')),
                    notes TEXT NOT NULL DEFAULT '',
                    completed INTEGER NOT NULL DEFAULT 0 CHECK(completed IN (0, 1))
                );
                CREATE INDEX IF NOT EXISTS assignments_due ON assignments(due_date);
            """)

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        try:
            with db:
                yield db
        finally:
            db.close()

    def snapshot(self):
        with self.connect() as db:
            courses = [dict(row) for row in db.execute("SELECT * FROM courses ORDER BY code, id")]
            assignments = [self.assignment(row) for row in db.execute(
                "SELECT * FROM assignments ORDER BY due_date, id"
            )]
        return {"courses": courses, "assignments": assignments}

    @staticmethod
    def assignment(row):
        item = dict(row)
        item["completed"] = bool(item["completed"])
        return item

    @staticmethod
    def course_values(data):
        name = clean_text(data.get("name"), "Course name", 80)
        code = clean_text(data.get("code"), "Course code", 20)
        color = data.get("color", "#7962E8")
        if not isinstance(color, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
            raise ValidationError("Choose a valid six-digit course color.")
        return name, code, color

    def save_course(self, data, item_id=None):
        values = self.course_values(data)
        with self.connect() as db:
            if item_id is None:
                item_id = db.execute(
                    "INSERT INTO courses(name, code, color) VALUES (?, ?, ?)", values
                ).lastrowid
            else:
                if not db.execute("UPDATE courses SET name=?, code=?, color=? WHERE id=?",
                                  (*values, item_id)).rowcount:
                    raise NotFoundError("Course not found.")
            return dict(db.execute("SELECT * FROM courses WHERE id=?", (item_id,)).fetchone())

    def save_assignment(self, data, item_id=None):
        with self.connect() as db:
            if item_id is not None:
                existing = db.execute("SELECT * FROM assignments WHERE id=?", (item_id,)).fetchone()
                if existing is None:
                    raise NotFoundError("Assignment not found.")
                data = {**self.assignment(existing), **data}
            title = clean_text(data.get("title"), "Assignment title", 140)
            course_id = positive_id(data.get("course_id"), "Course")
            due_date = data.get("due_date")
            try:
                if not isinstance(due_date, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", due_date):
                    raise ValueError
                date.fromisoformat(due_date)
            except ValueError:
                raise ValidationError("Choose a valid due date (YYYY-MM-DD).") from None
            priority = data.get("priority", "medium")
            if priority not in ("low", "medium", "high"):
                raise ValidationError("Priority must be low, medium, or high.")
            notes = clean_text(data.get("notes", ""), "Notes", 3000, required=False)
            completed = data.get("completed", False)
            if type(completed) is not bool:
                raise ValidationError("Completed must be true or false.")
            if not db.execute("SELECT id FROM courses WHERE id=?", (course_id,)).fetchone():
                raise ValidationError("Choose an existing course.")
            values = (course_id, title, due_date, priority, notes, int(completed))
            if item_id is None:
                item_id = db.execute("""INSERT INTO assignments
                    (course_id, title, due_date, priority, notes, completed)
                    VALUES (?, ?, ?, ?, ?, ?)""", values).lastrowid
            else:
                db.execute("""UPDATE assignments SET course_id=?, title=?, due_date=?,
                    priority=?, notes=?, completed=? WHERE id=?""", (*values, item_id))
            return self.assignment(db.execute("SELECT * FROM assignments WHERE id=?", (item_id,)).fetchone())

    def delete(self, collection, item_id):
        if collection not in ("courses", "assignments"):
            raise NotFoundError("Collection not found.")
        with self.connect() as db:
            try:
                deleted = db.execute(f"DELETE FROM {collection} WHERE id=?", (item_id,)).rowcount
            except sqlite3.IntegrityError:
                raise ValidationError("Move or delete this course's assignments before deleting the course.") from None
            if not deleted:
                raise NotFoundError("Item not found.")

    def seed_demo(self):
        """Opt-in sample data, inserted atomically and only into an empty planner."""
        today = date.today()
        with self.connect() as db:
            if db.execute("SELECT 1 FROM courses LIMIT 1").fetchone():
                raise ValidationError("Sample data can only be added to an empty planner.")
            courses = [
                ("Software Engineering", "CS 445", "#7962E8"),
                ("Linear Algebra", "MATH 240", "#D28A45"),
                ("Visual Communication", "ART 210", "#488C7A"),
                ("World Literature", "ENG 205", "#C66F8C"),
            ]
            ids = [db.execute("INSERT INTO courses(name, code, color) VALUES (?, ?, ?)", c).lastrowid
                   for c in courses]
            examples = [
                (0, "Assignment planner · project proposal", -1, "high", "Outline the problem, users, and core requirements.", False),
                (1, "Problem set 04: vector spaces", 0, "high", "Complete exercises 1–12 and show your work.", False),
                (0, "Sprint 1 · build the foundations", 1, "high", "Implement course and assignment management, then run tests.", False),
                (2, "Typography study", 2, "medium", "Explore three typographic directions for the poster.", False),
                (3, "Reading response: The Odyssey", 4, "medium", "A 500-word response with two textual references.", False),
                (1, "Quiz preparation", 6, "low", "Review eigenvalues and practice problems.", False),
                (0, "Set up project repository", -3, "medium", "", True),
                (2, "Collect visual references", -2, "low", "", True),
            ]
            db.executemany("""INSERT INTO assignments
                (course_id, title, due_date, priority, notes, completed) VALUES (?, ?, ?, ?, ?, ?)""",
                [(ids[c], title, (today + timedelta(days=offset)).isoformat(), p, notes, int(done))
                 for c, title, offset, p, notes, done in examples])
        return self.snapshot()
