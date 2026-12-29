import json
import sqlite3
import tempfile
import threading
import unittest
from contextlib import closing
from http.client import HTTPConnection
from pathlib import Path

from local import API, server
from build_home import render, ROOT
from admissions.intake import Invalid, validate, institutions, PROGRAMMES

SAMPLE = dict(name="Test Applicant", phone="+91 90000 00000", city="Test City", course="MBA",
              email="test@example.invalid", kind="Counselling", programme="upes-1",
              shortlist=["upes-1", "muj-1"], consent="on", utm_source="Website")


class IntakeTests(unittest.TestCase):
    def test_validation(self):
        for key, value in [
            ("phone", "1234"), ("phone", "5123456789"), ("message", "a" * 1201),
            ("email", "abc@a"), ("consent", False), ("name", " "), ("shortlist", [[]]),
            ("shortlist", ["upes-1", "upes-2"]), ("programme", "absent"),
            ("course", "absent"), ("course", "MBBS"), ("kind", "admitted"), ("email", None),
        ]:
            with self.subTest(key=key, value=value), self.assertRaises(Invalid):
                validate({**SAMPLE, key: value})

    def test_offline_file_matches_templates(self):
        self.assertEqual(render(), (ROOT / "index.html").read_text(encoding="utf8"))

    def test_catalogue(self):
        self.assertEqual(len({s["id"] for s in institutions}), len(institutions))
        courses = [p for s in institutions for p in s["programmes"]]
        self.assertEqual(len(courses), len(PROGRAMMES))
        for p in courses:
            self.assertTrue(p["source"].startswith("https://"))

    def test_context(self):
        info = validate(SAMPLE)
        self.assertEqual(info["phone"], "9000000000")
        self.assertEqual(info["college"], "UPES")
        self.assertIn("Manipal University Jaipur - MBA", info["shortlist"])


class LocalHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = tempfile.TemporaryDirectory()
        cls.db = Path(cls.path.name) / "local.sqlite3"
        cls.http = server(0, cls.db)
        cls.port = cls.http.server_port
        threading.Thread(target=cls.http.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.http.shutdown()
        cls.http.server_close()
        cls.path.cleanup()

    def make_request(self, path, payload=None, **headers):
        with closing(HTTPConnection("127.0.0.1", self.port, timeout=4)) as conn:
            if payload is not None:
                conn.request("POST", path, json.dumps(payload), headers)
            else:
                conn.request("GET", path, headers=headers)
            res = conn.getresponse()
            return res.status, res.read(), res.headers

    def headers(self):
        code, data, headers = self.make_request(API)
        self.assertEqual(code, 200)
        return {"X-CSRFToken": json.loads(data)["csrf"], "Origin": f"http://127.0.0.1:{self.port}",
                "Cookie": headers["Set-Cookie"].split(";")[0], "Content-Type": "application/json"}

    def test_public_assets(self):
        for path in ["/", "/static/site.css", "/static/site.js", "/static/icons.js",
                     "/static/catalogue.js", "/static/directory.js", "/static/logo-for-site.png", "/static/favicon.png",
                     "/static/journey-1440.webp", "/static/journey-720.webp"]:
            code, content, _ = self.make_request(path)
            self.assertEqual(code, 200)
            self.assertTrue(content)
        for path in ["/.env", "/review.sqlite3", "/static/../local.py"]:
            self.assertEqual(self.make_request(path)[0], 404)

    def test_protection(self):
        self.assertEqual(self.make_request(API, SAMPLE)[0], 403)
        headers = self.headers()
        self.assertEqual(self.make_request(API, {**SAMPLE, "email": ""}, **headers)[0], 400)
        headers["Origin"] = "https://example.invalid"
        self.assertEqual(self.make_request(API, SAMPLE, **headers)[0], 403)

    def test_duplicate_contacts_retain_both_requests(self):
        refs = set()
        for number in ["+91 90000 00000", "9000000000"]:
            code, data, _ = self.make_request(API, {**SAMPLE, "phone": number}, **self.headers())
            self.assertEqual(code, 201)
            refs.add(json.loads(data)["reference"])
        self.assertEqual(len(refs), 2)
        with closing(sqlite3.connect(self.db)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM contacts").fetchone(), (1,))
            self.assertEqual(db.execute("SELECT count(*) FROM enquiries").fetchone(), (2,))
