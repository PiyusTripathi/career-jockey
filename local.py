"""Loopback-only development server. Never use with real applicant details."""
import argparse
import json
import mimetypes
import secrets
import sqlite3
import webbrowser
from contextlib import closing
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from build_home import render
from admissions.intake import ROOT, LIMIT, Invalid, reference, validate

API = "/api/enquiries/"
ASSETS = {"/static/" + p.name: p for p in (ROOT / "static").iterdir()
          if p.suffix in {".webp", ".js", ".css", ".png", ".woff2", ".txt"}}


def save(db, values):
    number = reference()
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("CREATE TABLE IF NOT EXISTS contacts(phone TEXT PRIMARY KEY)")
        conn.execute("""CREATE TABLE IF NOT EXISTS enquiries(
            reference TEXT PRIMARY KEY, phone TEXT REFERENCES contacts(phone),
            submitted TEXT DEFAULT CURRENT_TIMESTAMP, details TEXT NOT NULL)""")
        conn.execute("INSERT OR IGNORE INTO contacts VALUES (?)", (values["phone"],))
        conn.execute("INSERT INTO enquiries(reference,phone,details) VALUES (?,?,?)",
                     (number, values["phone"], json.dumps(values)))
    return number


class Website(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def respond(self, status, payload, content_type="application/json", token=None):
        if not isinstance(payload, bytes):
            payload = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        if token:
            self.send_header("Set-Cookie", f"cj_local={token}; HttpOnly; SameSite=Strict; Path=/api/")
        self.end_headers()
        self.wfile.write(payload)

    def local_host(self):
        port = self.server.server_port
        return self.headers.get("Host") in {f"localhost:{port}", f"127.0.0.1:{port}"}

    def do_GET(self):
        if not self.local_host():
            return self.respond(403, {})
        path = urlsplit(self.path).path
        if path == API:
            token = secrets.token_urlsafe(32)
            return self.respond(200, {"csrf": token, "siteKey": ""}, token=token)
        if path in ("/", "/index.html"):
            return self.respond(200, render().encode(), "text/html; charset=utf-8")
        if path not in ASSETS:
            return self.respond(404, {})
        file = ASSETS[path]
        mime = {".js": "text/javascript", ".webp": "image/webp", ".woff2": "font/woff2"}.get(
            file.suffix, mimetypes.guess_type(file.name)[0] or "application/octet-stream")
        self.respond(200, file.read_bytes(), mime)

    def do_POST(self):
        if not self.local_host() or urlsplit(self.path).path != API:
            return self.respond(404, {})
        # Consume bounded bodies before rejecting an origin or CSRF token.
        # Closing a Windows socket with unread input can discard the 403.
        try:
            size = int(self.headers.get("Content-Length", 0))
        except ValueError:
            size = 0
        if not 0 < size <= LIMIT:
            return self.respond(400, {"error": "Invalid request."})
        body = self.rfile.read(size)
        if self.headers.get("Origin") != "http://" + self.headers["Host"]:
            return self.respond(403, {})
        try:
            cookie = SimpleCookie(self.headers.get("Cookie", ""))["cj_local"].value
            if not cookie or not secrets.compare_digest(cookie, self.headers.get("X-CSRFToken", "")):
                return self.respond(403, {})
        except (CookieError, KeyError, TypeError):
            return self.respond(403, {})
        try:
            if self.headers.get_content_type() != "application/json":
                return self.respond(400, {"error": "Invalid request."})
            fields = validate(json.loads(body))
            number = save(self.server.db, fields)
        except Invalid as exc:
            return self.respond(400, {"error": str(exc)})
        except (ValueError, RecursionError):
            return self.respond(400, {"error": "Invalid request."})
        except sqlite3.Error:
            return self.respond(503, {"error": "Could not save your enquiry."})
        self.respond(201, {"reference": number})


def server(port, db):
    httpd = ThreadingHTTPServer(("127.0.0.1", port), Website)
    httpd.db = db
    return httpd


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--open", action="store_true")
    parser.add_argument("--port", default=8000, type=int)
    args = parser.parse_args()
    with server(args.port, ROOT / "review.sqlite3") as httpd:
        url = f"http://127.0.0.1:{httpd.server_port}/"
        print(f"Career Jockey   {url}\nLocal review only. Use test details. Press Ctrl+C to stop.", flush=True)
        if args.open:
            webbrowser.open(url)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
