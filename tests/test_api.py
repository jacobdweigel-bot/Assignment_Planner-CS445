import http.client
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from planner.server import make_server


class APITests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.server = make_server(Path(self.temp.name) / "api.db", port=0)
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
        self.thread.start()
        self.addCleanup(self.cleanup_server)

    def cleanup_server(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3)
        self.temp.cleanup()

    def request(self, method, path, data=None, headers=None, raw=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=5)
        body = raw if raw is not None else json.dumps(data) if data is not None else None
        request_headers = {"Content-Type": "application/json"} if data is not None else {}
        request_headers.update(headers or {})
        try:
            conn.request(method, path, body=body, headers=request_headers)
            response = conn.getresponse()
            result = response.read()
            if response.getheader("Content-Type", "").startswith("application/json"):
                result = json.loads(result)
            return response.status, result, dict(response.getheaders())
        finally:
            conn.close()

    def test_full_course_and_assignment_workflow(self):
        status, course, _ = self.request("POST", "/api/courses", {"name": "Software Engineering", "code": "CS 445"})
        self.assertEqual(status, 201)
        status, item, _ = self.request("POST", "/api/assignments", {
            "title": "First sprint", "course_id": course["id"], "due_date": "2026-11-01", "priority": "high"
        })
        self.assertEqual(status, 201)
        status, updated, _ = self.request("PATCH", f"/api/assignments/{item['id']}", {"completed": True})
        self.assertEqual(status, 200)
        self.assertTrue(updated["completed"])
        self.assertEqual(updated["title"], "First sprint")
        self.assertEqual(self.request("DELETE", f"/api/courses/{course['id']}")[0], 400)
        self.assertEqual(self.request("DELETE", f"/api/assignments/{item['id']}")[0], 200)
        self.assertEqual(self.request("DELETE", f"/api/courses/{course['id']}")[0], 200)
        self.assertEqual(self.request("GET", "/api/state")[1], {"courses": [], "assignments": []})

    def test_invalid_json_and_non_object_bodies(self):
        for raw in ['{"name":', '[]', 'null', '"hello"']:
            with self.subTest(raw=raw):
                status, result, _ = self.request("POST", "/api/courses", raw=raw, headers={"Content-Type": "application/json"})
                self.assertEqual(status, 400)
                self.assertIn("error", result)

    def test_wrong_content_type_and_oversized_body(self):
        self.assertEqual(self.request("POST", "/api/courses", raw="name=test")[0], 415)
        self.assertEqual(self.request("POST", "/api/courses", raw="x" * 32769,
                                      headers={"Content-Type": "application/json"})[0], 413)

    def test_foreign_origins_and_hosts_cannot_modify_data(self):
        data = {"name": "Course", "code": "CS"}
        for headers in [{"Origin": "https://example.com"}, {"Origin": "null"},
                        {"Host": "evil.example"}, {"Sec-Fetch-Site": "cross-site"}]:
            with self.subTest(headers=headers):
                self.assertEqual(self.request("POST", "/api/courses", data, headers=headers)[0], 403)
        self.assertEqual(self.request("GET", "/api/state")[1]["courses"], [])
        origin = f"http://127.0.0.1:{self.server.server_port}"
        self.assertEqual(self.request("POST", "/api/courses", data, headers={"Origin": origin})[0], 201)

    def test_static_assets_and_security_headers(self):
        for path in ["/", "/styles.css", "/app.js", "/model.mjs", "/favicon.svg"]:
            with self.subTest(path=path):
                status, body, headers = self.request("GET", path)
                self.assertEqual(status, 200)
                self.assertTrue(body)
                self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
                self.assertIn("script-src 'self'", headers["Content-Security-Policy"])
        for path in ["/../storage.py", "/%2e%2e/server.py", "/data/planner.db", "/api/nope"]:
            with self.subTest(path=path):
                self.assertEqual(self.request("GET", path)[0], 404)

    def test_not_found_and_method_mismatch(self):
        self.assertEqual(self.request("PATCH", "/api/assignments/999", {"completed": True})[0], 404)
        self.assertEqual(self.request("DELETE", "/api/courses/999")[0], 404)
        self.assertEqual(self.request("POST", "/api/courses/1", {})[0], 405)

    def test_demo_endpoint_populates_only_empty_planner(self):
        self.assertEqual(self.request("GET", "/api/state")[1]["courses"], [])
        status, result, _ = self.request("POST", "/api/demo", {})
        self.assertEqual(status, 201)
        self.assertEqual(len(result["assignments"]), 8)
        self.assertEqual(self.request("POST", "/api/demo", {})[0], 400)


if __name__ == "__main__":
    unittest.main()
