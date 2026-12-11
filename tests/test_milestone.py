"""Testing milestone: real storage and in-memory HTTP-handler checks."""
import io, json, sys, tempfile, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from planner.storage import Store, ValidationError, clean_text
from planner.server import make_server

class MilestoneTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'test.db'; self.store = Store(self.path)
        self.course = self.store.save_course({'name':'Software Engineering','code':'CS445'})
        self.draft = dict(course_id=self.course['id'], title='A', due_date='2026-12-09')
    def test_TC01_TC02_course_names(self):
        good, bad = dict(name='Algorithms',code='CS350'), dict(name=' ',code='CS350') # Arrange
        saved = self.store.save_course(good) # Act
        self.assertEqual(saved['name'], 'Algorithms') # Assert
        with self.assertRaises(ValidationError): self.store.save_course(bad)
        self.assertEqual(len(self.store.snapshot()['courses']), 2)
    def test_TC03_TC06_title_boundaries(self):
        cases = [(0,False),(1,True),(140,True),(141,False)] # Arrange
        for size, valid in cases:
            with self.subTest(size=size):
                data = dict(self.draft, title='A'*size) # Arrange
                if valid:
                    saved = self.store.save_assignment(data) # Act
                    self.assertEqual(len(saved['title']), size) # Assert
                else:
                    before = self.store.snapshot() # Arrange
                    with self.assertRaises(ValidationError): self.store.save_assignment(data) # Act/Assert
                    self.assertEqual(self.store.snapshot(), before)
    def test_WB1_nontext_title(self):
        value = None # Arrange
        with self.assertRaisesRegex(ValidationError, 'must be text'): # Assert
            clean_text(value, 'Assignment title', 140) # Act
    def test_TC07_blank_date_handler(self):
        body = json.dumps(dict(self.draft, due_date='')).encode() # Arrange
        head = f'POST /api/assignments HTTP/1.1\r\nHost: 127.0.0.1:8000\r\nContent-Type: application/json\r\nContent-Length: {len(body)}\r\n\r\n'
        output = io.BytesIO(); raw = head.encode()+body
        sock = SimpleNamespace(makefile=lambda *a:io.BytesIO(raw), sendall=output.write)
        with patch('planner.server.ThreadingHTTPServer', side_effect=lambda addr, cls:SimpleNamespace(RequestHandlerClass=cls, server_port=8000)):
            server = make_server(self.path)
        server.RequestHandlerClass(sock, ('127.0.0.1',1), server) # Act
        result = output.getvalue(); self.assertIn(b'400 Bad Request', result) # Assert
        self.assertIn(b'Choose a valid due date (YYYY-MM-DD).', result)
        self.assertEqual(self.store.snapshot()['assignments'], [])
    def test_TC08_TC09_complete_and_reopen(self):
        item = self.store.save_assignment(self.draft) # Arrange
        for flag in (True,False):
            saved = self.store.save_assignment({'completed':flag}, item['id']) # Act
            self.assertIs(saved['completed'], flag) # Assert
            self.assertEqual(saved['title'], item['title'])
    def test_TC10_restart_preserves_all_fields(self):
        item = self.store.save_assignment(dict(self.draft,priority='high',notes='Keep me')) # Arrange
        self.store.save_assignment({'completed':True}, item['id'])
        expected = self.store.snapshot()
        for _ in range(10):
            actual = Store(self.path).snapshot() # Act: every connection is closed between calls
            self.assertEqual(actual, expected) # Assert: every field, not just row counts

if __name__ == '__main__': unittest.main(verbosity=2)
