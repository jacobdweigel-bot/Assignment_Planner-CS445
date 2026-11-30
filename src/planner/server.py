"""Small, loopback-only HTTP server using the Python standard library."""

import argparse
import json
import logging
import re
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from .storage import NotFoundError, Store, ValidationError

STATIC = Path(__file__).parent / "static"
ASSETS = {"/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
          "/model.mjs": ("model.mjs", "text/javascript"),
          "/styles.css": ("styles.css", "text/css"), "/favicon.svg": ("favicon.svg", "image/svg+xml")}
MAX_BODY = 32_768


def make_server(database, port=8000):
    store = Store(database)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            logging.info("%s - %s", self.address_string(), format % args)

        def send_payload(self, status, payload, content_type="application/json; charset=utf-8"):
            body = json.dumps(payload).encode() if not isinstance(payload, bytes) else payload
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; "
                             "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
                             "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            self.end_headers()
            self.wfile.write(body)

        def dispatch(self):
            try:
                # Reject foreign Host headers to prevent DNS rebinding against this local service.
                allowed_hosts = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
                if self.headers.get("Host") not in allowed_hosts:
                    self.send_payload(403, {"error": "Use the local planner address."})
                    return
                path = urlsplit(self.path).path
                if self.command in ("POST", "PUT", "PATCH", "DELETE"):
                    origin = self.headers.get("Origin")
                    if origin is not None and origin not in {f"http://{host}" for host in allowed_hosts}:
                        self.send_payload(403, {"error": "Cross-origin changes are not allowed."})
                        return
                    if self.headers.get("Sec-Fetch-Site") == "cross-site":
                        self.send_payload(403, {"error": "Cross-site changes are not allowed."})
                        return
                if self.command == "GET":
                    if path == "/api/state":
                        self.send_payload(200, store.snapshot())
                    elif path in ASSETS:
                        filename, mime = ASSETS[path]
                        self.send_payload(200, (STATIC / filename).read_bytes(), f"{mime}; charset=utf-8")
                    else:
                        raise NotFoundError("Page not found.")
                    return
                data = {}
                if self.command != "DELETE":
                    if self.headers.get_content_type() != "application/json":
                        self.send_payload(415, {"error": "Send an application/json request."})
                        return
                    try:
                        length = int(self.headers.get("Content-Length", "0"))
                    except ValueError:
                        raise ValidationError("Invalid request length.") from None
                    if length < 1 or length > MAX_BODY:
                        self.send_payload(413, {"error": "Request body must be between 1 and 32768 bytes."})
                        return
                    try:
                        data = json.loads(self.rfile.read(length))
                    except (ValueError, UnicodeDecodeError):
                        raise ValidationError("Invalid JSON request.") from None
                    if not isinstance(data, dict):
                        raise ValidationError("Request must be a JSON object.")
                if path == "/api/demo" and self.command == "POST":
                    self.send_payload(201, store.seed_demo())
                    return
                match = re.fullmatch(r"/api/(courses|assignments)(?:/([1-9]\d*))?", path)
                if not match:
                    raise NotFoundError("Endpoint not found.")
                collection, raw_id = match.groups()
                item_id = int(raw_id) if raw_id else None
                save = store.save_course if collection == "courses" else store.save_assignment
                if self.command == "POST" and item_id is None:
                    self.send_payload(201, save(data))
                elif self.command in ("PUT", "PATCH") and item_id is not None:
                    self.send_payload(200, save(data, item_id))
                elif self.command == "DELETE" and item_id is not None:
                    store.delete(collection, item_id)
                    self.send_payload(200, {"deleted": item_id})
                else:
                    self.send_payload(405, {"error": "Method not allowed for this endpoint."})
            except ValidationError as exc:
                self.send_payload(400, {"error": str(exc)})
            except NotFoundError as exc:
                self.send_payload(404, {"error": str(exc)})
            except (sqlite3.Error, OSError):
                logging.exception("Planner request failed")
                self.send_payload(500, {"error": "Could not access planner data. Please try again."})

        do_GET = dispatch
        do_POST = dispatch
        do_PUT = dispatch
        do_PATCH = dispatch
        do_DELETE = dispatch

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main():
    parser = argparse.ArgumentParser(description="Run Assignment Planner on this computer.")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--database", type=Path, default=Path(__file__).resolve().parents[2] / "data" / "planner.db")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    try:
        server = make_server(args.database, args.port)
    except (OSError, sqlite3.Error) as exc:
        parser.exit(1, f"Could not start planner: {exc}\n")
    print(f"Assignment Planner is ready at http://127.0.0.1:{server.server_port}", flush=True)
    print("Press Ctrl+C to stop. Your work is saved automatically.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
