"""Submission rules shared by the web app and the offline review launcher."""
import json
import re
import secrets
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
catalogue = (ROOT / "static/catalogue.js").read_text(encoding="utf-8")
institutions = json.loads(catalogue.partition(" = ")[2].strip().removesuffix(";"))
PROGRAMMES = {p["id"]: (s["name"], p["title"]) for s in institutions for p in s["programmes"]}
COURSES = {t for _, t in PROGRAMMES.values()} | {"Other / undecided"}
LIMIT = 16384


class Invalid(ValueError):
    pass


def reference():
    return "CJ-" + secrets.token_hex(6).upper()


def validate(data, programmes=None):
    programmes = PROGRAMMES if programmes is None else programmes
    if not isinstance(data, dict):
        raise Invalid("Invalid enquiry.")

    def field(key, limit, minimum=0):
        value = data.get(key, "")
        if not isinstance(value, str) or re.search(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]",value) or len(value) > limit or len(value.strip()) < minimum:
            raise Invalid("Please check the " + key.replace("_", " ") + " field.")
        return value.strip() if key == "message" else " ".join(value.split())

    phone = re.sub(r"[\s().-]", "", field("phone", 22))
    phone = re.sub(r"^(?:\+?91|0)(?=[0-9]{10}$)", "", phone)
    if not re.fullmatch("[6-9][0-9]{9}", phone):
        raise Invalid("Enter a valid Indian mobile number.")
    email = field("email", 254)
    if not re.fullmatch(r"[^@\s]+@[^@.\s]+(?:\.[^@.\s]+)+", email):
        raise Invalid("Enter a valid email address.")
    if data.get("consent") != "on":
        raise Invalid("Please confirm we may contact you.")
    kind = field("kind", 24)
    if kind not in {"Enquiry", "Counselling", "Scholarship"}:
        raise Invalid("Unknown request type.")
    course = field("course", 150)
    if course != "Other / undecided" and course not in {pair[1] for pair in programmes.values()}:
        raise Invalid("Please choose a valid course.")
    programme, picks = field("programme", 64), data.get("shortlist", [])
    if programme and programme not in programmes:
        raise Invalid("Please select a listed programme.")
    if programme and course not in (programmes[programme][1], "Other / undecided"):
        raise Invalid("Please check your selected course and college.")
    if not isinstance(picks, list) or len(picks) > 3 or any(
        not isinstance(p, str) or p not in programmes for p in picks
    ) or len({programmes[p][0] for p in picks}) != len(picks):
        raise Invalid("Please check your shortlist.")
    return {
        "phone": phone, "name": field("name", 100, 2), "city": field("city", 80, 2),
        "email": email, "course": course, "kind": kind, "message": field("message", 1200),
        "college": programmes[programme][0] if programme else "",
        "shortlist": "\n".join(" - ".join(programmes[p]) for p in picks),
        "utm_source": field("utm_source", 120) or "Website",
        "utm_medium": field("utm_medium", 120), "utm_campaign": field("utm_campaign", 120),
        "consent": True,
    }
